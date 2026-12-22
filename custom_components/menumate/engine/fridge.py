"""Én ret til i dag ud fra det, der er i huset. Helt adskilt fra ugens menu."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import date
from typing import Any

from .ai_output import Dish
from .history import History, RepeatRules
from .i18n import msg
from .models import Person
from .pantry import Pantry, PantryItem
from .planner import AskFn, PlanRequest, generate_dishes
from .portions import household_portions
from .pricebook import PriceBook
from .progress import report
from .recipes import recipe_from_dict, recipe_to_dict
from .service import PlanError, PlanSettings
from .shopping import ShoppingItem, build_shopping_list

SUGGESTIONS = 2  # AI'en laver et par forslag, og det med færrest manglende varer vælges
MAX_REMEMBERED = 6  # så mange tidligere forslag undgås, når man beder om et andet


@dataclass(frozen=True, slots=True)
class FridgeDish:
    dish: Dish
    have: tuple[PantryItem, ...]  # det, der er skrevet ind ud over lageret
    use_pantry: bool
    units: float  # voksenportioner
    missing: tuple[ShoppingItem, ...]
    minutes: int
    wishes: str = ""
    earlier: tuple[str, ...] = field(default=())  # tidligere forslag fra de samme varer

    def to_dict(self) -> dict[str, Any]:
        return {
            "dish": recipe_to_dict(self.dish),
            "have": [i.to_dict() for i in self.have],
            "use_pantry": self.use_pantry,
            "units": self.units,
            "missing": [i.to_dict() for i in self.missing],
            "minutes": self.minutes,
            "wishes": self.wishes,
            "earlier": list(self.earlier),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | None) -> FridgeDish | None:
        if not data:
            return None
        try:
            dish = recipe_from_dict(data["dish"])
            if dish is None:
                return None
            return cls(
                dish=dish,
                have=tuple(PantryItem.from_dict(i) for i in data.get("have") or ()),
                use_pantry=bool(data.get("use_pantry", True)),
                units=float(data["units"]),
                missing=tuple(ShoppingItem.from_dict(i) for i in data.get("missing") or ()),
                minutes=int(data.get("minutes") or 45),
                wishes=str(data.get("wishes") or ""),
                earlier=tuple(str(n) for n in data.get("earlier") or ()),
            )
        except (KeyError, TypeError, ValueError):
            return None


def in_house(pantry: Pantry, have: tuple[PantryItem, ...], use_pantry: bool) -> Pantry:
    """Lageret (hvis det skal med) plus det, der er skrevet ind. Det rigtige lager røres ikke."""
    together = Pantry(list(pantry.items) if use_pantry else [])
    for item in have:
        together.add(item)
    return together


def missing_items(
    dish: Dish,
    units: float,
    house: Pantry,
    settings: PlanSettings,
    prices: PriceBook | None = None,
) -> tuple[ShoppingItem, ...]:
    """Det, der skal købes for at lave retten, med et skøn over prisen."""
    shopping = build_shopping_list(
        [dish],
        units,
        house,
        {},
        staples=settings.staples,
        language=settings.language,
        prices=prices,
        packs=settings.meat_packs,
    )
    return tuple(shopping.to_buy)


async def make_fridge_dish(
    *,
    ask: AskFn,
    persons: list[Person],
    pantry: Pantry,
    have: tuple[PantryItem, ...],
    use_pantry: bool,
    settings: PlanSettings,
    today: date,
    minutes: int,
    wishes: str = "",
    earlier: tuple[str, ...] = (),
    prices: PriceBook | None = None,
) -> FridgeDish:
    lang = settings.language
    if not persons:
        raise PlanError(msg(lang, "no_persons"))
    house = in_house(pantry, have, use_pantry)
    if not house.items:
        raise PlanError(msg(lang, "fridge_empty"))
    portions = household_portions(persons, today)
    if portions.total_units <= 0:
        raise PlanError(msg(lang, "nobody_eats"))

    # Det, der er skrevet ind, er det, man står og kigger på: det nævnes først.
    first = Pantry(list(have)).prompt_items(today, lang)
    rest = [t for t in house.prompt_items(today, lang) if t not in first] if use_pantry else []
    wish = msg(lang, "fridge_wish")
    request = PlanRequest(
        dinners=SUGGESTIONS,
        max_minutes=minutes,
        adults=max(portions.adults, 1),
        children_ages=tuple(sorted(p.age for p in portions.people if not p.is_adult)),
        use_first=tuple(first + rest),
        wishes=" ".join(w for w in (settings.wishes.strip(), wish, wishes.strip()) if w),
        diets=settings.diets,
        spice=settings.spice,
        seasoning=settings.seasoning,
        language=lang,
        detail=settings.detail,
        avoid=settings.avoid,
        soft_avoid=settings.soft_avoid,
    )
    report("target", count=SUGGESTIONS, pool=SUGGESTIONS)
    # Gentagelsesreglerne gælder ugens menu. Her bestemmer køleskabet, så kun tidligere forslag
    # og retter, der aldrig må komme igen, undgås.
    generation = await generate_dishes(
        ask, request, History(), RepeatRules(), today, max_attempts=2, extra_avoid=list(earlier)
    )
    dishes = [settings.adapt(d) for d in generation.dishes]
    if not dishes:
        detail = generation.last_error or msg(lang, "no_usable_dishes")
        raise PlanError(msg(lang, "fridge_failed", detail=detail))
    options = [(missing_items(d, portions.total_units, house, settings, prices), d) for d in dishes]
    missing, dish = min(
        options, key=lambda x: (len(x[0]), sum(i.guess or i.price or 0 for i in x[0]))
    )
    return FridgeDish(
        dish=replace(dish, own=False),
        have=have,
        use_pantry=use_pantry,
        units=portions.total_units,
        missing=missing,
        minutes=minutes,
        wishes=wishes.strip(),
        earlier=(*earlier, dish.name)[-MAX_REMEMBERED:],
    )
