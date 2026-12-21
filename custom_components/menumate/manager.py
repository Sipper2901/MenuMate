"""Samler tilstand og handlinger for MenuMate i Home Assistant."""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import date, datetime, timedelta
from typing import Any

from aiohttp import ClientTimeout
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_AI_ENTITY,
    CONF_DETAIL,
    CONF_DIETS,
    CONF_DINNERS,
    CONF_DISLIKE_FOREVER,
    CONF_DISLIKE_WEEKS,
    CONF_EXTERNAL_LIST,
    CONF_EXTERNAL_WRITE,
    CONF_FAVORITE_STORES,
    CONF_INCLUDE_ONLINE,
    CONF_LANGUAGE,
    CONF_MAX_MINUTES,
    CONF_MAX_STORES,
    CONF_NOTIFY,
    CONF_NOTIFY_TARGET,
    CONF_ORGANIC,
    CONF_PERSONS,
    CONF_POOL_FACTOR,
    CONF_RADIUS,
    CONF_REPEAT_WEEKS,
    CONF_SPICE,
    CONF_STAPLES,
    CONF_STORE_ORDER,
    CONF_TOWN,
    CONF_USE_APP_PRICE,
    CONF_WISHES,
    DEFAULT_DINNERS,
    DEFAULT_DISLIKE_WEEKS,
    DEFAULT_MAX_MINUTES,
    DEFAULT_POOL_FACTOR,
    DEFAULT_RADIUS_KM,
    DEFAULT_REPEAT_WEEKS,
    DOMAIN,
    EVENT_PLAN_FAILED,
    EVENT_PLAN_READY,
    STORAGE_VERSION,
    WEEKDAYS,
)
from .engine.aisles import NAMES, classify, parse_order
from .engine.diet import valid_diets, valid_spice
from .engine.doneness import core_temps
from .engine.geo import Location
from .engine.history import History, RepeatRules, same_dish
from .engine.i18n import msg, valid_language
from .engine.ingredients import DEFAULT_STAPLES, format_amount, normalise_name, to_base
from .engine.lists import Row, build_rows, group_by_store, looks_like_ours, manual_key
from .engine.mirror import (
    ListItem,
    Mirrored,
    Wanted,
    claim_new_items,
    foreign_items,
    mirror_text,
    plan_mirror,
)
from .engine.models import Person, Verdict
from .engine.nutrition import dish_nutrition
from .engine.pantry import Pantry, PantryItem, parse_pantry_text, split_pantry_text
from .engine.planner import PlannedDinner
from .engine.portions import MAX_GUESTS, day_units, household_portions
from .engine.providers.base import OfferProvider
from .engine.providers.tjek_mcp import HttpResponse, McpClient, TjekMcpProvider
from .engine.savings import DishCost
from .engine.service import (
    PlanError,
    PlanOutcome,
    PlanSettings,
    cooking_units,
    make_plan,
    pantry_notes,
    refresh_menu,
    replace_dishes,
)
from .engine.shopping import ShoppingList
from .engine.stores import COMMON_CHAINS, MAX_FAVORITES, clean_favorites

_LOGGER = logging.getLogger(__name__)

HTTP_TIMEOUT = ClientTimeout(total=30)


def signal(entry_id: str) -> str:
    return f"{DOMAIN}_update_{entry_id}"


def default_start(today: date) -> date:
    """Menuen starter næste mandag, hvis den laves i weekenden, ellers i dag."""
    if today.weekday() >= 5:
        return today + timedelta(days=7 - today.weekday())
    return today


