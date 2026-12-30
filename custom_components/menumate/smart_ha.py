"""Køkkenets ure, familiens stemmer, stregkoder, prisvagten og ugens opgørelse.

``MenuMateManager`` arver fra klassen her. Reglerne ligger i ``engine/smart.py``."""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any

import aiohttp
from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from .const import (
    CONF_BARCODE_LOOKUP,
    CONF_PRICE_WATCH,
    CONF_TIMER_LIGHTS,
    CONF_WEEK_REPORT,
    DOMAIN,
    EVENT_TIMER_DONE,
)
from .engine.ingredients import clean_name
from .engine.pantry import PantryItem
from .engine.progress import listening
from .engine.providers.base import ProviderError
from .engine.purchases import parse_amount
from .engine.service import PlanError, _open_market
from .engine.smart import (
    KEEP_RESCUED,
    RESCUE_DAYS,
    clean_barcode,
    find_bargains,
    often_bought,
    read_product,
    saved_on_offer,
    tally,
    week_report,
    winner,
)
from .targets import notify_targets

if TYPE_CHECKING:
    from .engine.planner import PlannedDinner
    from .engine.shopping import ShoppingItem
    from .manager import MenuMateManager as _Base
else:
    _Base = object

_LOGGER = logging.getLogger(__name__)
MAX_TIMERS = 12
LATE = timedelta(minutes=30)  # et ur, der ringede, mens Home Assistant var nede, tæller så længe
LIGHTS_BACK = 16  # sekunder: så er lyset færdig med at blinke
MAX_CODES = 1000
OFF_URL = "https://world.openfoodfacts.org/api/v2/product/{code}.json"
OFF_FIELDS = "product_name,product_name_da,quantity"
WATCH_HOUR = 9
REPORT_HOUR = 19  # søndag
BUDGET_NEAR = 0.8  # så stor en del af madbudgettet må være brugt, før der kommer besked


