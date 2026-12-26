"""Foretrukne varer: "mælk = skummælk". Den slags, man altid køber en bestemt udgave af.

Gemmes som tekst med én linje pr. vare, fx::

    mælk = skummælk
    havregryn, grovvalsede havregryn = økologiske havregryn

Til venstre for ``=`` står det, opskriften kan finde på at skrive (flere med komma), til højre
det, I køber. Et navn i opskriften skiftes ud, hvis det er præcis det samme, eller hvis det
slutter på ordet ("frisk mælk"). "Kokosmælk" er altså ikke mælk.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, replace

from .ai_output import Dish
from .i18n import msg
from .ingredients import normalise_name
from .pantry import split_commas

MAX_PREFERENCES = 40
_SPLIT = re.compile(r"\s*(?:=|->|→)\s*")


@dataclass(frozen=True, slots=True)
class Preference:
    generic: tuple[str, ...]  # det, opskriften kan finde på at skrive
    preferred: str  # det, I køber

    def matches(self, name: str) -> bool:
        key = normalise_name(name)
        if not key or key == normalise_name(self.preferred):
            return False
        return any(key == g or key.endswith(f" {g}") for g in self._keys())

    def _keys(self) -> tuple[str, ...]:
        return tuple(k for k in (normalise_name(g) for g in self.generic) if k)

    def line(self) -> str:
        return f"{', '.join(self.generic)} = {self.preferred}"


def parse_preferences(text: str | None) -> tuple[Preference, ...]:
    """Læs teksten. Linjer uden ``=`` og tomme linjer springes over."""
    found: list[Preference] = []
    for raw in (text or "").replace(";", "\n").splitlines():
        parts = _SPLIT.split(raw.strip(), maxsplit=1)
        if len(parts) != 2:
            continue
        generic = tuple(split_commas(parts[0]))
        preferred = " ".join(parts[1].split())
        if not generic or not preferred:
            continue
        # Samme vare to gange: den nyeste vinder.
        keys = {normalise_name(g) for g in generic}
        found = [p for p in found if not keys & {normalise_name(g) for g in p.generic}]
        found.append(Preference(generic, preferred))
    return tuple(found[-MAX_PREFERENCES:])


def format_preferences(prefs: Iterable[Preference]) -> str:
    return "\n".join(p.line() for p in prefs)


def set_preference(text: str | None, generic: str, preferred: str) -> str:
    """Teksten med ``generic = preferred`` lagt til (eller rettet)."""
    current = list(parse_preferences(text))
    key = normalise_name(generic)
    current = [
        replace(p, generic=tuple(g for g in p.generic if normalise_name(g) != key)) for p in current
    ]
    current = [p for p in current if p.generic]
    current.append(Preference((generic.strip(),), " ".join(preferred.split())))
    return format_preferences(current)


def remove_preference(text: str | None, generic: str) -> tuple[str, bool]:
    """Teksten uden ``generic``. Returnerer også, om der var noget at fjerne."""
    key = normalise_name(generic)
    before = list(parse_preferences(text))
    after = []
    for p in before:
        if normalise_name(p.preferred) == key:
            continue  # man kan også fjerne den ved at skrive det, man køber
        if normalise_name(", ".join(p.generic)) == key:
            continue  # kortet viser og fjerner hele linjen
        kept = tuple(g for g in p.generic if normalise_name(g) != key)
        if kept:
            after.append(replace(p, generic=kept))
    changed = format_preferences(after) != format_preferences(before)
    return format_preferences(after), changed


def preferred_for(name: str, prefs: Iterable[Preference]) -> str | None:
    for pref in prefs:
        if pref.matches(name):
            return pref.preferred
    return None


def apply_preferences(dish: Dish, prefs: Iterable[Preference]) -> Dish:
    """Retten med jeres foretrukne varer i stedet for de almindelige."""
    prefs = tuple(prefs)
    if not prefs:
        return dish
    changed = False
    ingredients = []
    for ingredient in dish.ingredients:
        wanted = preferred_for(ingredient.match_name, prefs)
        if wanted is None:
            ingredients.append(ingredient)
            continue
        changed = True
        if ingredient.name_da:  # engelsk menu: det danske navn bruges til tilbud og lager
            ingredients.append(replace(ingredient, name_da=wanted))
        else:
            ingredients.append(replace(ingredient, name=wanted))
    return replace(dish, ingredients=tuple(ingredients)) if changed else dish


def prompt_line(prefs: Iterable[Preference], language: str) -> str:
    """En sætning til AI'en, fx "Vi bruger skummælk (ikke mælk)."."""
    parts = [f"{p.preferred} ({', '.join(p.generic)})" for p in prefs]
    return msg(language, "preferences_prompt", items="; ".join(parts)) if parts else ""
