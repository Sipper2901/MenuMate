"""Hvor længe frossen mad tør op i køleskabet, og hvornår den tidligst kan bruges.

Tiderne følger USDA/FSIS («The Big Thaw») og de amerikanske landbrugsuniversiteters råd:

* op til ca. 2 kg i mindre stykker (hakket kød, filet, koteletter, fisk): et døgn,
* store hele stykker (steg, hel kylling, kalkun): et døgn pr. påbegyndt 1,8 kg,
* optøet hakket kød, fjerkræ og fisk bruges inden for 1-2 dage, hele stykker kød inden for 3-5.

Brød er ikke et spørgsmål om sikkerhed; 12 timer er bare "natten over"."""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from .ai_output import Dish
from .aisles import classify
from .pantry import Pantry, PantryItem
from .similarity import protein_group

HOURS_DAY = 24
HOURS_BREAD = 12
KG_PER_DAY = 1.8  # 4 pund, den forsigtige ende af "4-5 pund pr. døgn"
DEFAULT_DINNER = time(18, 0)
# Tages maden op kl. 18, er den klar til aftensmad kl. 17 dagen efter: tiden er kun et ca.-tal.
SLACK = timedelta(hours=3)

_BIG = re.compile(
    r"\bhel(?:e|t)?\b|steg\b|kalkun(?!bryst|filet|kød|strimler)|\band\b|\bgås\b|skinke\b|kølle"
    r"|culotte|roastbeef|nakkefilet|ribbensteg|flæskesteg|oksebryst|bov\b"
    r"|\bwhole\b(?! milk)|\bturkey\b(?! (?:breast|fillet))"
    r"|\b(?:goose|roast|brisket|ham)\b|\bduck\b(?! breast)|\bleg of\b",
    re.IGNORECASE,
)
_NOT_BIG = re.compile(
    r"hakket|skiver|tern|strimler|kogt|røget|pålæg|minced?\b|ground|slice|diced|strips|cooked|smoked",
    re.IGNORECASE,
)
# Når vægten ikke er kendt, eller tingen tælles i stk
_USUAL_KG = (
    ("kalkun", 5.0),
    ("and", 3.0),
    ("gås", 4.5),
    ("kylling", 1.5),
    ("turkey", 5.0),
    ("goose", 4.5),
    ("duck", 3.0),
    ("chicken", 1.5),
)


@dataclass(frozen=True, slots=True)
class ThawNeed:
    item: PantryItem
    hours: int
    keep_days: int  # så mange dage holder det sig optøet i køleskabet (den lave ende)


def needs_thaw(item: PantryItem) -> bool:
    """Grøntsager kan komme frosne i gryden. Alt andet i fryseren skal tø op."""
    return item.frozen and classify(item.name) not in ("produce", "frozen")


def thaw_hours(item: PantryItem) -> int:
    if classify(item.name) == "bakery":
        return HOURS_BREAD
    if not _BIG.search(item.name) or _NOT_BIG.search(item.name):
        return HOURS_DAY
    base = item.in_part("kg").base_amount()
    if base is not None and base.unit == "kg":
        weight = base.value
    else:
        weight = next((kg for word, kg in _USUAL_KG if word in item.name.casefold()), 2.0)
    return HOURS_DAY * max(1, math.ceil(weight / KG_PER_DAY - 1e-9))


def keep_days(item: PantryItem) -> int:
    minced = re.search(r"hak|fars|minced|ground", item.name, re.IGNORECASE)
    whole_meat = protein_group(item.name) in ("okse", "svin", "lam") and not minced
    return 3 if whole_meat else 1


def need_for(item: PantryItem) -> ThawNeed:
    return ThawNeed(item, thaw_hours(item), keep_days(item))


def earliest_day(taken_out: datetime, hours: int, dinner: time | None = None) -> date:
    """Den første dag, maden er tøet op til aftensmad, når den tages op nu."""
    ready = taken_out + timedelta(hours=hours) - SLACK
    day = ready.date()
    at = datetime.combine(day, dinner or DEFAULT_DINNER, tzinfo=taken_out.tzinfo)
    return day if ready <= at else day + timedelta(days=1)


def take_out_day(day: date, hours: int, hour: int, dinner: time | None = None) -> date:
    """Den seneste dag, maden kan tages op kl. ``hour`` og være klar til ``day``."""
    out = day - timedelta(days=1)
    while earliest_day(datetime.combine(out, time(hour)), hours, dinner) > day:
        out -= timedelta(days=1)
    return out


def dish_needs(dish: Dish, pantry: Pantry) -> list[ThawNeed]:
    """Det fra fryseren, retten bruger."""
    found: dict[str, ThawNeed] = {}
    for ingredient in dish.ingredients:
        item = pantry.find(ingredient.match_name)
        if item is not None and needs_thaw(item):
            found.setdefault(item.name, need_for(item))
    return list(found.values())


def longest(needs: Iterable[ThawNeed]) -> int:
    return max((n.hours for n in needs), default=0)
