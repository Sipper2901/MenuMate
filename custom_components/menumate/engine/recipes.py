"""Jeres egne opskrifter, som kokken blander med AI'ens retter.

En egen opskrift er en almindelig ``Dish`` med ``own=True``. Når en menu laves, vælges op til et
antal af dem (dem, der ikke er spist for nylig, passer i tiden og ikke strider mod kost eller
undgå-listen), og AI'en laver resten. Opskrifterne gælder for 4 voksenportioner, ligesom AI'ens,
og skaleres til husstanden.
"""

from __future__ import annotations

import random
import re
from dataclasses import replace
from datetime import date
from typing import Any

from .ai_output import BASE_SERVINGS, Dish, Ingredient
from .avoid import avoided_in
from .diet import violation as diet_violation
from .history import History, RepeatRules, Verdict, same_dish
from .ingredients import clean_name
from .pantry import parse_pantry_text, split_pantry_text

MAX_RECIPES = 200
MAX_PER_MENU = 7

_LINES = re.compile(r"[\n;]+")


def parse_ingredients(text: str) -> list[Ingredient]:
    """Ingredienser skrevet som tekst, én pr. linje eller adskilt af komma:
    "400 g pasta", "2 dåser hakkede tomater", "salt". Rejser ``ValueError`` uden ingredienser."""
    from .webrecipe import NOTE  # undgå ring-import

    found: list[Ingredient] = []
    for line in _LINES.split(text or ""):
        for n, part in enumerate(split_pantry_text(line)):
            if n and NOTE.match(part):
                continue  # "1 løg, finthakket": det sidste er ikke en vare
            item = parse_pantry_text(part)
            amount = item.amount if item.amount is not None else 1.0
            unit = item.unit or "stk"
            found.append(Ingredient(clean_name(item.name), float(amount), unit))
    if not found:
        raise ValueError("no ingredients")
    return found


def parse_steps(text: str) -> list[str]:
    """Trin, én pr. linje. Tal foran ("1.", "2)") fjernes."""
    steps = []
    for line in (text or "").splitlines():
        line = re.sub(r"^\s*(\d+[.)]|[-•*])\s*", "", line).strip()
        if line:
            steps.append(line)
    return steps


def make_recipe(
    name: str,
    minutes: int,
    ingredients: str | list[Ingredient],
    steps: str | list[str] = "",
    description: str = "",
    servings: float = BASE_SERVINGS,
) -> Dish:
    ings = parse_ingredients(ingredients) if isinstance(ingredients, str) else list(ingredients)
    if not ings:
        raise ValueError("no ingredients")
    step_list = parse_steps(steps) if isinstance(steps, str) else [s for s in steps if s]
    return Dish(
        name=" ".join(str(name).split()),
        minutes=max(1, int(minutes)),
        description=" ".join(str(description).split()),
        ingredients=tuple(ings),
        steps=tuple(step_list),
        base_servings=float(servings) if servings and servings > 0 else BASE_SERVINGS,
        own=True,
    )


def recipe_to_dict(dish: Dish) -> dict[str, Any]:
    return dish.to_dict()


def recipe_from_dict(data: dict[str, Any]) -> Dish | None:
    try:
        return replace(Dish.from_dict(data), own=True)
    except (KeyError, TypeError, ValueError):
        return None


def pick_own(
    recipes: list[Dish],
    count: int,
    *,
    history: History,
    rules: RepeatRules,
    today: date,
    max_minutes: int,
    diets: tuple[str, ...] = (),
    avoid: tuple[str, ...] = (),
    exclude: list[str] | None = None,
    language: str = "da",
    rng: random.Random | None = None,
) -> list[Dish]:
    """Vælg op til ``count`` egne opskrifter til en ny menu. Hits kommer først i køen."""
    if count <= 0 or not recipes:
        return []
    rng = rng or random.Random()
    exclude = exclude or []
    usable: list[Dish] = []
    for dish in recipes:
        if dish.minutes > max_minutes:
            continue
        if any(same_dish(dish.name, other) for other in exclude):
            continue
        if history.check(dish.name, today, rules).blocked:
            continue
        if diets and diet_violation(dish, diets, language):
            continue
        if avoid and avoided_in(dish, avoid):
            continue
        usable.append(dish)
    rng.shuffle(usable)

    def hit(dish: Dish) -> int:
        entry = history.latest_for(dish.name)
        return 0 if entry is not None and entry.verdict is Verdict.HIT else 1

    usable.sort(key=hit)
    return usable[: min(count, MAX_PER_MENU)]
