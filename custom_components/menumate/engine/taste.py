"""Lær af bedømmelserne: en vare, der går igen i retter, nogen ikke kunne lide, bruges helst ikke.

Bedømmelser gælder en hel ret. Har Emil sagt *Ikke for mig* til to retter med aubergine og ingen
af husstandens hits har aubergine, er det nok auberginen, han ikke bryder sig om. Det bliver et
blødt ønske til AI'en (aldrig med navne) og vises i kortet, hvor man kan sætte det på
*Undgå*-listen, hvis det passer.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from .history import History, same_dish
from .ingredients import DEFAULT_STAPLES, clean_name, is_staple, normalise_name
from .matcher import collapse
from .models import Verdict

MIN_DISHES = 2  # så mange forskellige retter skal varen være i, før den regnes for upopulær
MAX_LEARNED = 8
# Basisvarer, der er i så mange retter, at de ikke siger noget om, hvad man ikke kan lide.
_BASE = frozenset(
    {
        "ris", "pasta", "spaghetti", "nudler", "kartofler", "kartoffel", "brød", "tortilla",
        "couscous", "bulgur", "løg", "rødløg", "hvidløg", "gulerødder", "gulerod", "tomat",
        "tomater", "hakkede tomater", "bouillon", "fløde", "mælk", "smør", "ost", "æg",
    }
)  # fmt: skip
# Mængde og enhed foran navnet, som de står i historikken: "500 g hakket oksekød".
_AMOUNT = re.compile(
    r"^\s*[\d.,½¼¾/]+\s*(?:kg|g|l|dl|cl|ml|stk|pcs|spsk|tsk|tbsp|tsp|fed|bundt|dåse|dåser|pose|poser|pakke|pakker|glas|skiver?|knsp)?\.?\s+",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class Learned:
    item: str  # varen, som den står i opskriften
    people: tuple[str, ...]  # person-id'er; tom = hele husstanden
    dishes: tuple[str, ...]  # retterne, den var i


def ingredient_key(text: str) -> str:
    """Varen uden mængde, så "500 g hakket oksekød" og "hakket oksekød" er det samme."""
    name = _AMOUNT.sub("", str(text))
    return collapse(normalise_name(clean_name(name)))


def _keys(lines: Iterable[str], staples: Iterable[str]) -> dict[str, str]:
    found: dict[str, str] = {}
    staples = tuple(staples)
    for line in lines:
        key = ingredient_key(line)
        name = _AMOUNT.sub("", str(line)).strip()
        if not key or len(key) < 3 or is_staple(name, staples) or is_staple(name):
            continue
        if normalise_name(clean_name(name)) in _BASE or key in _BASE:
            continue
        found.setdefault(key, clean_name(name))
    return found


def learned_dislikes(
    history: History,
    recipes: Mapping[str, Iterable[str]],
    household_ids: Iterable[str],
    *,
    avoid: Iterable[str] = (),
    staples: Iterable[str] = DEFAULT_STAPLES,
) -> list[Learned]:
    """Varer, der har været i mindst ``MIN_DISHES`` retter, som nogen ikke kunne lide.

    ``recipes`` er rettens ingredienser nøglet på navn (fra menuen og historikken). Varer, der er
    med i et hit eller en ret, der var ganske fin, og basisvarer som ris og løg regnes ikke for
    upopulære, og det, der allerede står på *Undgå*, kommer ikke
    med igen.
    """
    household = tuple(household_ids)
    staples = tuple(staples)
    known_avoid = {ingredient_key(a) for a in avoid}

    exact = {normalise_name(name): list(lines) for name, lines in recipes.items()}

    def lines_for(dish: str) -> list[str]:
        found = exact.get(normalise_name(dish))
        if found is not None:
            return found
        for name, lines in recipes.items():
            if same_dish(name, dish):
                return list(lines)
        return []

    latest = [e for e in history.entries if e.verdict and history.latest_for(e.dish) is e]
    liked: set[str] = set()
    for entry in latest:
        if entry.verdict in (Verdict.HIT, Verdict.FINE):
            liked.update(_keys(lines_for(entry.dish), staples))

    # vare -> (navn, person -> retter)
    seen: dict[str, tuple[str, dict[str, set[str]]]] = {}
    for entry in latest:
        if entry.verdict is not Verdict.DISLIKE:
            continue
        who = entry.disliked_by or ("",)
        for key, name in _keys(lines_for(entry.dish), staples).items():
            if key in liked or key in known_avoid:
                continue
            _, people = seen.setdefault(key, (name, {}))
            for person in who:
                people.setdefault(person, set()).add(entry.dish)

    result: list[Learned] = []
    for _key, (name, people) in seen.items():
        everyone = people.get("", set())
        persons = []
        dishes: set[str] = set()
        for person, found in people.items():
            if person and len(found | everyone) >= MIN_DISHES:
                persons.append(person)
                dishes |= found | everyone
        if len(everyone) >= MIN_DISHES:
            persons, dishes = [], set(everyone).union(*people.values())
        elif not persons:
            continue
        if persons and set(household) and set(persons) >= set(household):
            persons = []
        result.append(Learned(name, tuple(sorted(persons)), tuple(sorted(dishes))))
    result.sort(key=lambda x: (-len(x.dishes), x.item))
    return result[:MAX_LEARNED]
