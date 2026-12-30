"""Gemte uger og ugens næring.

En gemt uge er retterne fra en menu, I var glade for, med den ugedag, de stod på. Når den bruges
igen, lægges de på de samme ugedage. Er en dag optaget, flytter retten til en tom dag."""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from .ai_output import Dish
from .ingredients import is_staple
from .matcher import name_matches
from .nutrition import dish_nutrition, grams, lookup
from .planner import PlannedDinner
from .similarity import FLAVOURINGS, normalise_name, protein_group
from .themes import FISH_GROUPS, is_fish

ONE_DAY = timedelta(days=1)
ON_OFFER = 0.85  # et tilbud skal være mindst 15 % under normalprisen for at tælle med
FEW, SHARE = 3, 0.25  # så mange af ugens varer, og så stor en del, før en uge er værd at foreslå
RESTED = 14  # dage, siden ugen sidst blev brugt
MAX_LOOK, MAX_NAMES = 10, 120  # uger og varer, der bliver slået op på en gang

# Det grønne og frugten i ``nutrition.TABLE``. Kartofler tæller ikke med i "600 g om dagen".
GREENS = frozenset(
    {
        *("broccoli", "blomkål", "gulerødder", "gulerod", "løg", "rødløg", "forårsløg", "hvidløg"),
        *("tomater", "tomat", "hakkede tomater", "flåede tomater", "passata", "peberfrugt"),
        *("squash", "agurk", "spinat", "salat", "champignon", "champignoner", "svampe", "porre"),
        *("ærter", "majs", "hvidkål", "spidskål", "rødkål", "grønne bønner", "aubergine"),
        *("selleri", "pastinak", "rødbeder", "avocado", "æble", "æbler", "ananas", "banan"),
        *("bananer", "pære", "pærer", "appelsin", "appelsiner", "rabarber", "kirsebær", "bær"),
        *("vandmelon", "honningmelon", "sukkerærter", "citron", "lime", "persille", "ingefær"),
        *("purløg", "basilikum", "koriander", "linser", "røde linser", "kikærter", "bønner"),
        "kidneybønner",
    }
)


@dataclass(frozen=True, slots=True)
class SavedDish:
    weekday: int  # 0 = mandag
    dish: Dish
    twice: bool = False  # der var rester af den dagen efter

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"weekday": self.weekday, "dish": self.dish.to_dict()}
        return {**data, "twice": True} if self.twice else data

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> SavedDish:
        weekday = int(raw["weekday"])
        if not 0 <= weekday <= 6:
            raise ValueError(weekday)
        return cls(weekday, Dish.from_dict(raw["dish"]), bool(raw.get("twice")))


def saved_from(dinners: Iterable[PlannedDinner]) -> list[SavedDish]:
    """Retterne, der blev lavet. Rester og måltider fra fryseren er ikke retter for sig selv."""
    rows = sorted(dinners, key=lambda d: d.day)
    return [
        SavedDish(d.day.weekday(), d.dish, any(x.eats_from(d.day) for x in rows))
        for d in rows
        if not d.is_leftovers
    ]


def week_goods(dishes: Iterable[Dish], skip: Collection[str], staples: Any) -> list[str]:
    """Varerne, ugen skal købe ind til. Basisvarer og det, der er hjemme (``skip``), tæller ikke."""
    found: dict[str, str] = {}
    for dish in dishes:
        for i in dish.ingredients:
            name = i.match_name
            if not is_staple(name, staples) and not any(name_matches(name, x) for x in skip):
                found.setdefault(normalise_name(name), name)
    return list(found.values())


def worth_it(found: int, goods: int) -> bool:
    return found >= FEW and found >= goods * SHARE


@dataclass(frozen=True, slots=True)
class Placed:
    dishes: dict[date, Dish]
    leftovers: dict[date, date]  # dagen med rester -> dagen, retten bliver lavet
    left: list[str]  # retter, der ikke var plads til


def place(rows: Iterable[SavedDish], days: Collection[date], empty: Collection[date]) -> Placed:
    """Læg retterne på ``days``. Kun de tomme dage (``empty``) må få en ret fra en anden ugedag."""
    by_weekday = {d.weekday(): d for d in sorted(days, reverse=True)}
    dishes: dict[date, Dish] = {}
    twice: set[date] = set()
    waiting: list[SavedDish] = []
    for row in rows:
        day = by_weekday.get(row.weekday)
        if day is None or day in dishes:
            waiting.append(row)
            continue
        dishes[day] = row.dish
        if row.twice:
            twice.add(day)
    leftovers = {
        day + ONE_DAY: day
        for day in sorted(twice)
        if day + ONE_DAY in days and day + ONE_DAY not in dishes
    }
    free = [d for d in sorted(empty) if d in days and d not in dishes and d not in leftovers]
    for day, row in zip(free, waiting, strict=False):
        dishes[day] = row.dish
    return Placed(dishes, leftovers, [r.dish.name for r in waiting[len(free) :]])


def _fish_grams(dish: Dish) -> float:
    return sum(
        grams(i.match_name, i.amount, i.unit, lookup(i.match_name)) or 0
        for i in dish.ingredients
        if protein_group(i.match_name) in FISH_GROUPS
        and not normalise_name(i.match_name).endswith(FLAVOURINGS)
    )


def _green_grams(dish: Dish) -> float:
    total = 0.0
    for i in dish.ingredients:
        key = lookup(i.match_name)
        if key in GREENS:
            total += grams(i.match_name, i.amount, i.unit, key) or 0
    return total


def week_nutrition(dinners: Iterable[PlannedDinner]) -> list[dict[str, Any]]:
    """Næringen uge for uge, pr. voksenportion. Tallene er gennemsnit pr. aftensmad.

    ``known`` er de aftener, tallene bygger på: en ret med for mange ukendte varer er ikke med."""
    weeks: dict[date, list[Dish]] = {}
    for d in sorted(dinners, key=lambda x: x.day):
        weeks.setdefault(d.day - timedelta(days=d.day.weekday()), []).append(d.dish)
    result = []
    for monday, dishes in weeks.items():
        known = [n["per_portion"] for n in map(dish_nutrition, dishes) if n]
        row: dict[str, Any] = {
            "monday": monday.isoformat(),
            "dinners": len(dishes),
            "known": len(known),
            "fish_days": sum(is_fish(d) for d in dishes),
            "fish_g": round(sum(_fish_grams(d) / d.base_servings for d in dishes)),
            "greens_g": round(sum(_green_grams(d) / d.base_servings for d in dishes) / len(dishes)),
        }
        for key in ("kcal", "protein", "fat", "carbs") if known else ():
            row[key] = round(sum(n[key] for n in known) / len(known))
        result.append(row)
    return result
