"""Tilbehør til menuen: tø op-beskeden, ret fra køleskabet og hvem der laver mad.

Ligger for sig, så ``manager`` ikke vokser mere. ``MenuMateManager`` arver fra klassen her."""

from __future__ import annotations

from dataclasses import replace
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .const import (
    CONF_COOK_DAYS,
    CONF_COOK_PHONES,
    CONF_COOKS,
    CONF_THAW,
    DOMAIN,
    MAX_MINUTES,
    MIN_MINUTES,
)
from .engine.aisles import classify
from .engine.fridge import FridgeDish, from_source, in_house, make_fridge_dish, missing_items
from .engine.ingredients import format_amount, normalise_name, to_base
from .engine.pantry import PantryItem, Use, consume, parse_pantry_text, split_pantry_text
from .engine.planner import PlannedDinner
from .targets import notify_options, notify_targets

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

THAW_ID = f"{DOMAIN}_thaw"


class ExtrasMixin(_Base):
    # --- tø op ---------------------------------------------------------------------

    @property
    def thaw_on(self) -> bool:
        return bool(self.options.get(CONF_THAW, True))

    def thaw_items(self, dinner: PlannedDinner) -> list[str]:
        """Det, retten bruger fra fryseren, og som skal op i god tid: "500 g hakket oksekød"."""
        return self._frozen_in(self._uses(dinner))

    def _frozen_in(self, uses: list[Use]) -> list[str]:
        found: dict[str, str] = {}
        for use in uses:
            item = self.pantry.find(use.name)
            # Grøntsager kan lægges frosne i gryden.
            if item is None or not item.frozen or classify(item.name) == "produce":
                continue
            need, have = to_base(use.amount, use.unit), item.base_amount()
            text = item.name
            if need is not None and (have is None or have.unit == need.unit):
                amount = min(need.value, have.value) if have else need.value
                text = f"{format_amount(amount, need.unit, self.language)} {item.name}"
            found.setdefault(normalise_name(item.name), text)
        return list(found.values())

    async def async_check_thaw(self, *, force: bool = False) -> list[str]:
        """Aftenen før: husk at tage kødet op. Sendes højst én gang om dagen."""
        today = dt_util.now().date()
        tomorrow = today + timedelta(days=1)
        if not self.thaw_on or (not force and self.thaw_notified == today):
            return []
        dinner = next((d for d in self.dinners if d.day == tomorrow), None)
        key = tomorrow.isoformat()
        if dinner is None or key in self.cooked or key in self.skipped:
            return []
        items = self.thaw_items(dinner)
        if not items:
            return []
        self.thaw_notified = today
        await self.async_save()
        await self.async_send_notification(
            self.tr("thaw_title"),
            self.tr("thaw_body", items=", ".join(items), dish=dinner.dish.name),
            notification_id=THAW_ID,
            targets=self.cook_targets(tomorrow),
        )
        return items

    # --- hvem laver mad ------------------------------------------------------------

    @property
    def cooks_on(self) -> bool:
        return bool(self.options.get(CONF_COOKS, False))

    @property
    def cook_days(self) -> dict[int, str]:
        """Faste kokke: ugedag (0 = mandag) -> person-id."""
        known = {p.id for p in self.persons}
        found: dict[int, str] = {}
        for key, person in dict(self.options.get(CONF_COOK_DAYS) or {}).items():
            if str(key).isdigit() and 0 <= int(key) <= 6 and person in known:
                found[int(key)] = person
        return found

    def cook_on(self, day: date) -> str | None:
        """Id på den, der laver mad den dag. Dagens eget valg går forud for den faste kok."""
        if not self.cooks_on:
            return None
        known = {p.id for p in self.persons}
        chosen = self.cooks.get(day.isoformat())
        if chosen is not None and (not chosen or chosen in known):
            return chosen or None
        return self.cook_days.get(day.weekday())

    def cook_name(self, day: date) -> str | None:
        person = self.cook_on(day)
        return next((p.name for p in self.persons if p.id == person), None)

    def cook_targets(self, day: date) -> list[str] | None:
        """Kokkens egen telefon, hvis der er valgt en. None = de almindelige modtagere."""
        person = self.cook_on(day)
        phones = dict(self.options.get(CONF_COOK_PHONES) or {})
        return notify_targets(phones.get(person)) or None if person else None

    async def async_set_cook(self, day: date, person: str, every_week: bool = False) -> None:
        """Vælg, hvem der laver mad en dag, eller hver uge på den ugedag. Tom = ingen."""
        if not self.cooks_on:
            raise ServiceValidationError(self.tr("cooks_off"))
        chosen = self._person_ids([person])[0] if person.strip() else ""
        key = day.isoformat()
        if every_week:
            days = {str(d): p for d, p in self.cook_days.items() if d != day.weekday()}
            if chosen:
                days[str(day.weekday())] = chosen
            self.cooks.pop(key, None)
            self._set_options(**{CONF_COOK_DAYS: days})
        else:
            self.cooks[key] = chosen
        oldest = (dt_util.now().date() - timedelta(days=30)).isoformat()
        self.cooks = {k: v for k, v in self.cooks.items() if k >= oldest}
        await self.async_save()
        self.notify()

    async def async_set_cook_options(
        self, *, enabled: bool | None = None, person: str | None = None, phone: str | None = None
    ) -> None:
        """Slå «Hvem laver mad» til eller fra, og vælg hvilken telefon en person har."""
        changes: dict[str, Any] = {}
        if enabled is not None:
            changes[CONF_COOKS] = enabled
        if person:
            phones = dict(self.options.get(CONF_COOK_PHONES) or {})
            person_id = self._person_ids([person])[0]
            target = notify_targets(phone)
            if target:
                phones[person_id] = target[0]
            else:
                phones.pop(person_id, None)
            changes[CONF_COOK_PHONES] = phones
        self._set_options(**changes)
        self.notify()

    def cooks_state(self) -> dict[str, Any]:
        """Til kortet."""
        if not self.cooks_on:
            return {"on": False}
        phones = dict(self.options.get(CONF_COOK_PHONES) or {})
        return {
            "on": True,
            "people": [
                {"name": p.name, "phone": (notify_targets(phones.get(p.id)) or [""])[0]}
                for p in self.persons
            ],
            "phones": [
                {"value": o["value"], "label": o["label"]}
                for o in notify_options(
                    self.hass, [t for v in phones.values() for t in notify_targets(v)]
                )
            ],
        }

    # --- ret fra køleskabet ----------------------------------------------------------

    async def async_fridge_dish(
        self,
        text: str = "",
        *,
        source: str = "both",
        minutes: int | None = None,
        wishes: str = "",
    ) -> FridgeDish:
        """Én ret til i dag ud fra det, I skriver, og lageret. Ugens menu røres ikke."""
        try:
            have = tuple(parse_pantry_text(part) for part in split_pantry_text(text))
        except ValueError as err:
            raise ServiceValidationError(self.tr("pantry_parse", text=text)) from err
        if not have and not from_source(self.pantry, source):
            key = "fridge_empty_freezer" if source == "freezer" else "fridge_empty"
            raise ServiceValidationError(self.tr(key))
        today = dt_util.now().date()
        limit = minutes or self.settings.limit_for(today)
        limit = max(MIN_MINUTES, min(int(limit), MAX_MINUTES))
        before = self.fridge
        same = (
            before is not None
            and {normalise_name(i.name) for i in before.have}
            == {normalise_name(i.name) for i in have}
            and before.source == source
        )
        earlier = before.earlier if before is not None and same else ()
        on_menu = tuple(d.dish.name for d in self.dinners if d.day >= today)

        async def work() -> FridgeDish:
            found = await make_fridge_dish(
                ask=self.ask_ai,
                persons=self.persons,
                pantry=self.pantry,
                have=have,
                source=source,
                settings=self.settings,
                today=today,
                minutes=limit,
                wishes=wishes,
                earlier=(*earlier, *on_menu),
                prices=self._price_book(today),
            )
            return replace(found, earlier=(*earlier, found.dish.name)[-6:])

        self.fridge = await self._locked(work)
        await self.async_save()
        self.notify()
        return self.fridge

    def _fridge(self) -> FridgeDish:
        if self.fridge is None:
            raise ServiceValidationError(self.tr("fridge_none"))
        return self.fridge

    def fridge_missing(self) -> list[Any]:
        """Det, der mangler lige nu. Lageret kan være ændret, siden retten blev foreslået."""
        if self.fridge is None:
            return []
        f = self.fridge
        house = in_house(self.pantry, f.have, f.source)
        book = self._price_book(dt_util.now().date())
        return list(missing_items(f.dish, f.units, house, self.settings, book))

    async def async_fridge_shop(self, store: str | None = None) -> list[str]:
        """Skriv det, der mangler, på indkøbslisten som egne varer."""
        self._fridge()
        texts = [i.display for i in self.fridge_missing()]
        target = store or self.staple_store()
        for text in texts:
            self.add_manual(text, self.known_store(target) if target else None)
        await self.async_save()
        self.notify()
        return texts

    async def async_fridge_save(self) -> None:
        """Gem retten blandt jeres egne opskrifter."""
        await self._store_recipe(replace(self._fridge().dish, own=True), overwrite=True)

    async def async_fridge_done(self, cooked: bool = True) -> list[PantryItem]:
        """Retten er lavet (det, den brugte, trækkes fra lageret), eller den skal bare væk."""
        f = self._fridge()
        taken: list[PantryItem] = []
        if cooked:
            factor = f.units / f.dish.base_servings if f.dish.base_servings else 1.0
            taken = consume(
                self.pantry,
                [
                    Use(i.match_name, i.amount * factor, i.unit)
                    for i in f.dish.ingredients
                    if i.amount > 0
                ],
            )
            if taken:
                self._pantry_changed()
        self.fridge = None
        await self.async_save()
        self.notify()
        return taken

    def fridge_state(self) -> dict[str, Any] | None:
        """Retten fra køleskabet til kortet."""
        f = self.fridge
        if f is None:
            return None
        missing = self.fridge_missing()
        keys = {normalise_name(i.name) for i in missing}
        factor = f.units / f.dish.base_servings if f.dish.base_servings else 1.0
        rows = []
        for ingredient in f.dish.ingredients:
            base = to_base(ingredient.amount * factor, ingredient.unit)
            text = ingredient.name
            if base is not None and base.value > 0.01:
                text = f"{format_amount(base.value, base.unit, self.language)} {ingredient.name}"
            rows.append({"text": text, "missing": normalise_name(ingredient.match_name) in keys})
        return {
            "dish": f.dish.name,
            "minutes": f.dish.minutes,
            "description": f.dish.description,
            "ingredients": rows,
            "steps": list(f.dish.steps),
            "missing": [
                {"text": i.display, "price": i.price if i.price is not None else i.guess}
                for i in missing
            ],
            "have": ", ".join(i.text(self.language) for i in f.have),
            "source": f.source,
            # Det, retten bruger fra fryseren, og som skal tø op, før man kan gå i gang
            "thaw": self._frozen_in(
                [
                    Use(i.match_name, i.amount * factor, i.unit)
                    for i in f.dish.ingredients
                    if i.amount > 0
                ]
            )
            if f.source != "typed"
            else [],
        }
