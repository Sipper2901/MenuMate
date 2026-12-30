"""Gem en god uge, og brug den igen med nye priser (se ``engine/weeks.py``).

AI'en bruges ikke: retterne er de samme, og kun tilbud, priser og indkøbsliste regnes ud på ny.
``MenuMateManager`` arver fra klassen her."""

from __future__ import annotations

import logging
import uuid
from dataclasses import replace
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .engine.planner import PlannedDinner, next_monday
from .engine.progress import listening
from .engine.providers.base import ProviderError
from .engine.service import PlanError, PlanOutcome, _open_market, refresh_menu
from .engine.similarity import normalise_name
from .engine.smart import find_bargains
from .engine.weeks import (
    MAX_LOOK,
    MAX_NAMES,
    ON_OFFER,
    RESTED,
    SavedDish,
    place,
    saved_from,
    week_goods,
    week_nutrition,
    worth_it,
)

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

_LOGGER = logging.getLogger(__name__)
MAX_WEEKS = 30
MAX_DISHES = 14
MAX_NAME = 60


class WeeksMixin(_Base):
    def setup_weeks(self) -> None:
        # {"id", "name", "saved": dato, "used": dato eller "", "dishes": [SavedDish]}
        self.weeks: list[dict[str, Any]] = []
        # Tilbud på varerne til de gemte uger: {ugens id: {"goods": antal varer, "found": [tilbud]}}
        self.week_offers: dict[str, dict[str, Any]] = {}
        self.week_told = ""  # den uge, der sidst er foreslået noget i, fx "2027-W01"

    def load_weeks(self, data: dict[str, Any]) -> None:
        self.weeks = []
        for raw in data.get("weeks") or []:
            try:
                dishes = [SavedDish.from_dict(d).to_dict() for d in raw["dishes"]]
                if not dishes:
                    continue
                self.weeks.append(
                    {
                        "id": str(raw["id"]),
                        "name": str(raw["name"]),
                        "saved": date.fromisoformat(raw["saved"]).isoformat(),
                        "used": str(raw.get("used") or ""),
                        "dishes": dishes,
                    }
                )
            except (AttributeError, KeyError, TypeError, ValueError):
                continue
        offers = data.get("week_offers")
        self.week_offers = dict(offers) if isinstance(offers, dict) else {}
        self.week_told = str(data.get("week_told") or "")

    def _on_offer(self, week_id: str) -> list[dict[str, Any]]:
        today = dt_util.now().date().isoformat()
        rows = (self.week_offers.get(week_id) or {}).get("found") or []
        return [b for b in rows if not b["until"] or b["until"] >= today]

    def week_tip(self) -> dict[str, Any] | None:
        """Den gemte uge, der er flest gode tilbud til lige nu, hvis der er nok af dem."""
        limit = (dt_util.now().date() - timedelta(days=RESTED)).isoformat()
        good = [
            (len(found), w)
            for w in self._oldest()
            if max(w["used"], w["saved"]) <= limit
            and worth_it(
                len(found := self._on_offer(w["id"])),
                (self.week_offers.get(w["id"]) or {}).get("goods") or 0,
            )
        ]
        return max(good, key=lambda x: x[0])[1] if good else None

    def _oldest(self) -> list[dict[str, Any]]:
        """Ugerne, der bliver slået op. Den, det er længst siden, I spiste, står først."""
        return sorted(self.weeks, key=lambda w: max(w["used"], w["saved"]))[:MAX_LOOK]

    async def async_check_weeks(self, tell: bool = True) -> list[dict[str, Any]]:
        """Er mange af varerne til en gemt uge på tilbud? Der bliver højst sagt til en gang om
        ugen, og kun når der er plads på menuen de næste dage."""
        today = dt_util.now().date()
        home = [i.name for i in self.pantry.items]
        goods: dict[str, list[str]] = {}
        for week in self._oldest():
            dishes = [SavedDish.from_dict(d).dish for d in week["dishes"]]
            goods[week["id"]] = week_goods(dishes, home, self.staples)
        names = list({normalise_name(n): n for rows in goods.values() for n in rows}.values())
        if not names:
            if self.week_offers:
                self.week_offers = {}
                await self.async_save()
                self.notify()
            return self.weeks_state()
        try:
            with listening(lambda step, values: None):  # kokkens status hører til menuen
                market = await _open_market(
                    self.provider(), self.location, self.settings, today, [], light=True
                )
                offers = await market.book.lookup(names[:MAX_NAMES]) if market.chains else {}
        except (ProviderError, PlanError) as err:
            _LOGGER.debug("Tilbud til de gemte uger kunne ikke hentes: %s", err)
            if not tell:  # nogen venter på svaret
                raise HomeAssistantError(self.tr("offer_search_failed")) from err
            return []
        book = self._price_book(today)
        known = {w["id"] for w in self.weeks}  # en uge kan være slettet imens
        self.week_offers = {
            key: {
                "goods": len(rows),
                "found": [
                    b.to_dict()
                    for b in find_bargains(rows, offers, book, today, ON_OFFER, MAX_NAMES)
                ],
            }
            for key, rows in goods.items()
            if key in known
        }
        tip = self.week_tip()
        this_week = f"{today:%G-W%V}"
        soon = {today + timedelta(days=n) for n in range(1, 8)}
        busy = len(soon & {d.day for d in self.dinners})
        send = tip is not None and tell and self.week_told != this_week and busy <= 3
        if send:
            self.week_told = this_week
        await self.async_save()
        self.notify()
        if send and tip is not None:
            found = self._on_offer(tip["id"])
            lines = [
                self.tr(
                    "bargain_line",
                    name=b["product"],
                    price=self._kr(b["price"]),
                    store=b["store"],
                    percent=b["percent"],
                )
                for b in found[:6]
            ]
            await self.async_send_notification(
                self.tr("week_offers", name=tip["name"], n=len(found)),
                "\n".join(lines),
                notification_id=f"{DOMAIN}_weeks",
            )
        return self.weeks_state()

    def weeks_state(self) -> list[dict[str, Any]]:
        """Til kortet. Den nyeste først."""
        tip = self.week_tip()
        return [
            {
                **{k: w[k] for k in ("id", "name", "saved", "used")},
                "tip": tip is w,
                "offers": [
                    {k: b[k] for k in ("name", "store", "percent", "until")}
                    for b in self._on_offer(w["id"])[:12]
                ],
                "dishes": [
                    {"weekday": d["weekday"], "dish": d["dish"]["name"]} for d in w["dishes"]
                ],
            }
            for w in reversed(self.weeks)
        ]

    def week_nutrition(self) -> list[dict[str, Any]]:
        return week_nutrition(d for d in self.dinners if d.day.isoformat() not in self.skipped)

    def _week(self, week_id: str) -> dict[str, Any]:
        found = next((w for w in self.weeks if w["id"] == week_id), None)
        if found is None:
            raise ServiceValidationError(self.tr("week_unknown"))
        return found

    async def async_save_week(self, name: str = "", dates: list[date] | None = None) -> None:
        """Gem menuen, der er nu, eller kun dagene i ``dates``. En gemt uge skrives aldrig over."""
        rows = [d for d in self.dinners if dates is None or d.day in dates]
        dishes = saved_from(d for d in rows if d.day.isoformat() not in self.skipped)
        if not dishes:
            raise ServiceValidationError(self.tr("week_empty"))
        if len(dishes) > MAX_DISHES:
            raise ServiceValidationError(self.tr("week_long", n=MAX_DISHES))
        if len(self.weeks) >= MAX_WEEKS:
            raise ServiceValidationError(self.tr("weeks_full", n=MAX_WEEKS))
        nr = max(rows, key=lambda d: d.day).day.isocalendar().week
        name = " ".join(name.split())[:MAX_NAME].strip() or self.tr("week_name", n=nr)
        taken = {w["name"].casefold() for w in self.weeks}
        new, count = name, 1
        while new.casefold() in taken:
            count += 1
            new = f"{name} ({count})"
        self.weeks.append(
            {
                "id": uuid.uuid4().hex[:8],
                "name": new,
                "saved": dt_util.now().date().isoformat(),
                "used": "",
                "dishes": [d.to_dict() for d in dishes],
            }
        )
        await self.async_save()
        self.notify()

    async def async_remove_week(self, week_id: str) -> None:
        self.weeks.remove(self._week(week_id))
        await self.async_save()
        self.notify()

    async def async_use_week(self, week_id: str, period: str = "") -> PlanOutcome:
        """Læg den gemte uge på resten af denne uge eller på næste uge.

        Gæster, måltider fra fryseren, dage ude og mad, der er lavet, bliver ikke rørt, og det gør
        dage, den gemte uge ikke har en ret til, heller ikke."""
        week = self._week(week_id)
        if self._lock.locked():
            raise ServiceValidationError(self.tr("busy"))
        today = dt_util.now().date()
        monday = next_monday(today)
        if period == "next_week" or (not period and today.weekday() >= 5):
            days = [monday + timedelta(days=i) for i in range(7)]
        else:
            days = [today + timedelta(days=i) for i in range((monday - today).days)]
        settings = self.settings
        blocked = {*settings.taken_dates, *settings.skip_dates}
        days = [
            d
            for d in days
            if d not in blocked
            and d.isoformat() not in self.cooked
            and (not settings.weekdays or d.weekday() in settings.weekdays)
        ]
        if not days:
            raise ServiceValidationError(self.tr("week_no_room"))

        notes = []
        rows = []
        for row in map(SavedDish.from_dict, week["dishes"]):
            if text := self.allergy_text(row.dish):
                notes.append(f"⚠️ {text}")
            else:
                rows.append(row)
        if not rows:
            raise ServiceValidationError(" ".join(notes))
        old = {d.day: d for d in self.dinners}
        placed = place(rows, days, [d for d in days if d not in old])
        if not placed.dishes:
            raise ServiceValidationError(self.tr("week_no_room"))
        if placed.left:
            notes.append(self.tr("week_left", dishes=", ".join(placed.left)))

        def dinner(day: date) -> PlannedDinner:
            # Er der aftalt, hvem der spiser med den dag, gælder det stadig.
            source = placed.leftovers.get(day)
            dish = placed.dishes[day if source is None else source]
            now = old.get(day) or PlannedDinner(day, dish)
            batch = settings.batch if source is None else None
            freeze = batch[1] if batch and batch[0] == day.weekday() else 0
            return replace(now, dish=dish, leftovers_from=source, freeze=freeze, frozen="")

        new = [dinner(d) for d in sorted({*placed.dishes, *placed.leftovers})]

        async def work() -> PlanOutcome:
            return await refresh_menu(
                provider=self.provider(),
                location=self.location,
                persons=self.persons,
                pantry=self.pantry,
                settings=settings,
                today=today,
                current=new,
                prices=self._price_book(today),
                shelves=self.shelves,
            )

        outcome = await self._locked(work)
        outcome.notes[:0] = notes
        changed = {d.day for d in outcome.dinners}
        for gone in self.dinners:
            if gone.day in changed and gone.counts:
                self._unserve(gone)
        for d in outcome.dinners:
            if d.counts:
                self.history.record_served(d.dish.name, d.day)
        self._archive(d for d in self.dinners if d.day < today or self._was_cooked(d))
        keep = [d for d in self.dinners if d.day >= today and d.day not in changed]
        cooks = {d.day for d in keep if not d.is_leftovers}
        # Rester af en ret, der ikke bliver lavet mere, er der ikke noget af.
        keep = [
            d
            for d in keep
            if not d.is_leftovers
            or d.frozen
            or d.leftovers_from in cooks
            or (d.leftovers_from < today and d.leftovers_from not in changed)
        ]
        week["used"] = today.isoformat()
        await self._start_menu(outcome, keep, unbought=keep)
        return outcome
