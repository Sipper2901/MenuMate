"""Samme vare, flere navne: "fløde" i én opskrift og "piskefløde" i en anden er ét køb.

AI'en skriver varerne forskelligt fra ret til ret. Her får de ét navn, så de lægges sammen og kun
står én gang på indkøbslisten. Kun navne, der helt sikkert er den samme vare, er med."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import replace

from .ai_output import Dish
from .ingredients import normalise_name

# Navnet, der bruges -> andre navne for præcis den samme vare
_SAME: dict[str, tuple[str, ...]] = {
    "piskefløde": ("fløde", "frisk fløde", "piske fløde", "pisket fløde", "fløde til piskning"),
    # Madlavningsfløde er noget andet end fløde og piskefløde og slås aldrig sammen med dem.
    "madlavningsfløde": ("fløde til madlavning", "madfløde", "mad fløde", "let fløde"),
    "creme fraiche": ("cremefraiche", "crème fraîche", "crème fraiche", "cremefraîche"),
    "kyllingebryst": (
        "kyllingebryster",
        "kyllingebrystfilet",
        "kyllingebrystfileter",
        "kyllingefilet",
        "kyllingefileter",
    ),
    "laksefilet": (
        "laksfilet",
        "laks filet",
        "lakse filet",
        "laksefileter",
        "laksfileter",
        "filet af laks",
    ),
    "torskefilet": ("torskfilet", "torske filet", "torskefileter", "torskfileter"),
    "løg": ("gule løg", "gult løg", "almindelige løg", "almindeligt løg", "zittauerløg"),
    "rødløg": ("røde løg", "rødt løg"),
    "forårsløg": ("springløg",),
    "gulerødder": ("gulerod",),
    "kartofler": ("kartoffel",),
    "tomater": ("tomat", "friske tomater", "frisk tomat"),
    "peberfrugt": ("peberfrugter",),
    "champignon": ("champignoner", "friske champignoner", "hvide champignoner"),
    "hakkede tomater": (
        "hakkede tomater på dåse",
        "hakkede dåsetomater",
        "dåsetomater",
        "tomater på dåse",
        "hakket tomat",
    ),
    "parmesan": ("parmesanost", "revet parmesan", "friskrevet parmesan", "revet parmesanost"),
}
_LOOKUP = {normalise_name(other): name for name, others in _SAME.items() for other in others}

_PERCENT = re.compile(r"(\d{1,2})(?:[.,]\d+)?\s*%")
_FRESH = re.compile(r"^ferske?\s+")
_WHIPPING_PERCENT = 30  # fløde med mindst så meget fedt kan piskes


def same_item(name: str) -> str:
    """Navnet, varen skal have på listen. Ukendte navne kommer uændret tilbage."""
    percent = _PERCENT.search(name)
    key = normalise_name(_PERCENT.sub(" ", name))
    fresh = _FRESH.sub("", key)
    if fresh != key and fresh:  # "fersk laksefilet" og "laksefilet" er ét køb
        return same_item(fresh)
    if key in ("fløde", "frisk fløde") and percent:
        return "piskefløde" if int(percent.group(1)) >= _WHIPPING_PERCENT else "madlavningsfløde"
    if key in ("piskefløde", "madlavningsfløde", "creme fraiche"):
        return key
    return _LOOKUP.get(key, name)


def never_same(a: str, b: str) -> bool:
    """Varer, der ligner hinanden, men aldrig må byttes: piskefløde og madlavningsfløde."""
    return {normalise_name(same_item(a)), normalise_name(same_item(b))} == {
        "piskefløde",
        "madlavningsfløde",
    }


def apply_same(dish: Dish, keep: Iterable[str] = ()) -> Dish:
    """Retten med ét navn pr. vare. ``keep`` er navne, I selv har valgt (foretrukne varer)."""
    kept = {normalise_name(k) for k in keep}
    ingredients = []
    for ingredient in dish.ingredients:
        old = ingredient.match_name
        new = old if normalise_name(old) in kept else same_item(old)
        if new == old:
            ingredients.append(ingredient)
        elif ingredient.name_da:
            ingredients.append(replace(ingredient, name_da=new))
        else:
            ingredients.append(replace(ingredient, name=new))
    changed = tuple(ingredients)
    return dish if changed == dish.ingredients else replace(dish, ingredients=changed)
