"""Den mælk, I plejer at bruge: sødmælk, letmælk, minimælk eller skummælk.

Står der bare "mælk" i en opskrift, bruges jeres mælk. Står der en anden frisk mælk (fx
sødmælk, når I bruger letmælk), skiftes den ikke ud af sig selv: I bliver gjort opmærksom på
det og vælger selv. Alt andet med "mælk" i navnet (kokosmælk, kærnemælk, havremælk,
kondenseret mælk …) røres ikke.
"""

from __future__ import annotations

import re
from dataclasses import replace

from .ai_output import Dish
from .ingredients import normalise_name

# nøgle -> (dansk navn, engelsk navn)
MILKS: dict[str, tuple[str, str]] = {
    "soedmaelk": ("sødmælk", "whole milk"),
    "letmaelk": ("letmælk", "semi-skimmed milk"),
    "minimaelk": ("minimælk", "1% milk"),
    "skummaelk": ("skummælk", "skimmed milk"),
}
MILK_CHOICES = ("none", *MILKS)

# Bare "mælk": det, opskriften skriver, når mælketypen er ligegyldig.
_GENERIC = frozenset({"mælk", "frisk mælk", "komælk", "frisk komælk"})
_PREFIXES = ("økologisk ", "øko ", "frisk ")


def valid_milk(value: object) -> str:
    text = str(value or "none")
    return text if text in MILKS else "none"


def _core(name: str) -> str:
    # "letmælk 1,5 %" er letmælk
    key = normalise_name(re.sub(r"\d+(?:[.,]\d+)?\s*%", " ", name))
    for prefix in _PREFIXES:
        if key.startswith(prefix) and key != prefix.strip():
            key = key[len(prefix) :]
    return "skummælk" if key == "skummetmælk" else key


def is_generic_milk(name: str) -> bool:
    return normalise_name(name) in _GENERIC or _core(name) in _GENERIC


def milk_kind(name: str) -> str | None:
    """Hvilken frisk mælk et varenavn er ("Økologisk sødmælk" -> "soedmaelk"). None = ingen."""
    core = _core(name)
    return next((k for k, (da, _) in MILKS.items() if core == da), None)


def milk_name(choice: str, language: str = "da") -> str:
    da, en = MILKS[choice]
    return en if language == "en" else da


def apply_milk(dish: Dish, choice: str, language: str = "da") -> Dish:
    """Retten med jeres mælk, hvor opskriften bare skriver "mælk"."""
    if choice not in MILKS:
        return dish
    changed = False
    ingredients = []
    for ingredient in dish.ingredients:
        if not is_generic_milk(ingredient.match_name):
            ingredients.append(ingredient)
            continue
        changed = True
        if ingredient.name_da:  # engelsk menu: vist navn på engelsk, dansk navn til tilbud
            ingredients.append(
                replace(ingredient, name=milk_name(choice, "en"), name_da=MILKS[choice][0])
            )
        else:
            ingredients.append(replace(ingredient, name=milk_name(choice, language)))
    return replace(dish, ingredients=tuple(ingredients)) if changed else dish


def other_milks(dish: Dish, choice: str) -> list[str]:
    """Anden frisk mælk i opskriften end den, I bruger (navnene, som de står)."""
    if choice not in MILKS:
        return []
    found: list[str] = []
    for ingredient in dish.ingredients:
        kind = milk_kind(ingredient.match_name)
        if kind and kind != choice and ingredient.name not in found:
            found.append(ingredient.name)
    return found


def swap_milk(dish: Dish, recipe_name: str, choice: str, language: str = "da") -> Dish:
    """Brug jeres mælk i stedet for ``recipe_name`` i denne ret."""
    key = normalise_name(recipe_name)
    ingredients = []
    for ingredient in dish.ingredients:
        if normalise_name(ingredient.name) == key or normalise_name(ingredient.match_name) == key:
            if ingredient.name_da:
                ingredient = replace(
                    ingredient, name=milk_name(choice, "en"), name_da=MILKS[choice][0]
                )
            else:
                ingredient = replace(ingredient, name=milk_name(choice, language))
        ingredients.append(ingredient)
    return replace(dish, ingredients=tuple(ingredients))
