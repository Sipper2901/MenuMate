"""Samler tilstand og handlinger for MenuMate i Home Assistant."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import date, datetime, timedelta
from typing import Any

from aiohttp import ClientTimeout
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_AI_ENTITY,
    CONF_DIETS,
    CONF_DINNERS,
    CONF_DISLIKE_FOREVER,
    CONF_DISLIKE_WEEKS,
    CONF_FAVORITE_STORES,
    CONF_INCLUDE_ONLINE,
    CONF_MAX_MINUTES,
    CONF_MAX_STORES,
    CONF_PERSONS,
    CONF_POOL_FACTOR,
    CONF_RADIUS,
    CONF_REPEAT_WEEKS,
    CONF_SPICE,
    CONF_STAPLES,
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
    STORAGE_VERSION,
    WEEKDAYS,
)
from .engine.diet import valid_diets, valid_spice
from .engine.geo import Location
from .engine.history import History, RepeatRules, same_dish
from .engine.ingredients import DEFAULT_STAPLES, format_amount, normalise_name, to_base
from .engine.models import Person, Verdict
from .engine.pantry import Pantry, PantryItem
from .engine.planner import PlannedDinner
from .engine.portions import household_portions
from .engine.providers.base import OfferProvider
from .engine.providers.tjek_mcp import HttpResponse, McpClient, TjekMcpProvider
from .engine.savings import DishCost
from .engine.service import PlanError, PlanOutcome, PlanSettings, make_plan, replace_dishes
from .engine.shopping import ShoppingItem, ShoppingList
from .engine.stores import MAX_FAVORITES, clean_favorites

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
        self.notes: list[str] = []
        self.generated_at: datetime | None = None
        self.household_units: float = 0.0
        self.chains: list[str] = []
        self.dish_costs: dict[str, DishCost] = {}
        self.generating = False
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
        return "da" if self.hass.config.language.startswith("da") else "en"

    @property
    def location(self) -> Location:
        town = (self.options.get(CONF_TOWN) or "").strip()
        if town:
            return Location(near=town)
        lat, lon = self.hass.config.latitude, self.hass.config.longitude
        if not lat and not lon:
            raise PlanError("Angiv en by eller et postnummer i indstillingerne")
        return Location(latitude=lat, longitude=lon)

    @property
    def settings(self) -> PlanSettings:
        opts = self.options
        forever = bool(opts.get(CONF_DISLIKE_FOREVER, False))
        staples = (
            tuple(s.strip() for s in (opts.get(CONF_STAPLES) or "").split(",") if s.strip())
            or DEFAULT_STAPLES
        )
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
                "notes": self.notes,
                "household_units": self.household_units,
                "chains": self.chains,
                "dish_costs": [c.to_dict() for c in self.dish_costs.values()],
                "generated_at": self.generated_at.isoformat() if self.generated_at else None,
            }
        )

    @callback
    def notify(self) -> None:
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
        self.progress = f"Spørger AI'en (svar nr. {self._ai_calls})"
        self.notify()
        data: dict[str, Any] = {"task_name": "MenuMate madplan", "instructions": prompt}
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
                raise PlanError(
                    "Der er ingen AI-opgave at bruge. Vælg en under Indstillinger → Enheder & "
                    "tjenester → MenuMate → Konfigurér → AI og basisvarer "
                    f"({err})"
                ) from err
            raise PlanError(f"AI-opgaven fejlede: {err}") from err
        if not result or "data" not in result:
            raise PlanError("AI-opgaven gav intet svar")
        return str(result["data"])

    # --- handlinger ----------------------------------------------------------

    async def _locked(self, work: Callable[[], Awaitable[PlanOutcome]]) -> PlanOutcome:
        """Kør noget, der bruger AI'en, så der kun sker én ting ad gangen."""
        if self._lock.locked():
            raise ServiceValidationError("Der laves allerede en menu. Vent et øjeblik.")
        async with self._lock:
            self.generating = True
            self.last_error = None
            self.progress = "Henter butikker og tilbud"
            self._ai_calls = 0
            self.notify()
            try:
                return await work()
            except PlanError as err:
                self.last_error = str(err)
                raise ServiceValidationError(str(err)) from err
            finally:
                self.generating = False
                self.progress = None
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
    ) -> PlanOutcome:
        """Lav en ny menu og indkøbsliste."""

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

        outcome = await self._locked(work)
        self._apply(outcome)
        self.checked = set()
        self.removed = set()
        await self.async_save()
        self.notify()
        return outcome

    async def async_replace(
        self,
        *,
        dates: list[date] | None = None,
        dishes: list[str] | None = None,
        wishes: str | None = None,
    ) -> PlanOutcome:
        """Skift en eller flere retter på menuen ud med nye. De øvrige røres ikke."""
        if not self.dinners:
            raise ServiceValidationError("Der er ingen menu at ændre endnu")
        days: list[date] = list(dates or [])
        for name in dishes or []:
            match = next((d for d in self.dinners if same_dish(d.dish.name, name)), None)
            if match is None:
                known = ", ".join(d.dish.name for d in self.dinners)
                raise ServiceValidationError(f"'{name}' står ikke på menuen. Retter: {known}")
            days.append(match.day)
        if not days:
            raise ServiceValidationError("Angiv, hvilke retter eller dage der skal skiftes")
        if not any(d.day in days for d in self.dinners):
            raise ServiceValidationError("Ingen af de valgte dage har en ret på menuen")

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

    def _apply(self, outcome: PlanOutcome) -> None:
        self.dinners = outcome.dinners
        self.shopping = outcome.shopping
        self.notes = outcome.notes
        self.generated_at = dt_util.now()
        self.household_units = outcome.household.total_units
        self.chains = [c.business.name for c in outcome.chains]
        self.dish_costs = dict(outcome.dish_costs)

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
                raise ServiceValidationError("Der er ingen ret at bedømme endnu")
            dish = current.dish.name

        ids: list[str] = []
        by_name = {p.name.casefold(): p for p in self.persons}
        for name in disliked_by or []:
            person = by_name.get(name.strip().casefold())
            if person is None:
                known = ", ".join(sorted(p.name for p in self.persons))
                raise ServiceValidationError(f"Kender ikke '{name}'. Personer: {known}")
            ids.append(person.id)
        if verdict is not Verdict.DISLIKE and ids:
            raise ServiceValidationError("Kun 'kan ikke lide' kan knyttes til personer")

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
        await self.async_save()
        self.notify()

    async def async_remove_pantry(self, name: str) -> bool:
        removed = self.pantry.remove(name)
        if removed:
            await self.async_save()
            self.notify()
        return removed

    # --- visning -------------------------------------------------------------

    def dinner_attributes(self, dinner: PlannedDinner) -> dict[str, Any]:
        names = WEEKDAYS[self.language]
        units = self.household_units
        lines = []
        for ingredient in dinner.dish.ingredients:
            factor = units / dinner.dish.base_servings if units else 1.0
            base = to_base(ingredient.amount * factor, ingredient.unit)
            if base is not None:
                lines.append(f"{format_amount(base.value, base.unit)} {ingredient.name}")
            else:
                lines.append(f"{ingredient.name} ({ingredient.unit})")
        cost = self.dish_costs.get(dinner.dish.name)
        entry = self.history.latest_for(dinner.dish.name)
        return {
            "date": dinner.day.isoformat(),
            "weekday": names[dinner.day.weekday()],
            "dish": dinner.dish.name,
            "minutes": dinner.dish.minutes,
            "description": dinner.dish.description,
            "ingredients": lines,
            "steps": list(dinner.dish.steps),
            "estimated_cost": cost.estimated if cost else None,
            "known_cost": cost.cost if cost else None,
            "items_without_price": cost.unpriced if cost else None,
            "on_offer": list(cost.on_offer) if cost else [],
            "stores": list(cost.stores) if cost else [],
            "verdict": entry.verdict.value if entry and entry.verdict else None,
        }

    def shopping_rows(self) -> list[tuple[str, ShoppingItem | None, str]]:
        """Rækker til to-do-listen: (nøgle, vare eller None for manuel, tekst)."""
        rows: list[tuple[str, ShoppingItem | None, str]] = []
        for item in self.shopping.to_buy:
            key = normalise_name(item.name)
            if key in self.removed:
                continue
            rows.append((key, item, item.display))
        for text in self.manual_items:
            rows.append((f"manual:{normalise_name(text)}", None, text))
        return rows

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
        }

    def household_summary(self) -> list[dict[str, Any]]:
        today = dt_util.now().date()
        result = household_portions(self.persons, today)
        return [
            {
                "name": p.name,
                "age": p.age,
                "adult": p.is_adult,
                "portion": p.factor,
                "share_percent": round(p.share * 100),
            }
            for p in result.people
        ]