class SmartMixin(_Base):
    def setup_smart(self) -> None:
        self.timers: list[dict[str, str]] = []  # {"id", "name", "ends"}
        self._timer_unsubs: dict[str, CALLBACK_TYPE] = {}
        self.votes: dict[str, dict[str, dict[str, int]]] = {}  # dato -> ret -> person -> 1/-1
        self.barcodes: dict[str, dict[str, str]] = {}  # det, I selv har kaldt en stregkode
        self.rescued: list[dict[str, Any]] = []
        self.budget_told: dict[str, Any] = {}  # {month, level}: det, der er sagt om madbudgettet
        self.bargains: list[dict[str, Any]] = []
        self.bargains_told: list[str] = []

    def load_smart(self, data: dict[str, Any]) -> None:
        self.votes = {
            str(day): {
                str(dish): {str(p): 1 if v > 0 else -1 for p, v in given.items()}
                for dish, given in dishes.items()
            }
            for day, dishes in (data.get("votes") or {}).items()
        }
        self.barcodes = {str(k): dict(v) for k, v in (data.get("barcodes") or {}).items()}
        self.rescued = [dict(r) for r in data.get("rescued") or []]
        self.bargains = [dict(b) for b in data.get("bargains") or []]
        self.bargains_told = [str(x) for x in data.get("bargains_told") or []]
        now = dt_util.utcnow()
        self.timers = []
        for raw in data.get("timers") or []:
            ends = dt_util.parse_datetime(str(raw.get("ends") or ""))
            if ends is not None and ends > now - LATE:
                self.timers.append({k: str(raw.get(k) or "") for k in ("id", "name", "ends")})

    def save_smart(self) -> dict[str, Any]:
        return {
            "timers": self.timers,
            "votes": self.votes,
            "barcodes": self.barcodes,
            "rescued": self.rescued,
            "bargains": self.bargains,
            "bargains_told": self.bargains_told,
        }

    # --- ure ------------------------------------------------------------------------------

    @callback
    def watch_timers(self) -> None:
        """Sæt urene i gang (igen, efter en genstart). Et, der er løbet ud imens, ringer nu."""
        for timer in self.timers:
            if timer["id"] not in self._timer_unsubs:
                self._watch_timer(timer)

    @callback
    def _watch_timer(self, timer: dict[str, str]) -> None:
        ends = dt_util.parse_datetime(timer["ends"]) or dt_util.utcnow()

        async def ring(_now: datetime) -> None:
            self._timer_unsubs.pop(timer["id"], None)
            await self._ring(timer)

        wait = max(0.1, (ends - dt_util.utcnow()).total_seconds())
        self._timer_unsubs[timer["id"]] = async_call_later(self.hass, wait, ring)

    @callback
    def async_stop_timers(self) -> None:
        for unsub in self._timer_unsubs.values():
            unsub()
        self._timer_unsubs = {}

    async def async_start_timer(self, minutes: float, name: str = "") -> dict[str, str]:
        if len(self.timers) >= MAX_TIMERS:
            raise ServiceValidationError(self.tr("timer_full", n=MAX_TIMERS))
        timer = {
            "id": uuid.uuid4().hex[:8],
            "name": " ".join(name.split())[:80],
            "ends": (dt_util.utcnow() + timedelta(minutes=minutes)).isoformat(),
        }
        self.timers.append(timer)
        self._watch_timer(timer)
        await self.async_save()
        self.notify()
        return timer

    async def async_stop_timer(self, timer_id: str) -> None:
        if (unsub := self._timer_unsubs.pop(timer_id, None)) is not None:
            unsub()
        self.timers = [t for t in self.timers if t["id"] != timer_id]
        await self.async_save()
        self.notify()

    async def _ring(self, timer: dict[str, str]) -> None:
        if timer not in self.timers:
            return
        self.timers.remove(timer)
        await self.async_save()
        self.notify()
        name = timer["name"]
        self.hass.bus.async_fire(EVENT_TIMER_DONE, {"name": name})
        self.hass.async_create_background_task(self._blink(), name="menumate timer lights")
        await self.async_send_notification(
            self.tr("timer_done"),
            name or self.tr("timer_done_text"),
            notification_id=f"{DOMAIN}_timer_{timer['id']}",
            targets=self.cook_targets(dt_util.now().date()),
            level="now",
        )

    async def _blink(self) -> None:
        """Blink med de valgte lys. Dem, der var slukket, slukkes igen bagefter."""
        lights = [
            light
            for light in self.options.get(CONF_TIMER_LIGHTS) or ()
            if (state := self.hass.states.get(light)) and state.state in ("on", "off")
        ]
        if not lights:
            return
        dark = [light for light in lights if self.hass.states.get(light).state == "off"]
        try:
            await self.hass.services.async_call(
                "light", "turn_on", {"entity_id": lights, "flash": "long"}, blocking=True
            )
            if dark:
                await asyncio.sleep(LIGHTS_BACK)
                await self.hass.services.async_call(
                    "light", "turn_off", {"entity_id": dark}, blocking=True
                )
        except Exception as err:  # en andens integration må ikke stoppe os
            _LOGGER.warning("Lyset kunne ikke blinke: %s", err)

    # --- familiens stemmer ------------------------------------------------------------------

    def _choices(self, dinner: PlannedDinner) -> list[str]:
        return [dinner.dish.name, *(a["dish"] for a in self.alternatives_for(dinner))]

    @property
    def votes_closed(self) -> bool:
        """Er menuen godkendt, er den låst."""
        return self.approve_first and not self.waiting_for_approval

    def _can_vote(self, dinner: PlannedDinner) -> bool:
        return (
            dinner.day >= dt_util.now().date()
            and not dinner.is_leftovers
            and dinner.day.isoformat() not in self.cooked
        )

    async def async_vote(self, day: date, dish: str, person: str, vote: int) -> None:
        """``vote``: 1, -1 eller 0 for at tage stemmen tilbage. ``person`` er id eller navn."""
        dinner = next((d for d in self.dinners if d.day == day), None)
        if dinner is None or not self._can_vote(dinner) or dish not in self._choices(dinner):
            raise ServiceValidationError(self.tr("vote_unknown"))
        if self.votes_closed:
            raise ServiceValidationError(self.tr("vote_closed"))
        who = next(
            (p for p in self.persons if person in (p.id, p.name)),
            None,
        )
        if who is None:
            known = ", ".join(p.name for p in self.persons)
            raise ServiceValidationError(self.tr("unknown_person", name=person, known=known))
        given = self.votes.setdefault(day.isoformat(), {}).setdefault(dish, {})
        if vote:
            given[who.id] = 1 if vote > 0 else -1
        else:
            given.pop(who.id, None)
        self._prune_votes()
        await self.async_save()
        self.notify()

    def _prune_votes(self) -> None:
        """Stemmer på retter, der ikke er på menuen eller blandt forslagene mere, er intet værd."""
        kept: dict[str, dict[str, dict[str, int]]] = {}
        for dinner in self.dinners:
            key = dinner.day.isoformat()
            if key in self.votes and self._can_vote(dinner):
                names = set(self._choices(dinner))
                kept[key] = {d: v for d, v in self.votes[key].items() if d in names and v}
        self.votes = {k: v for k, v in kept.items() if v}

    def votes_state(self) -> dict[str, Any]:
        names = {p.id: p.name for p in self.persons}
        days = {}
        for dinner in self.dinners:
            if not self._can_vote(dinner):
                continue
            key = dinner.day.isoformat()
            rows = tally(self.votes.get(key) or {}, self._choices(dinner), names)
            days[key] = {"rows": rows, "winner": winner(rows)}
        return {"closed": self.votes_closed, "days": days}

    async def async_ask_votes(self, targets: list[str], path: str = "") -> list[str]:
        """Bed familien stemme. Beskeden åbner det dashboard, kortet står på."""
        chosen = [t for t in notify_targets(targets) if t in {p["value"] for p in self.phones()}]
        if not chosen:
            raise ServiceValidationError(self.tr("tell_none"))
        if self.votes_closed:
            raise ServiceValidationError(self.tr("vote_closed"))
        today = dt_util.now().date()
        dishes = [d.dish.name for d in self.dinners if d.day >= today and not d.is_leftovers]
        if not dishes:
            raise ServiceValidationError(self.tr("no_menu_to_change"))
        safe = path if path.startswith("/") and not path.startswith("//") else ""
        for target in chosen:
            await self._send_to(
                target, self.tr("vote_title"), "\n".join(f"• {d}" for d in dishes), url=safe
            )
        return chosen

    # --- stregkoder ----------------------------------------------------------------------------

    async def async_find_barcode(self, value: str) -> dict[str, Any]:
        """Hvad er varen? Først det, I selv har kaldt den, så Salling og Open Food Facts."""
        code = clean_barcode(value)
        if code is None:
            raise ServiceValidationError(self.tr("barcode_bad"))
        if known := self.barcodes.get(code):
            return {"code": code, "source": "own", **known}
        if self.salling is not None and (item := self.salling.by_ean(code)) is not None:
            return {"code": code, "source": "salling", "name": item.name, "amount": item.size}
        empty = {"code": code, "source": "", "name": "", "amount": ""}
        if not self.options.get(CONF_BARCODE_LOOKUP, True):
            return empty
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(
                OFF_URL.format(code=code),
                params={"fields": OFF_FIELDS},
                headers={"User-Agent": f"MenuMate/{self.version} (github.com/Sipper2901/MenuMate)"},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as response:
                found = read_product(await response.json()) if response.status == 200 else None
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            _LOGGER.debug("Stregkoden kunne ikke slås op: %s", err)
            found = None
        return {**empty, "source": "off", **found} if found else empty

    async def async_add_scanned(
        self, value: str, name: str, amount: str = "", frozen: bool = False
    ) -> None:
        """Læg den scannede vare på lageret, og husk navnet til næste gang."""
        code = clean_barcode(value)
        if code is None:
            raise ServiceValidationError(self.tr("barcode_bad"))
        name = clean_name(" ".join(name.split()))[:80]
        if not name:
            raise ServiceValidationError(self.tr("item_needs_name"))
        size = parse_amount(amount) if amount.strip() else None
        if amount.strip() and size is None:
            raise ServiceValidationError(self.tr("receipt_line_amount"))
        self.barcodes.pop(code, None)  # det nyeste sidst, så det ældste glemmes først
        self.barcodes[code] = {"name": name, "amount": amount.strip()}
        self.barcodes = dict(list(self.barcodes.items())[-MAX_CODES:])
        await self.async_add_pantry(
            PantryItem(
                name=name,
                amount=size[0] if size else None,
                unit=size[1] if size else None,
                frozen=frozen,
            )
        )

    # --- prisvagt ---------------------------------------------------------------------------------

    async def async_check_bargains(self) -> list[dict[str, Any]]:
        """Er noget af det, I tit køber, usædvanligt billigt? Hvert tilbud nævnes kun én gang."""
        if not self.options.get(CONF_PRICE_WATCH, False):
            if self.bargains:
                self.bargains = []
                await self.async_save()
                self.notify()
            return []
        today = dt_util.now().date()
        names = often_bought(self.ledger, [f["name"] for f in self.favorites], self.staples, today)
        if not names:
            return []
        book = self._price_book(today)
        try:
            with listening(lambda step, values: None):  # kokkens status hører til menuen
                market = await _open_market(
                    self.provider(), self.location, self.settings, today, [], light=True
                )
                offers = await market.book.lookup(names) if market.chains else {}
        except (ProviderError, PlanError) as err:
            _LOGGER.debug("Prisvagten kunne ikke hente tilbud: %s", err)
            return []
        found = find_bargains(names, offers, book, today)
        self.bargains = [b.to_dict() for b in found]
        fresh = [b for b in found if b.offer_id not in self.bargains_told]
        self.bargains_told = [*self.bargains_told, *(b.offer_id for b in fresh)][-200:]
        await self.async_save()
        self.notify()
        if fresh:
            await self.async_send_notification(
                self.tr("bargain_title"),
                "\n".join(
                    self.tr(
                        "bargain_line",
                        name=b.product,
                        price=self._kr(b.price),
                        store=b.store,
                        percent=b.percent,
                    )
                    for b in fresh
                ),
                notification_id=f"{DOMAIN}_bargains",
            )
        return self.bargains

    async def async_find_offers(
        self, items: list[str], department: str | None = None
    ) -> list[dict[str, Any]]:
        """Ugens avisvarer til en liste af varer i butikkerne i nærheden. BarMate bruger den."""
        try:
            with listening(lambda step, values: None):
                market = await _open_market(
                    self.provider(),
                    self.location,
                    self.settings,
                    dt_util.now().date(),
                    [],
                    light=True,
                )
                offers = await market.book.leaflets(items, department) if market.chains else []
        except (ProviderError, PlanError) as err:
            raise HomeAssistantError(self.tr("offer_search_failed")) from err
        return [
            {
                "name": " ".join(o.name.split()),
                "text": " ".join(o.description.split()),
                "store": o.business_name,
                "price": o.price,
                "from": o.valid_from.isoformat() if o.valid_from else None,
                "until": o.valid_until.isoformat() if o.valid_until else None,
                "link": o.link,
            }
            for o in offers
        ]

    def bargains_state(self) -> list[dict[str, Any]]:
        today = dt_util.now().date().isoformat()
        return [b for b in self.bargains if not b.get("until") or b["until"] >= today]

    # --- ugens opgørelse --------------------------------------------------------------------------

    def offer_saving(self, item: ShoppingItem, paid: float) -> float:
        if not item.on_offer:
            return 0.0
        today = dt_util.now().date()
        amount = item.bought_amount or item.amount
        return saved_on_offer(self._price_book(today), item.name, amount, item.unit, paid, today)

    def note_rescued(self, day: date, taken: list[PantryItem]) -> None:
        """Det, retten brugte lige før udløb, blev ikke smidt ud."""
        self.forget_rescued(day)
        for item in taken:
            if item.expires is None or item.expires > day + timedelta(days=RESCUE_DAYS):
                continue
            value = self.prices.estimate(item.name, item.amount, item.unit).price
            self.rescued.append(
                {"day": day.isoformat(), "name": item.name, "value": round(value, 2)}
            )
        oldest = (dt_util.now().date() - timedelta(days=KEEP_RESCUED)).isoformat()
        self.rescued = [r for r in self.rescued if r["day"] >= oldest]

    def forget_rescued(self, day: date) -> None:
        self.rescued = [r for r in self.rescued if r["day"] != day.isoformat()]

    def week_report(self) -> dict[str, Any]:
        report = week_report(self.ledger, self.rescued, dt_util.now().date())
        first, last = (date.fromisoformat(report[k]) for k in ("from", "to"))
        return {**report, "thrown": self.thrown_between(first, last)["total"]}

    async def async_check_budget(self) -> None:
        """Sig til, når der er brugt 80 % af madbudgettet, og når det er brugt op.

        Hver besked kommer én gang om måneden, medmindre budgettet bliver sat op imens."""
        if self.budget <= 0:
            return
        now = self.economy()
        share = now["spent"] / self.budget
        level = 100 if share >= 1 else 80 if share >= BUDGET_NEAR else 0
        told = self.budget_told
        if told.get("month") != now["month"]:
            told = {"month": now["month"], "level": 0}
        if level == told["level"]:
            return
        tell = level > told["level"]
        self.budget_told = {**told, "level": level}
        await self.async_save()
        if not tell:
            return
        left = now["remaining"]
        if level == 100:
            key, amount = ("budget_spent_text", abs(left))
        else:
            key, amount = ("budget_near_text", left)
        text = self.tr(
            key,
            amount=f"{amount:.0f}",
            budget=f"{self.budget:.0f}",
            days=now["days_left"],
            day=f"{max(0, now['per_day_left'] or 0):.0f}",
        )
        title = self.tr("budget_spent" if level == 100 else "budget_near")
        await self.async_send_notification(title, text, notification_id=f"{DOMAIN}_budget")

    async def async_send_report(self) -> None:
        if not self.options.get(CONF_WEEK_REPORT, False):
            return
        r = self.week_report()
        if not (r["spent"] or r["meals"] or r["rescued"] or r["thrown"]):
            return
        lines = [self.tr("report_spent", amount=f"{r['spent']:.0f}")]
        if r["saved"] >= 1:
            lines.append(self.tr("report_saved", amount=f"{r['saved']:.0f}"))
        if r["meals"]:
            lines.append(self.tr("report_meals", n=r["meals"]))
        if r["rescued"]:
            lines.append(self.tr("report_rescued", items=", ".join(r["rescued"])))
        if r["thrown"] >= 1:
            lines.append(self.tr("report_thrown", amount=f"{r['thrown']:.0f}"))
        await self.async_send_notification(
            self.tr("report_title"), "\n".join(lines), notification_id=f"{DOMAIN}_report"
        )