class MenuMateManager:
    """Ejer personer, lager, historik, ugens menu og indkøbsliste."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self._lock = asyncio.Lock()
        self._provider: OfferProvider | None = None

        self.pantry = Pantry()
        self.history = History()
        self.dinners: list[PlannedDinner] = []
        self.shopping = ShoppingList()
        self.checked: set[str] = set()
        self.removed: set[str] = set()
        self.manual_items: list[str] = []
        self.manual_stores: dict[str, str] = {}  # nøgle til egen vare -> butik
        self.external_items: list[tuple[str, str]] = []  # (id, tekst) fra den anden liste
        # Varer, MenuMate selv har skrevet på den anden liste: nøgle -> id, tekst og status
        self.mirror: dict[str, Mirrored] = {}
        self.mirror_entity: str | None = None  # den liste, varerne i self.mirror står på
        self._sync_lock = asyncio.Lock()
        self._sync_task: asyncio.Task[None] | None = None
        self._sync_again = False
        self.main_store: str | None = None  # hvor varer uden tilbud købes
        self.list_stale = False  # lageret er ændret, siden indkøbslisten blev lavet
        self.notes: list[str] = []
        self.generated_at: datetime | None = None
        self.household_units: float = 0.0
        self.chains: list[str] = []
        self.dish_costs: dict[str, DishCost] = {}
        self.generating = False
        self.started_at: datetime | None = None  # når kokken gik i gang, mens der laves en menu
        self.last_duration: float | None = None  # hvor mange sekunder den seneste menu tog
        self.progress: str | None = None
        self.last_error: str | None = None
        self._ai_calls = 0

    # --- indstillinger -------------------------------------------------------

    @property
    def options(self) -> dict[str, Any]:
        return dict(self.entry.options)

    @property
    def persons(self) -> list[Person]:
        return [Person.from_dict(p) for p in self.options.get(CONF_PERSONS, [])]

    @property
    def language(self) -> str:
        """Menuens sprog: valgt i indstillingerne, ellers samme som Home Assistant."""
        chosen = str(self.options.get(CONF_LANGUAGE) or "auto")
        if chosen in ("da", "en"):
            return chosen
        return "da" if self.hass.config.language.startswith("da") else "en"

    def tr(self, key: str, **values: Any) -> str:
        return msg(self.language, key, **values)

    @property
    def location(self) -> Location:
        town = (self.options.get(CONF_TOWN) or "").strip()
        if town:
            return Location(near=town)
        lat, lon = self.hass.config.latitude, self.hass.config.longitude
        if not lat and not lon:
            raise PlanError(self.tr("need_town"))
        return Location(latitude=lat, longitude=lon)

    @property
    def settings(self) -> PlanSettings:
        opts = self.options
        forever = bool(opts.get(CONF_DISLIKE_FOREVER, False))
        staples = (
            tuple(s.strip() for s in (opts.get(CONF_STAPLES) or "").split(",") if s.strip())
            or DEFAULT_STAPLES
        )
        organic = str(opts.get(CONF_ORGANIC) or "off")
        if organic not in ("prefer", "only"):
            organic = "off"
        return PlanSettings(
            dinners=int(opts.get(CONF_DINNERS, DEFAULT_DINNERS)),
            max_minutes=int(opts.get(CONF_MAX_MINUTES, DEFAULT_MAX_MINUTES)),
            radius_km=float(opts.get(CONF_RADIUS, DEFAULT_RADIUS_KM)),
            include_online=bool(opts.get(CONF_INCLUDE_ONLINE, False)),
            use_app_price=bool(opts.get(CONF_USE_APP_PRICE, True)),
            wishes=str(opts.get(CONF_WISHES) or ""),
            rules=RepeatRules(
                repeat_weeks=int(opts.get(CONF_REPEAT_WEEKS, DEFAULT_REPEAT_WEEKS)),
                dislike_block_weeks=None
                if forever
                else int(opts.get(CONF_DISLIKE_WEEKS, DEFAULT_DISLIKE_WEEKS)),
            ),
            staples=staples,
            pool_factor=max(1, min(3, int(opts.get(CONF_POOL_FACTOR, DEFAULT_POOL_FACTOR)))),
            diets=valid_diets(opts.get(CONF_DIETS) or []),
            spice=valid_spice(opts.get(CONF_SPICE)),
            max_stores=max(0, min(9, int(opts.get(CONF_MAX_STORES) or 0))),
            favorite_stores=clean_favorites(opts.get(CONF_FAVORITE_STORES))[:MAX_FAVORITES],
            language=valid_language(self.language),
            organic=organic,
            detail="detailed" if opts.get(CONF_DETAIL) == "detailed" else "normal",
        )

    # --- lagring -------------------------------------------------------------

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.pantry = Pantry.from_list(data.get("pantry"))
        self.history = History.from_list(data.get("history"))
        self.dinners = [PlannedDinner.from_dict(d) for d in data.get("dinners", [])]
        self.shopping = ShoppingList.from_list(data.get("shopping"))
        self.checked = set(data.get("checked", []))
        self.removed = set(data.get("removed", []))
        self.manual_items = list(data.get("manual_items", []))
        self.manual_stores = dict(data.get("manual_stores", {}))
        self.mirror = {str(k): Mirrored.from_dict(v) for k, v in (data.get("mirror") or {}).items()}
        self.mirror_entity = data.get("mirror_entity")
        self.main_store = data.get("main_store")
        self.list_stale = bool(data.get("list_stale", False))
        duration = data.get("last_duration")
        self.last_duration = float(duration) if duration is not None else None
        self.notes = list(data.get("notes", []))
        self.household_units = float(data.get("household_units", 0.0))
        self.chains = list(data.get("chains", []))
        costs = (DishCost.from_dict(d) for d in data.get("dish_costs", []))
        self.dish_costs = {c.name: c for c in costs}
        generated = data.get("generated_at")
        self.generated_at = dt_util.parse_datetime(generated) if generated else None

        # Personer, der er slettet i indstillingerne, må ikke hænge ved i bedømmelserne.
        known = {p.id for p in self.persons}
        stale = {pid for e in self.history.entries for pid in e.disliked_by} - known
        for person_id in stale:
            self.history.remove_person(person_id)
        if stale:
            await self.async_save()

    async def async_save(self) -> None:
        await self._store.async_save(
            {
                "pantry": self.pantry.to_list(),
                "history": self.history.to_list(),
                "dinners": [d.to_dict() for d in self.dinners],
                "shopping": self.shopping.to_list(),
                "checked": sorted(self.checked),
                "removed": sorted(self.removed),
                "manual_items": self.manual_items,
                "manual_stores": self.manual_stores,
                "mirror": {k: m.to_dict() for k, m in self.mirror.items()},
                "mirror_entity": self.mirror_entity,
                "main_store": self.main_store,
                "list_stale": self.list_stale,
                "last_duration": self.last_duration,
                "notes": self.notes,
                "household_units": self.household_units,
                "chains": self.chains,
                "dish_costs": [c.to_dict() for c in self.dish_costs.values()],
                "generated_at": self.generated_at.isoformat() if self.generated_at else None,
            }
        )

    @callback
    def notify(self) -> None:
        self._push()
        self.schedule_sync()

    @callback
    def _push(self) -> None:
        """Opdatér entiteterne og kortet, uden at røre den anden liste."""
        async_dispatcher_send(self.hass, signal(self.entry.entry_id))

    # --- kilder --------------------------------------------------------------

    def provider(self) -> OfferProvider:
        if self._provider is None:
            session = async_get_clientsession(self.hass)

            async def transport(url: str, headers: dict[str, str], body: str) -> HttpResponse:
                async with session.post(
                    url, data=body, headers=headers, timeout=HTTP_TIMEOUT
                ) as response:
                    text = await response.text()
                    return HttpResponse(
                        response.status, {k.lower(): v for k, v in response.headers.items()}, text
                    )

            self._provider = TjekMcpProvider(McpClient(transport))
        return self._provider

    async def ask_ai(self, prompt: str) -> str:
        """Send en opgave til Home Assistants AI-opgave og returnér svaret som tekst."""
        self._ai_calls += 1
        self.progress = self.tr("progress_ai", n=self._ai_calls)
        self.notify()
        data: dict[str, Any] = {"task_name": "MenuMate", "instructions": prompt}
        entity = self.options.get(CONF_AI_ENTITY)
        if not entity:
            # Ingen valgt: findes der kun én AI-opgave, bruger vi den. Ellers overlader vi det
            # til Home Assistants foretrukne AI-opgave.
            candidates = self.hass.states.async_entity_ids("ai_task")
            if len(candidates) == 1:
                entity = candidates[0]
        if entity:
            data["entity_id"] = entity
        try:
            result = await self.hass.services.async_call(
                "ai_task", "generate_data", data, blocking=True, return_response=True
            )
        except HomeAssistantError as err:
            if not entity:
                raise PlanError(self.tr("no_ai", err=err)) from err
            raise PlanError(self.tr("ai_error", err=err)) from err
        if not result or "data" not in result:
            raise PlanError(self.tr("ai_empty"))
        return str(result["data"])

    # --- handlinger ----------------------------------------------------------

    async def _locked(
        self, work: Callable[[], Awaitable[PlanOutcome]], *, timed: bool = False
    ) -> PlanOutcome:
        """Kør noget, der bruger AI'en, så der kun sker én ting ad gangen."""
        if self._lock.locked():
            raise ServiceValidationError(self.tr("busy"))
        async with self._lock:
            self.generating = True
            self.last_error = None
            self.progress = self.tr("progress_market")
            self._ai_calls = 0
            self.started_at = dt_util.now()
            began = time.monotonic()
            self.notify()
            try:
                outcome = await work()
                if timed:  # kun en hel ny menu, ikke når enkelte retter skiftes
                    self.last_duration = round(time.monotonic() - began, 1)
                return outcome
            except PlanError as err:
                self.last_error = str(err)
                raise ServiceValidationError(str(err)) from err
            finally:
                self.generating = False
                self.progress = None
                self.started_at = None
                self.notify()

    async def async_generate(
        self,
        *,
        dinners: int | None = None,
        max_minutes: int | None = None,
        wishes: str | None = None,
        start: date | None = None,
        diets: list[str] | None = None,
        spice: str | None = None,
        saving: bool | None = None,
        max_stores: int | None = None,
        favorite_stores: list[str] | None = None,
        automatic: bool = False,
    ) -> PlanOutcome:
        """Lav en ny menu og indkøbsliste.

        ``automatic``: lavet af tidsplanen, så der gives besked bagefter.
        """

        async def work() -> PlanOutcome:
            settings = self.settings
            overrides: dict[str, Any] = {}
            if dinners is not None:
                overrides["dinners"] = dinners
            if max_minutes is not None:
                overrides["max_minutes"] = max_minutes
            if wishes is not None:
                overrides["wishes"] = wishes
            if diets is not None:
                overrides["diets"] = valid_diets(diets)
            if spice is not None:
                overrides["spice"] = valid_spice(spice)
            if saving is not None:
                overrides["pool_factor"] = max(settings.pool_factor, 2) if saving else 1
            if max_stores is not None:
                overrides["max_stores"] = max(0, min(9, int(max_stores)))
            if favorite_stores is not None:
                overrides["favorite_stores"] = clean_favorites(favorite_stores)[:MAX_FAVORITES]
            if overrides:
                settings = replace(settings, **overrides)

            today = dt_util.now().date()
            return await make_plan(
                ask=self.ask_ai,
                provider=self.provider(),
                location=self.location,
                persons=self.persons,
                pantry=self.pantry,
                history=self.history,
                settings=settings,
                today=today,
                start=start or default_start(today),
                previous=self.dinners,
            )

        try:
            outcome = await self._locked(work, timed=True)
        except ServiceValidationError as err:
            if self.generating:  # en anden menu er i gang: det er ikke en fejl i denne
                raise
            self.hass.bus.async_fire(EVENT_PLAN_FAILED, {"error": str(err), "automatic": automatic})
            if automatic:
                await self.async_send_notification(
                    self.tr("notify_failed_title"), self.tr("notify_failed", err=err)
                )
            raise
        self._apply(outcome)
        self.checked = set()
        self.removed = set()
        await self.async_save()
        self.notify()
        self.hass.bus.async_fire(
            EVENT_PLAN_READY,
            {
                "automatic": automatic,
                "dinners": [{"date": d.day.isoformat(), "dish": d.dish.name} for d in self.dinners],
                "estimated_total": self.shopping.estimated_total,
            },
        )
        if automatic:
            await self.async_send_notification(self.tr("notify_ready_title"), self.menu_summary())
        return outcome

    def menu_summary(self) -> str:
        """Kort tekst om menuen, fx til en notifikation."""
        names = WEEKDAYS[self.language]
        lines = [f"{names[d.day.weekday()][:3]}: {d.dish.name}" for d in self.dinners]
        total = self.shopping.estimated_total
        if total:
            lines.append(self.tr("notify_total", total=f"{total:.0f}"))
        return "\n".join(lines)

    async def async_send_notification(self, title: str, message: str) -> None:
        """Send en besked. Uden valgt modtager vises den som notifikation i Home Assistant."""
        if not self.options.get(CONF_NOTIFY, True):
            return
        target = str(self.options.get(CONF_NOTIFY_TARGET) or "").strip()
        name = target.removeprefix("notify.")
        try:
            if not target:
                await self.hass.services.async_call(
                    "persistent_notification",
                    "create",
                    {"title": title, "message": message, "notification_id": DOMAIN},
                    blocking=True,
                )
            elif self.hass.services.has_service("notify", name):
                # En klassisk notify-tjeneste, fx notify.mobile_app_simons_iphone
                await self.hass.services.async_call(
                    "notify", name, {"title": title, "message": message}, blocking=True
                )
            elif self.hass.states.get(f"notify.{name}") is not None:
                # En notify-entitet
                await self.hass.services.async_call(
                    "notify",
                    "send_message",
                    {"entity_id": f"notify.{name}", "title": title, "message": message},
                    blocking=True,
                )
            else:
                _LOGGER.warning("Fandt ikke %s, så beskeden blev ikke sendt", target)
        except HomeAssistantError as err:
            _LOGGER.warning("Beskeden kunne ikke sendes til %s: %s", target or "HA", err)

    async def async_replace(
        self,
        *,
        dates: list[date] | None = None,
        dishes: list[str] | None = None,
        wishes: str | None = None,
    ) -> PlanOutcome:
        """Skift en eller flere retter på menuen ud med nye. De øvrige røres ikke."""
        if not self.dinners:
            raise ServiceValidationError(self.tr("no_menu_to_change"))
        days: list[date] = list(dates or [])
        for name in dishes or []:
            match = next((d for d in self.dinners if same_dish(d.dish.name, name)), None)
            if match is None:
                known = ", ".join(d.dish.name for d in self.dinners)
                raise ServiceValidationError(self.tr("not_on_menu", name=name, known=known))
            days.append(match.day)
        if not days:
            raise ServiceValidationError(self.tr("say_which"))
        if not any(d.day in days for d in self.dinners):
            raise ServiceValidationError(self.tr("no_days"))

        async def work() -> PlanOutcome:
            return await replace_dishes(
                ask=self.ask_ai,
                provider=self.provider(),
                location=self.location,
                persons=self.persons,
                pantry=self.pantry,
                history=self.history,
                settings=self.settings,
                today=dt_util.now().date(),
                current=self.dinners,
                days=days,
                wishes=wishes or "",
            )

        outcome = await self._locked(work)
        self._apply(outcome)
        await self.async_save()
        self.notify()
        return outcome

    async def async_set_guests(
        self,
        day: date,
        *,
        extra_adults: int | None = None,
        extra_children: int | None = None,
        absent: list[str] | None = None,
    ) -> PlanOutcome | None:
        """Sæt ekstra gæster på en dag, eller meld nogen fra den dag. AI'en bruges ikke.

        Kun de felter, der er givet, ændres. Retterne er de samme: mængderne på indkøbslisten og
        priserne regnes om for hele ugen.
        """
        current = next((d for d in self.dinners if d.day == day), None)
        if current is None:
            known = ", ".join(d.day.isoformat() for d in self.dinners) or "-"
            raise ServiceValidationError(self.tr("no_such_day", day=day.isoformat(), known=known))
        adults = current.extra_adults if extra_adults is None else extra_adults
        children = current.extra_children if extra_children is None else extra_children
        if not (0 <= adults <= MAX_GUESTS and 0 <= children <= MAX_GUESTS):
            raise ServiceValidationError(self.tr("guests_range"))
        away = current.absent if absent is None else self._person_ids(absent)
        changed = replace(current, extra_adults=adults, extra_children=children, absent=away)
        if changed == current:
            return None
        today = dt_util.now().date()
        portions = household_portions(self.persons, today)
        if day_units(portions, extra_adults=adults, extra_children=children, absent=away) <= 0:
            raise ServiceValidationError(self.tr("guests_nobody"))
        dinners = [changed if d.day == day else d for d in self.dinners]
        return await self._refresh(dinners)

    async def async_set_leftovers(self, day: date, leftovers: bool = True) -> PlanOutcome | None:
        """Lav dobbelt på ``day``, og spis rester dagen efter. Eller slå resterne fra igen.

        At slå rester til bruger ikke AI'en: dagen efter får samme ret, og indkøbslisten regnes om.
        At slå dem fra giver dagen efter en ny ret, og det bruger AI'en.
        """
        source = next((d for d in self.dinners if d.day == day), None)
        if source is None:
            known = ", ".join(d.day.isoformat() for d in self.dinners) or "-"
            raise ServiceValidationError(self.tr("no_such_day", day=day.isoformat(), known=known))
        following = next((d for d in self.dinners if d.day == day + timedelta(days=1)), None)
        if leftovers:
            if source.is_leftovers:
                raise ServiceValidationError(self.tr("leftovers_of_leftovers"))
            if following is None:
                raise ServiceValidationError(self.tr("leftovers_no_next_day"))
            if following.leftovers_from == day:
                return None
            if any(d.leftovers_from == following.day for d in self.dinners):
                raise ServiceValidationError(self.tr("leftovers_next_has_leftovers"))
            changed = replace(following, dish=source.dish, leftovers_from=day)
            # Retten, der var planlagt den dag, er ikke spist, så den tæller ikke i historikken.
            self.history.entries = [
                e
                for e in self.history.entries
                if not (
                    e.verdict is None
                    and e.served_on == following.day
                    and same_dish(e.dish, following.dish.name)
                )
            ]
            dinners = [changed if d.day == following.day else d for d in self.dinners]
            return await self._refresh(dinners)
        if following is None or following.leftovers_from != day:
            return None
        return await self.async_replace(dates=[following.day])

    def _person_ids(self, names: list[str]) -> tuple[str, ...]:
        """Id'er på de personer, der er nævnt med navn (eller id)."""
        found: list[str] = []
        for name in names:
            wanted = name.strip().casefold()
            match = next(
                (p for p in self.persons if p.id == name or p.name.strip().casefold() == wanted),
                None,
            )
            if match is None:
                known = ", ".join(p.name for p in self.persons)
                raise ServiceValidationError(self.tr("unknown_person", name=name, known=known))
            if match.id not in found:
                found.append(match.id)
        return tuple(found)

    def _apply(self, outcome: PlanOutcome, *, refresh: bool = False) -> None:
        self.dinners = outcome.dinners
        self.shopping = outcome.shopping
        if refresh:
            # Samme menu, nye mængder: de gamle noter om valg af retter og butikker gælder stadig.
            self.notes = [*self.notes, *(n for n in outcome.notes if n not in self.notes)]
        else:
            self.notes = outcome.notes
            self.generated_at = dt_util.now()
        self.household_units = outcome.household.total_units
        self.list_stale = False
        self.chains = [c.business.name for c in outcome.chains]
        self.dish_costs = dict(outcome.dish_costs)
        self.main_store = outcome.main_store

    def current_dinner(self, today: date | None = None) -> PlannedDinner | None:
        """Dagens ret, eller den seneste, der har været, hvis der ikke er en i dag."""
        today = today or dt_util.now().date()
        exact = [d for d in self.dinners if d.day == today]
        if exact:
            return exact[0]
        past = [d for d in self.dinners if d.day < today]
        return max(past, key=lambda d: d.day) if past else None

    async def async_rate(
        self, dish: str | None, verdict: Verdict, disliked_by: list[str] | None
    ) -> str:
        """Bedøm en ret. Returnerer retten, der blev bedømt."""
        today = dt_util.now().date()
        if not dish:
            current = self.current_dinner(today)
            if current is None:
                raise ServiceValidationError(self.tr("no_dish_to_rate"))
            dish = current.dish.name

        ids = list(self._person_ids(disliked_by or []))
        if verdict is not Verdict.DISLIKE and ids:
            raise ServiceValidationError(self.tr("only_dislike_people"))

        planned = next((d for d in self.dinners if same_dish(d.dish.name, dish)), None)
        self.history.rate(
            planned.dish.name if planned else dish,
            verdict,
            today,
            disliked_by=tuple(ids),
            served_on=planned.day if planned else None,
        )
        await self.async_save()
        self.notify()
        return planned.dish.name if planned else dish

    async def async_add_pantry(self, item: PantryItem) -> None:
        self.pantry.add(item)
        self._pantry_changed()
        await self.async_save()
        self.notify()

    async def async_add_pantry_text(
        self, text: str, *, use_first: bool = True, expires: date | None = None
    ) -> list[PantryItem]:
        """Læg ting på lageret ud fra fri tekst: "2 kg kartofler, 6 æg, mælk"."""
        parts = split_pantry_text(text)
        try:
            items = [parse_pantry_text(part) for part in parts]
        except ValueError as err:
            raise ServiceValidationError(self.tr("pantry_parse", text=text)) from err
        if not items:
            raise ServiceValidationError(self.tr("pantry_parse", text=text))
        items = [replace(i, use_first=use_first, expires=expires) for i in items]
        for item in items:
            self.pantry.add(item)
        self._pantry_changed()
        await self.async_save()
        self.notify()
        return items

    async def async_remove_pantry(self, name: str) -> bool:
        removed = self.pantry.remove(name)
        if removed:
            self._pantry_changed()
            await self.async_save()
            self.notify()
        return removed

    def _pantry_changed(self) -> None:
        """Indkøbslisten er lavet med det gamle lager. Den kan regnes om uden at spørge AI'en."""
        if self.dinners:
            self.list_stale = True

    async def async_refresh_list(self) -> PlanOutcome:
        """Regn indkøbslisten og priserne om for den menu, der er. AI'en bruges ikke."""
        if not self.dinners:
            raise ServiceValidationError(self.tr("no_menu_to_change"))
        return await self._refresh(self.dinners)

    async def _refresh(self, dinners: list[PlannedDinner]) -> PlanOutcome:
        today = dt_util.now().date()

        async def work() -> PlanOutcome:
            return await refresh_menu(
                provider=self.provider(),
                location=self.location,
                persons=self.persons,
                pantry=self.pantry,
                settings=self.settings,
                today=today,
                current=dinners,
            )

        outcome = await self._locked(work)
        self._apply(outcome, refresh=True)
        await self.async_save()
        self.notify()
        return outcome

    # --- visning -------------------------------------------------------------

    def all_notes(self) -> list[str]:
        """Noterne fra menuen og det, der er nyt om lageret siden."""
        today = dt_util.now().date()
        dishes = [d.dish for d in self.dinners]
        extra = pantry_notes(self.pantry, dishes, today, self.language) if dishes else []
        return [*self.notes, *extra]

    def day_units(self, dinner: PlannedDinner) -> float:
        """Voksenportioner til en dag: hele husstanden, eller flere/færre, hvis dagen er ændret."""
        if not dinner.has_changes:
            return self.household_units
        household = household_portions(self.persons, dt_util.now().date())
        return day_units(
            household,
            extra_adults=dinner.extra_adults,
            extra_children=dinner.extra_children,
            absent=dinner.absent,
        )

    def cook_units(self, dinner: PlannedDinner) -> float:
        """Portioner, der skal laves den dag: med rester til dagen efter, og 0 på en restedag."""
        if not any(d.is_leftovers for d in self.dinners):
            return self.day_units(dinner)
        household = household_portions(self.persons, dt_util.now().date())
        return cooking_units(self.dinners, household).get(dinner.day, self.day_units(dinner))

    def dinner_attributes(self, dinner: PlannedDinner) -> dict[str, Any]:
        names = WEEKDAYS[self.language]
        units = self.day_units(dinner)
        cook = self.cook_units(dinner)
        away = [p.name for p in self.persons if p.id in dinner.absent]
        leftovers_for = next(
            (d.day.isoformat() for d in self.dinners if d.leftovers_from == dinner.day), None
        )
        lines = []
        for ingredient in [] if dinner.is_leftovers else dinner.dish.ingredients:
            factor = cook / dinner.dish.base_servings if cook else 1.0
            base = to_base(ingredient.amount * factor, ingredient.unit)
            if base is not None and base.value <= 0.01:
                lines.append(ingredient.name)  # fx citron til lidt citronsaft: ingen "0 stk"
            elif base is not None:
                amount = format_amount(base.value, base.unit, self.language)
                lines.append(f"{amount} {ingredient.name}")
            else:
                lines.append(f"{ingredient.name} ({ingredient.unit})")
        cost = self.dish_costs.get(dinner.dish.name)
        info = []
        for ingredient in [] if dinner.is_leftovers else dinner.dish.ingredients:
            key = normalise_name(ingredient.match_name)
            status, store = cost.status_of(key) if cost else ("none", "")
            if status == "none" and self.pantry.find(ingredient.match_name):
                status = "pantry"
            info.append({"status": status, "store": store})
        entry = self.history.latest_for(dinner.dish.name)
        if dinner.is_leftovers:
            cost = None
        return {
            "date": dinner.day.isoformat(),
            "weekday": names[dinner.day.weekday()],
            "dish": dinner.dish.name,
            "minutes": dinner.dish.minutes,
            "description": dinner.dish.description,
            "ingredients": lines,
            "ingredient_info": info,
            "portions": units,
            "extra_adults": dinner.extra_adults,
            "extra_children": dinner.extra_children,
            "absent": away,
            "steps": list(dinner.dish.steps),
            "nutrition": dish_nutrition(dinner.dish),
            "core_temps": [t.text(self.language) for t in core_temps(dinner.dish)],
            "estimated_cost": cost.estimated if cost else None,
            "known_cost": cost.cost if cost else None,
            "items_without_price": cost.unpriced if cost else None,
            "on_offer": list(cost.on_offer) if cost and not dinner.is_leftovers else [],
            "stores": list(cost.stores) if cost else [],
            "verdict": entry.verdict.value if entry and entry.verdict else None,
            "leftovers_from": dinner.leftovers_from.isoformat() if dinner.leftovers_from else None,
            "leftovers_for": leftovers_for,
            "cook_portions": cook,
        }

    # --- indkøbslister -------------------------------------------------------

    @property
    def store_order(self) -> tuple[str, ...]:
        """Afdelingerne i den rækkefølge, man går dem i butikken."""
        return parse_order(self.options.get(CONF_STORE_ORDER))

    def rows(self) -> list[Row]:
        """Alle varer på listerne, sorteret efter butik og efter gangen i butikken."""
        return build_rows(
            self.shopping.items,
            removed=self.removed,
            manual=self.manual_items,
            manual_stores=self.manual_stores,
            external=self.external_items,
            main_store=self.main_store,
            order=self.store_order,
            stores=self.settings.favorite_stores,
        )

    def rows_by_store(self) -> dict[str, list[Row]]:
        return group_by_store(self.rows())

    def store_label(self, store: str) -> str:
        return store or self.tr("shopping_generic")

    def store_lists(self) -> list[dict[str, Any]]:
        """Listerne til kortet: en pr. butik, varerne i den rækkefølge, man går i butikken."""
        names = NAMES.get(self.language) or NAMES["da"]
        totals = self.shopping.store_totals(self.tr("shopping_generic"))
        result = []
        for store, rows in self.rows_by_store().items():
            label = self.store_label(store)
            result.append(
                {
                    "store": label,
                    "total": totals.get(label),
                    "items": [
                        {
                            "key": r.key,
                            "text": r.text,
                            "done": r.key in self.checked,
                            "aisle": names.get(r.aisle or classify(r.text), ""),
                            "price": r.item.price if r.item else None,
                            "price_text": r.item.price_text(self.language) if r.item else "",
                            "offer": bool(r.item and r.item.offer_id),
                        }
                        for r in rows
                    ],
                }
            )
        return result

    def store_names(self) -> list[str]:
        """Butikkerne, der skal have en liste. Hovedbutikken først."""
        names = [s for s in self.rows_by_store() if s]
        if self.main_store and self.main_store not in names:
            names.insert(0, self.main_store)
        return names

    def add_manual(self, text: str, store: str | None = None) -> None:
        self.manual_items.append(text)
        if store:
            self.manual_stores[manual_key(text)] = store

    def remove_manual(self, key: str) -> None:
        self.manual_items = [t for t in self.manual_items if manual_key(t) != key]
        self.manual_stores.pop(key, None)

    async def async_set_done(self, keys: list[str], done: bool) -> None:
        """Kryds varer af eller fra. Varer fra den anden liste krydses også af dér."""
        external = {r.key: r.uid for r in self.rows() if r.uid}
        for key in keys:
            if done:
                self.checked.add(key)
            else:
                self.checked.discard(key)
            uid = external.get(key)
            if uid:
                await self._update_external(uid, done)
        await self.async_save()
        self.notify()

    async def async_remove_rows(self, keys: list[str]) -> None:
        external = {r.key: r.uid for r in self.rows() if r.uid}
        for key in keys:
            if key.startswith("manual:"):
                self.remove_manual(key)
            elif key in external:
                # En vare fra den anden liste fjernes ikke dér, men krydses af, så den er væk.
                await self._update_external(external[key], True)
            else:
                self.removed.add(key)
            self.checked.discard(key)
        await self.async_save()
        self.notify()

    # --- den almindelige indkøbsliste ----------------------------------------

    @property
    def external_entity(self) -> str | None:
        """Den to-do-liste, MenuMate læser med, hvis man har valgt en. Aldrig MenuMates egne."""
        entity = self.options.get(CONF_EXTERNAL_LIST)
        if not entity:
            return None
        entry = er.async_get(self.hass).async_get(entity)
        if entry is not None and entry.platform == DOMAIN:
            return None
        return str(entity)

    @property
    def writes_external(self) -> bool:
        """Skal MenuMate også skrive menuens varer på den anden liste?"""
        return bool(self.options.get(CONF_EXTERNAL_WRITE)) and self.external_entity is not None

    @callback
    def async_listen_external(self) -> Callable[[], None] | None:
        entity = self.external_entity
        if entity is None:
            return None

        @callback
        def changed(_event: Any) -> None:
            self.schedule_sync(force=True)

        return async_track_state_change_event(self.hass, [entity], changed)

    @callback
    def schedule_sync(self, *, force: bool = False) -> None:
        """Bring den anden liste i trit, lidt efter. Flere kald lige efter hinanden giver én
        synkronisering mere, ikke én pr. kald."""
        if self.external_entity is None and not self.mirror:
            return
        if not (force or self.writes_external or self.mirror):
            return
        if self._sync_task is not None and not self._sync_task.done():
            self._sync_again = True
            return
        self._sync_task = self.hass.async_create_background_task(
            self._sync_loop(), name="menumate sync list"
        )

    @callback
    def async_stop_sync(self) -> None:
        if self._sync_task is not None and not self._sync_task.done():
            self._sync_task.cancel()

    async def _sync_loop(self) -> None:
        for _ in range(5):  # en øvre grænse, så to lister aldrig kan holde hinanden i gang
            self._sync_again = False
            await self.async_refresh_external()
            if not self._sync_again:
                return

    async def async_refresh_external(self) -> None:
        """Læs den anden liste, og skriv menuens varer derover, hvis det er slået til."""
        async with self._sync_lock:
            entity = self.external_entity
            if self.mirror and self.mirror_entity != entity:
                # Der er valgt en anden liste (eller ingen): ryd op på den gamle.
                if self.mirror_entity and self.hass.states.get(self.mirror_entity):
                    await self._remove_external(
                        self.mirror_entity, [m.uid for m in self.mirror.values()]
                    )
                self.mirror = {}
                self.mirror_entity = None
                await self.async_save()
            if entity is None:
                if self.external_items:
                    self.external_items = []
                    self._push()
                return
            items = await self._read_external(entity)
            if items is None:
                return
            if self.writes_external:
                await self._mirror_to(entity, items)
                return
            if self.mirror:
                # Skrivningen er slået fra: tag MenuMates egne varer af listen igen.
                await self._remove_external(entity, [m.uid for m in self.mirror.values()])
                self.mirror = {}
                self.mirror_entity = None
                await self.async_save()
            self._set_external_items(items)

    async def _read_external(self, entity: str) -> list[ListItem] | None:
        try:
            result = await self.hass.services.async_call(
                "todo",
                "get_items",
                {"entity_id": entity, "status": ["needs_action", "completed"]},
                blocking=True,
                return_response=True,
            )
        except HomeAssistantError as err:
            _LOGGER.debug("Kunne ikke læse %s: %s", entity, err)
            return None
        raw = ((result or {}).get(entity) or {}).get("items") or []
        return [
            ListItem(
                str(i.get("uid") or i["summary"]),
                str(i["summary"]).strip(),
                i.get("status") == "completed",
            )
            for i in raw
            if i.get("summary")
        ]

    def _set_external_items(self, items: list[ListItem]) -> None:
        """De åbne varer fra den anden liste, som MenuMate ikke selv har skrevet."""
        found = [(i.uid, i.summary) for i in foreign_items(items, self.mirror) if not i.done]
        if found != self.external_items:
            self.external_items = found
            known = {f"ext:{uid}" for uid, _ in found}
            self.checked = {k for k in self.checked if not k.startswith("ext:") or k in known}
            self._push()

    def _wanted(self) -> list[Wanted]:
        """Menuens og de selvskrevne varer, som de skal stå på den anden liste."""
        return [
            Wanted(r.key, mirror_text(r.text, r.store), r.key in self.checked)
            for r in self.rows()
            if not r.is_external
        ]

    def _orphans(self, items: list[ListItem]) -> list[ListItem]:
        """Varer på den anden liste, som MenuMate har skrevet, men mistet styr på (fx fra en
        tidligere menu). De står ellers tilbage som "fremmede" varer med en forkert butik."""
        chains = [*self.chains, *COMMON_CHAINS]
        return [
            i
            for i in foreign_items(items, self.mirror)
            if not i.done and looks_like_ours(i.summary, chains)
        ]

    async def _mirror_to(self, entity: str, items: list[ListItem]) -> None:
        self.mirror_entity = entity
        orphans = self._orphans(items)
        if orphans and await self._remove_external(entity, [i.uid for i in orphans]):
            gone = {i.uid for i in orphans}
            items = [i for i in items if i.uid not in gone]
        plan = plan_mirror(self._wanted(), self.mirror, items)
        changed = plan.inbound
        # Først det, der er sket på listen: flueben og sletninger føres over til MenuMate.
        self.checked |= plan.checked
        self.checked -= plan.unchecked
        for key in plan.checked | plan.unchecked:
            self.mirror[key].done = key in plan.checked
        for key in plan.deleted:
            self.mirror.pop(key, None)
            self.checked.discard(key)
            if key.startswith("manual:"):
                self.remove_manual(key)
            else:
                self.removed.add(key)
        if changed:
            plan = plan_mirror(self._wanted(), self.mirror, items)

        # Så det, MenuMate har ændret: skriv nyt, ret og slet på listen.
        for key, uid, want in plan.update:
            data: dict[str, Any] = {"entity_id": entity, "item": uid}
            seen = next(i for i in items if i.uid == uid)
            if seen.summary != want.text:
                data["rename"] = want.text
            if seen.done != want.done:
                data["status"] = "completed" if want.done else "needs_action"
            if await self._call_external("update_item", data):
                self.mirror[key] = Mirrored(uid, want.text, want.done)
        if plan.remove:
            uids = [uid for _, uid in plan.remove]
            if await self._remove_external(entity, uids):
                for key, _ in plan.remove:
                    self.mirror.pop(key, None)
        added = []
        for want in plan.add:
            if await self._call_external("add_item", {"entity_id": entity, "item": want.text}):
                added.append(want)
        if added:
            fresh = await self._read_external(entity) or []
            taken = {m.uid for k, m in self.mirror.items() if k not in {w.key for w in added}}
            claimed = claim_new_items(added, fresh, taken)
            for want in added:
                found = claimed.get(want.key)
                if found is None:
                    continue
                self.mirror[want.key] = found
                if (
                    want.done
                    and not found.done
                    and await self._call_external(
                        "update_item",
                        {"entity_id": entity, "item": found.uid, "status": "completed"},
                    )
                ):
                    found.done = True
            items = fresh
        self._set_external_items(items)
        if changed or plan.outbound:
            await self.async_save()
        if changed:
            self._push()

    async def _call_external(self, service: str, data: dict[str, Any]) -> bool:
        try:
            await self.hass.services.async_call("todo", service, data, blocking=True)
        except HomeAssistantError as err:
            _LOGGER.warning("Kunne ikke skrive på %s: %s", data.get("entity_id"), err)
            return False
        return True

    async def _remove_external(self, entity: str, uids: list[str]) -> bool:
        if not uids:
            return True
        return await self._call_external("remove_item", {"entity_id": entity, "item": uids})

    async def _update_external(self, uid: str, done: bool) -> None:
        entity = self.external_entity
        if entity is None:
            return
        try:
            await self.hass.services.async_call(
                "todo",
                "update_item",
                {
                    "entity_id": entity,
                    "item": uid,
                    "status": "completed" if done else "needs_action",
                },
                blocking=True,
            )
        except HomeAssistantError as err:
            _LOGGER.warning("Kunne ikke opdatere %s: %s", entity, err)

    def preferences(self) -> dict[str, Any]:
        """Kort overblik over valg, der påvirker menuen. Bruges af kortet."""
        settings = self.settings
        return {
            "dinners": settings.dinners,
            "max_minutes": settings.max_minutes,
            "diets": list(settings.diets),
            "spice": settings.spice,
            "saving": settings.pool_factor > 1,
            "pool_factor": settings.pool_factor,
            "max_stores": settings.max_stores,
            "favorite_stores": list(settings.favorite_stores),
            "language": settings.language,
            "organic": settings.organic,
            "detail": settings.detail,
        }

    def household_summary(self) -> list[dict[str, Any]]:
        today = dt_util.now().date()
        result = household_portions(self.persons, today)
        return [
            {
                "id": p.person_id,
                "name": p.name,
                "age": p.age,
                "adult": p.is_adult,
                "portion": p.factor,
                "share_percent": round(p.share * 100),
            }
            for p in result.people
        ]
