"""Madpakker og aften med gæster.

Begge lægger retter på dage ved siden af ugens menu, så indkøb, lager og "lavet" virker som for
jeres egne opskrifter. En aften med gæster henter også drinks fra BarMate og tænder hyggelyset i
RoomMate, hvis I har dem. Mangler de, bliver resten lavet alligevel.

``MenuMateManager`` arver fra klassen her."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Iterable
from dataclasses import replace
from datetime import date, datetime, time, timedelta
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util

from . import mates
from .const import WEEKDAYS
from .engine.ai_output import Dish, Ingredient
from .engine.allergy import allergen_in, allergen_name, clean_allergies
from .engine.avoid import avoided_in
from .engine.cookbook import MAX_AHEAD_DAYS, Extra
from .engine.history import same_dish
from .engine.lists import manual_key
from .engine.planner import PlannedDinner
from .engine.portions import MAX_GUESTS, day_units, household_portions
from .engine.service import PlanError, PlanOutcome, replace_dishes
from .engine.sides import DESSERT, LUNCH, STARTER, make_sides
from .guests_ha import latest

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

_LOGGER = logging.getLogger(__name__)
MAX_LUNCHES = 7
PARTY_MINUTES = 120
LATE = timedelta(hours=2)  # var Home Assistant slukket, tændes lyset ikke midt om natten
BARMATE, ROOMMATE = "barmate", "roommate"
MAX_DRINK_TRIES = 12


def _unsafe_drink(drink: dict[str, Any], cannot: tuple[str, ...]) -> bool:
    items = tuple(Ingredient(str(i), 1.0, "stk") for i in drink.get("ingredients") or ())
    return allergen_in(Dish(str(drink["name"]), 1, "", items, ()), cannot) is not None


class PartyMixin(_Base):
    def setup_party(self) -> None:
        # dato -> {"adults", "children", "allergies", "time", "lights", "lit", "drinks",
        #          "rows", "extras", "ice", "notes", "cards"}
        self.parties: dict[str, dict[str, Any]] = {}
        self.lunch_people: list[str] = []  # dem, der fik madpakke sidst
        self.last_guests: tuple[int, int] = (2, 0)  # voksne og børn sidst, til gæsteknappen

    def load_party(self, data: dict[str, Any]) -> None:
        self.lunch_people = [str(x) for x in data.get("lunch_people") or []]
        guests = data.get("last_guests")
        if isinstance(guests, list) and len(guests) == 2 and sum(map(int, guests)):
            self.last_guests = (int(guests[0]), int(guests[1]))
        self.parties = {
            str(day): dict(row)
            for day, row in (data.get("parties") or {}).items()
            if isinstance(row, dict)
        }

    def save_party(self) -> dict[str, Any]:
        today = dt_util.now().date().isoformat()
        self.parties = {day: row for day, row in self.parties.items() if day >= today}
        return {
            "parties": self.parties,
            "lunch_people": self.lunch_people,
            "last_guests": list(self.last_guests),
        }

    def guest_allergies(self, day: date) -> tuple[str, ...]:
        row = self.parties.get(day.isoformat())
        return tuple(row.get("allergies") or ()) if row else ()

    # --- madpakker -----------------------------------------------------------------------

    async def async_make_lunches(
        self, days: Iterable[date], people: Iterable[str] = (), wishes: str = ""
    ) -> list[str]:
        """Én madpakke pr. dag, bygget over aftensmaden dagen før og det, I har hjemme."""
        today = dt_util.now().date()
        chosen = sorted({d for d in days if today <= d <= today + timedelta(days=MAX_AHEAD_DAYS)})
        if not chosen or len(chosen) > MAX_LUNCHES:
            raise ServiceValidationError(self.tr("lunch_days", n=MAX_LUNCHES))
        household = household_portions(self.persons, today)
        eating = {p.person_id: p for p in household.people if p.factor > 0}
        ids = [i for i in self._person_ids(list(people)) if i in eating]
        if not ids:  # intet valgt: børnene, og er der ingen, så alle
            ids = [i for i, p in eating.items() if not p.is_adult] or list(eating)
        if not ids:
            raise ServiceValidationError(self.tr("nobody_eats"))
        units = sum(eating[i].factor for i in ids)
        settings = self.settings_on(chosen)
        evenings = {d.day: d for d in self.dinners}
        context = []
        for day in chosen:
            before = evenings.get(day - timedelta(days=1))
            if before is not None:
                items = ", ".join(i.name for i in before.dish.ingredients[:8])
                name = WEEKDAYS[self.language][day.weekday()]
                context.append(f"{name}: {before.dish.name} ({items})")
        stock = self.pantry.prompt_items(today, self.language)

        async def work() -> list[Dish]:
            await self.async_pick_ai()
            made = await make_sides(
                self.ask_ai,
                LUNCH,
                len(chosen),
                settings,
                context=context,
                use_first=stock,
                already=[e.dish.name for e in self.extras if e.kind == LUNCH],
                wishes=wishes,
            )
            return made.dishes

        dishes = await self._locked(work)
        filled = chosen[: len(dishes)]
        # En ny madpakke afløser den gamle fra kokken. Jeres egne opskrifter bliver liggende.
        for old in [e for e in self.extras if e.kind == LUNCH and e.day in filled]:
            if not old.done and not old.dish.own:
                self.extras.remove(old)
        for day, dish in zip(filled, dishes, strict=True):
            self._add_side(day, dish, len(ids), units, LUNCH)
        self.lunch_people = ids
        await self._sides_changed()
        return [d.name for d in dishes]

    def _add_side(self, day: date, dish: Dish, people: float, units: float, kind: str) -> str:
        """Læg retten på dagen. Mængderne følger, hvem der spiser, og ikke kun hvor mange."""
        dish = replace(dish, base_servings=round(dish.base_servings * people / units, 4))
        extra = Extra(uuid.uuid4().hex[:8], day, dish, float(people), kind)
        self.extras.append(extra)
        self.extras.sort(key=lambda e: e.day)
        return extra.id

    async def _sides_changed(self) -> None:
        if not self.shopping.items and self.list_stale:
            self.list_stale = False  # listen var slettet, men nu er der bedt om en ny
        await self._extras_updated()

    # --- aften med gæster --------------------------------------------------------------------

    async def async_plan_party(
        self,
        day: date,
        *,
        adults: int = 0,
        children: int = 0,
        wishes: str = "",
        allergies: Iterable[str] = (),
        starter: bool = False,
        dessert: bool = True,
        drinks: int = 2,
        at: time | None = None,
        lights: bool = True,
        keep_dish: bool = False,
        guests: Iterable[str] = (),
    ) -> dict[str, Any]:
        """Menu, drinks, én indkøbsliste og lyset til en aften med gæster."""
        today, key = dt_util.now().date(), day.isoformat()
        if not today <= day <= today + timedelta(days=MAX_AHEAD_DAYS):
            raise ServiceValidationError(self.tr("extra_day", n=MAX_AHEAD_DAYS))
        cards = self.cards(guests)
        if not adults + children:  # så er det dem på kortene
            adults = min(MAX_GUESTS, sum(c["adults"] for c in cards))
            children = min(MAX_GUESTS, sum(c["children"] for c in cards))
        if not (0 <= adults <= MAX_GUESTS and 0 <= children <= MAX_GUESTS and adults + children):
            raise ServiceValidationError(self.tr("party_guests", n=MAX_GUESTS))
        if key in self.cooked:
            raise ServiceValidationError(self.tr("easy_cooked"))
        if key in self.parties:
            raise ServiceValidationError(self.tr("party_exists"))
        current = next((d for d in self.dinners if d.day == day), None)
        if current is not None and current.is_leftovers:
            keep_dish = False
        if keep_dish and current is None:
            raise ServiceValidationError(self.tr("party_no_dish"))
        # Hvert kort for sig: der er en grænse for, hvor meget én kan have på sin liste
        rows = [list(allergies), *(c["allergies"] for c in cards)]
        clean = clean_allergies({str(i): row for i, row in enumerate(rows)})
        cannot = list(dict.fromkeys(a for found in clean.values() for a in found))
        had = [d for c in cards for v in latest(c, key) for d in v["dishes"]]
        base = self.settings
        unsafe = tuple(dict.fromkeys((*base.allergies, *cannot)))
        settings = replace(
            base,
            allergies=unsafe,
            avoid=tuple(dict.fromkeys((*base.avoid, *(a for c in cards for a in c["avoid"])))),
            max_minutes=max(base.max_minutes, PARTY_MINUTES),
            day_minutes=(),
            date_minutes=(),
            max_cold=None,
        )
        if keep_dish and current is not None and (why := settings.unsafe(current.dish)):
            raise ServiceValidationError(f"{current.dish.name}: {why}")

        # En dag, der ikke er på menuen endnu, får en plads, som kokken straks fylder ud.
        dinner = current or PlannedDinner(day, Dish(self.tr("party_dish"), 1, "", (), ()))
        dinner = replace(dinner, extra_adults=adults, extra_children=children)
        dinners = [*(d for d in self.dinners if d.day != day), dinner]
        coming = self._guest_text(adults, children)
        wish = self.tr("party_wish", guests=coming) + (f" {wishes.strip()}" if wishes else "")
        notes: list[str] = []
        sides: list[tuple[str, Dish]] = []

        async def work() -> PlanOutcome:
            await self.async_pick_ai()
            outcome = await replace_dishes(
                ask=self.ask_ai,
                provider=self.provider(),
                location=self.location,
                persons=self.persons,
                pantry=self.pantry,
                history=self.history,
                settings=settings,
                today=today,
                current=dinners,
                days=[day],
                wishes=wish,
                prices=self._price_book(today),
                shelves=self.shelves,
                done=self.done_days(self.dinners) - {day},
                unwanted=had,
            )
            main = next(d.dish for d in outcome.dinners if d.day == day)
            if not main.ingredients:
                raise PlanError(self.tr("party_failed"))
            await self._courses(sides, notes, settings, main, wish, starter, dessert, had)
            return outcome

        async def only_sides() -> None:
            await self.async_pick_ai()
            await self._courses(sides, notes, settings, dinner.dish, wish, starter, dessert, had)

        if keep_dish:
            notes += self._card_notes(dinner.dish, cards, key)
            if starter or dessert:
                await self._locked(only_sides)
            self.dinners = sorted(dinners, key=lambda d: d.day)
            self.carried.discard(key)
            if key in self.skipped:  # den var sprunget over, men nu skal den laves
                self.skipped.discard(key)
                self.history.record_served(dinner.dish.name, day)
        else:
            self._apply(await self._locked(work))
            self.milk_ok.pop(key, None)
            for days in (self.skipped, self.shifted, self.carried):
                days.discard(key)
        self.eating_out.pop(key, None)  # I spiser hjemme alligevel
        # Gik det galt før her, er intet ændret. Resten kan undværes, hvis noget ikke svarer.
        portions = household_portions(self.persons, today)
        units = day_units(
            portions, extra_adults=adults, extra_children=children, absent=dinner.absent
        )
        home = [p for p in portions.people if p.factor > 0 and p.person_id not in dinner.absent]
        eating = len(home)
        people = float(max(1, eating + adults + children))
        kinds = {STARTER: "side", DESSERT: "dessert"}
        extras = [self._add_side(day, dish, people, units, kinds[kind]) for kind, dish in sides]
        bar = await self._party_drinks(
            adults + sum(p.is_adult for p in home),
            children + sum(not p.is_adult for p in home),
            drinks,
            unsafe,
            notes,
        )
        own = {t for t in self.manual_items if manual_key(t) not in self.checked}
        self.last_guests = (adults, children)
        self.parties[key] = {
            "adults": adults,
            "children": children,
            "allergies": cannot,
            "time": at.strftime("%H:%M") if at else "",
            "lights": lights,
            "lit": False,
            "drinks": bar.get("drinks") or [],
            "ice": bar.get("ice_kg") or 0,
            # Kun det nye: står varen der i forvejen, er den jeres egen og bliver, hvis I aflyser
            "rows": [t for t in dict.fromkeys(map(str, bar.get("shopping") or ())) if t not in own],
            "extras": extras,
            "notes": notes,
            "cards": [c["id"] for c in cards],
        }
        for text in self.parties[key]["rows"]:
            self.add_manual(text)
        await self._sides_changed()
        return self.party_state()[key]

    def _card_notes(self, dish: Dish, cards: list[dict[str, Any]], day: str) -> list[str]:
        """Bliver retten på dagen, siges det, hvis gæsterne lige har fået den eller ikke kan lide
        den."""
        notes = []
        for card in cards:
            if item := avoided_in(dish, card["avoid"]):
                notes.append(self.tr("guest_avoid", dish=dish.name, item=item, names=card["name"]))
            for visit in latest(card, day):
                if any(same_dish(dish.name, d) for d in visit["dishes"]):
                    on = f"{date.fromisoformat(visit['date']):%d.%m.%Y}"
                    notes.append(self.tr("guest_had", names=card["name"], dish=dish.name, day=on))
                    break
        return notes

    def _guest_text(self, adults: int, children: int) -> str:
        parts = []
        if adults:
            parts.append(self.tr("adult_one" if adults == 1 else "adult_many", n=adults))
        if children:
            parts.append(self.tr("child_one" if children == 1 else "child_many", n=children))
        return (" og " if self.language == "da" else " and ").join(parts)

    async def _courses(
        self,
        sides: list[tuple[str, Dish]],
        notes: list[str],
        settings: Any,
        main: Dish,
        wish: str,
        starter: bool,
        dessert: bool,
        had: list[str],
    ) -> None:
        """Forret og dessert. Finder kokken ikke på noget, bliver hovedretten stående."""
        for kind, wanted in ((STARTER, starter), (DESSERT, dessert)):
            if not wanted:
                continue
            try:
                made = await make_sides(
                    self.ask_ai,
                    kind,
                    1,
                    settings,
                    context=[main.name, *(d.name for _, d in sides)],
                    already=[main.name, *(d.name for _, d in sides), *had],
                    wishes=wish,
                )
            except PlanError as err:
                notes.append(str(err))
            else:
                sides.append((kind, made.dishes[0]))

    async def _party_drinks(
        self, adults: int, children: int, each: int, cannot: tuple[str, ...], notes: list[str]
    ) -> dict[str, Any]:
        """Drinks fra BarMate til de voksne og noget uden alkohol til børnene.

        En drink, nogen ikke tåler, vælges fra, og BarMate finder en anden."""
        if not each or not self.hass.services.has_service(BARMATE, "plan_party"):
            return {}
        without: list[str] = []
        try:
            for _ in range(MAX_DRINK_TRIES):
                answer = await self._barmate(
                    "plan_party",
                    {
                        "guests": adults,
                        "children": children,
                        "drinks_per_guest": each,
                        "without": without,
                    },
                )
                unsafe = [d["id"] for d in answer.get("drinks") or () if _unsafe_drink(d, cannot)]
                if not unsafe:
                    if not answer.get("drinks"):
                        notes.append(self.tr("party_no_safe_drinks"))
                    return answer
                without += unsafe
        except (HomeAssistantError, vol.Invalid, KeyError, TypeError) as err:
            _LOGGER.warning("BarMate kunne ikke planlægge drinks: %s", err)
        notes.append(self.tr("party_no_drinks"))
        return {}

    async def async_cancel_party(self, day: date) -> None:
        """Gæsterne kommer ikke: retten bliver, men til jer selv. Det købte røres ikke."""
        key = day.isoformat()
        if key not in self.parties:
            raise ServiceValidationError(self.tr("party_none"))
        if self._lock.locked():
            raise ServiceValidationError(self.tr("busy"))
        row = self.parties.pop(key)
        self.forget_visit(key, row.get("cards") or ())
        self.extras = [e for e in self.extras if e.id not in row["extras"] or e.done]
        self._drop_party_rows(row)
        dinners = [
            replace(d, extra_adults=0, extra_children=0) if d.day == day else d
            for d in self.dinners
        ]
        self._sync_extra_rows()
        await self._recount(dinners, quiet=True)

    def _drop_party_rows(self, row: dict[str, Any]) -> None:
        for text in row.get("rows") or ():
            wanted = manual_key(text)
            if wanted not in self.checked and wanted in {manual_key(t) for t in self.manual_items}:
                self.remove_manual(wanted)

    async def async_check_party(self, now: datetime | None = None) -> bool:
        """Er det tid? Så tændes hyggelyset i RoomMate. Kun én gang."""
        now = now or dt_util.now()
        row = self.parties.get(now.date().isoformat())
        if row is None or row.get("lit") or not row.get("lights") or not row.get("time"):
            return False
        at = datetime.combine(now.date(), time.fromisoformat(row["time"]), tzinfo=now.tzinfo)
        if not at <= now < at + LATE:
            return False
        row["lit"] = True
        await self.async_save()
        if not self.hass.services.has_service(ROOMMATE, "cosy_lights"):
            return False
        await self.hass.services.async_call(ROOMMATE, "cosy_lights", {}, blocking=True)
        self.notify()
        return True

    def party_state(self) -> dict[str, dict[str, Any]]:
        """Til kortet."""
        today = dt_util.now().date().isoformat()
        dishes = {d.day.isoformat(): d.dish.name for d in self.dinners}
        names = {e.id: e.dish.name for e in self.extras}
        cards = {c["id"]: c["name"] for c in self.guest_cards}
        return {
            day: {
                "date": day,
                "adults": row["adults"],
                "children": row["children"],
                "time": row["time"],
                "lights": row["lights"],
                "drinks": row["drinks"],
                "ice": row["ice"],
                "dish": dishes.get(day),
                "sides": [names[i] for i in row["extras"] if i in names],
                "allergies": [allergen_name(a, self.language) for a in row["allergies"]],
                "notes": row["notes"],
                "who": [cards[i] for i in row.get("cards") or () if i in cards],
            }
            for day, row in sorted(self.parties.items())
            if day >= today
        }

    def helpers_state(self) -> dict[str, Any]:
        """Hvilke af de andre apps der kan hjælpe til en aften med gæster."""
        has = self.hass.services.has_service
        return {
            "barmate": has(BARMATE, "plan_party"),
            "roommate": has(ROOMMATE, "cosy_lights"),
            "fixmate": mates.has(self.hass, "fixmate", "thing"),
            "wattmate": mates.has(self.hass, "wattmate", "best"),
            "guests": list(self.last_guests),
        }
