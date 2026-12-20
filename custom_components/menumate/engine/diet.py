"""Kostønsker: hvad AI'en bliver bedt om, og hvad koden selv kontrollerer bagefter.

Vegetarisk, vegansk og uden svinekød kan koden kontrollere ud fra ingredienserne, så en ret
med kød bliver afvist, selv om AI'en glemmer det. Fedtfattigt, højt protein, kulhydratfattigt,
glutenfrit og laktosefrit kan kun bede AI'en om, for det kan ikke afgøres sikkert af navne.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from enum import StrEnum

from .ai_output import Dish


class Diet(StrEnum):
    LOW_FAT = "low_fat"
    HIGH_PROTEIN = "high_protein"
    LOW_CARB = "low_carb"
    VEGETARIAN = "vegetarian"
    VEGAN = "vegan"
    GLUTEN_FREE = "gluten_free"
    LACTOSE_FREE = "lactose_free"
    NO_PORK = "no_pork"
    KID_FRIENDLY = "kid_friendly"
    ONE_POT = "one_pot"
    EXTRA_VEG = "extra_veg"


class Spice(StrEnum):
    """Hvor krydret maden må være."""

    NONE = "none"
    MILD = "mild"
    MEDIUM = "medium"
    HOT = "hot"
    VERY_HOT = "very_hot"


PROMPT_LINES: dict[Diet, str] = {
    Diet.LOW_FAT: "Retterne skal være fedtfattige: magert kød eller fisk, lidt olie, smør og "
    "fløde, og meget grønt.",
    Diet.HIGH_PROTEIN: "Retterne skal have et højt proteinindhold: en solid del kød, fisk, æg, "
    "bælgfrugter eller mejeriprodukter.",
    Diet.LOW_CARB: "Retterne skal være kulhydratfattige: lidt pasta, ris, kartofler og brød, "
    "og mere grønt og protein.",
    Diet.VEGETARIAN: "Alle retter skal være vegetariske: uden kød, fisk og skaldyr.",
    Diet.VEGAN: "Alle retter skal være veganske: uden kød, fisk, skaldyr, æg, mejeriprodukter "
    "og honning.",
    Diet.GLUTEN_FREE: "Alle retter skal være glutenfri: ingen hvede, rug, byg, havre, "
    "almindelig pasta, brød eller rasp.",
    Diet.LACTOSE_FREE: "Alle retter skal være laktosefri: ingen almindelig mælk, fløde, ost, "
    "yoghurt eller smør, medmindre varen er laktosefri.",
    Diet.NO_PORK: "Ingen retter må indeholde svinekød, bacon, skinke, flæsk eller medister.",
    Diet.KID_FRIENDLY: "Retterne skal være børnevenlige: milde, genkendelige smage, ikke for "
    "mange rå løg eller stærke sager, og gerne ting man kan spise med fingrene eller dyppe i.",
    Diet.ONE_POT: "Retterne skal kunne laves i én gryde, pande eller bradepande, så der er "
    "lidt opvask.",
    Diet.EXTRA_VEG: "Retterne skal have ekstra meget grønt: mindst to slags grøntsager i hver ret.",
}

SPICE_LINES: dict[Spice, str] = {
    Spice.NONE: "Maden må ikke være krydret: ingen chili, ingen stærke krydderier og ingen "
    "stærk karry.",
    Spice.MILD: "Maden må gerne have lidt krydderi, men kun mild: tænk på en mild karry eller "
    "paprika, og næsten ingen chili.",
    Spice.MEDIUM: "Maden må gerne være middel krydret: tydelig smag af chili eller karry, men "
    "ikke brændende.",
    Spice.HOT: "Maden må gerne være stærk: brug rigeligt med chili og stærke krydderier.",
    Spice.VERY_HOT: "Maden må gerne være meget stærk: brug masser af chili og kraftige krydderier.",
}
_SPICY = (Spice.MEDIUM, Spice.HOT, Spice.VERY_HOT)

# Stammer, der findes hvor som helst i et ord (fx "kylling" i "kyllingebryst").
_MEAT = (
    "kylling", "kalkun", "okse", "svine", "gris", "kalv", "lamme", "bacon", "skinke", "pølse",
    "medister", "frikadelle", "flæsk", "salami", "pepperoni", "chorizo", "leverpostej",
    "hakkebøf", "mørbrad", "culotte", "entrecote", "ribben", "kotelet", "schnitzel", "vildt",
    "hjort", "fasan", "kanin", "andebryst", "andelår", "leverpate", "hønsebouillon", "hønsefond",
    "hønsebryst", "hønsekød", "oksebouillon", "oksefond", "kødboller", "kødsovs", "kødpølse",
    "bøf",
)  # fmt: skip
_FISH = (
    "fisk", "laks", "torsk", "rødspætte", "makrel", "sild", "reje", "krebs", "hummer",
    "musling", "østers", "blæksprutte", "ansjos", "anchovis", "skaldyr", "kaviar", "sardin",
    "ørred", "hellefisk", "tunfisk",
)  # fmt: skip
_PORK = (
    "svine", "gris", "bacon", "skinke", "flæsk", "medister", "pølse", "hamburgerryg",
    "leverpostej", "spegepølse", "ribben",
)  # fmt: skip
_DAIRY_EGG = (
    "mælk", "fløde", "smør", "yoghurt", "skyr", "kvark", "parmesan", "mozzarella", "feta",
    "cheddar", "ricotta", "mascarpone", "fraiche", "ægge", "ægg", "honning", "kærnemælk",
    "gedeost", "flødeost", "revet ost",
)  # fmt: skip

# Skal stå som et helt ord eller være enden på et sammensat ord (fx "svinekød", "hønseæg").
_MEAT_TAIL = ("kød",)
_MEAT_EXACT = ("and", "ænder", "gås", "gæs", "gæs")
_FISH_TAIL = ("sej", "tun")
_DAIRY_TAIL = ("æg",)
_NOT_CHEESE = ("frost", "kost", "rost", "post", "most", "lost", "cost")
_PLANT = (
    "kokos", "havre", "soja", "mandel", "ris", "plante", "vegansk", "vegan", "cashew", "nød",
    "peanut", "jordnød", "sesam", "solsikke", "tahin", "vegetar",
)  # fmt: skip
# Navne, der lyder som kød, men er grønne ("bønnebøf", "linsefrikadeller", "vegetarpølse").
_VEG_PREFIX = (
    "vegetar", "vegan", "bønne", "linse", "grøntsag", "gulerod", "soja", "svampe", "kikærte",
    "tofu", "falafel", "blomkål", "aubergine", "squash", "kartoffel", "rødbede", "champignon",
    "portobello", "quorn", "plante", "kokos", "peanut", "mandel",
)  # fmt: skip
_WORD = re.compile(r"[a-zæøåéèü]+", re.IGNORECASE)


def _tokens(text: str) -> list[str]:
    return [t.lower() for t in _WORD.findall(text)]


def _has(token: str, stems: tuple[str, ...], tails: tuple[str, ...] = ()) -> bool:
    if any(stem in token for stem in stems):
        return True
    return any(token == tail or token.endswith(tail) for tail in tails)


def _cheese(token: str) -> bool:
    if token == "ost" or token.startswith("oste"):
        return True
    return token.endswith("ost") and not token.endswith(_NOT_CHEESE)


def _text_has_meat(tokens: Iterable[str]) -> str | None:
    for token in tokens:
        if token.startswith(_VEG_PREFIX):
            continue
        if token in _MEAT_EXACT or _has(token, _MEAT, _MEAT_TAIL):
            return token
    return None


def _text_has_fish(tokens: Iterable[str]) -> str | None:
    for token in tokens:
        if token in _FISH_TAIL or _has(token, _FISH):
            return token
    return None


def _text_has_dairy_egg(tokens: list[str]) -> str | None:
    for token in tokens:
        if token.startswith(_PLANT):
            continue  # fx kokosmælk, havredrik, peanutsmør
        if token in ("æg", "ost") or _cheese(token) or _has(token, _DAIRY_EGG, _DAIRY_TAIL):
            return token
    return None


def violation(dish: Dish, diets: Iterable[Diet | str]) -> str | None:
    """Hvorfor retten ikke passer til kostønskerne, eller ``None`` hvis den gør."""
    wanted = {Diet(d) for d in diets}
    if not wanted & {Diet.VEGETARIAN, Diet.VEGAN, Diet.NO_PORK}:
        return None
    parts = [dish.name, *(i.name for i in dish.ingredients)]
    for text in parts:
        tokens = _tokens(text)
        if Diet.VEGETARIAN in wanted or Diet.VEGAN in wanted:
            found = _text_has_meat(tokens) or _text_has_fish(tokens)
            if found:
                return f"ikke vegetarisk ({found})"
        if Diet.VEGAN in wanted:
            found = _text_has_dairy_egg(tokens)
            if found:
                return f"ikke vegansk ({found})"
        if Diet.NO_PORK in wanted:
            found = next((t for t in tokens if _has(t, _PORK)), None)
            if found:
                return f"indeholder svinekød ({found})"
    return None


def prompt_lines(
    diets: Iterable[Diet | str], spice: Spice | str = Spice.NONE, *, has_children: bool = False
) -> list[str]:
    """Linjer til prompten om kost og krydderi."""
    lines = [PROMPT_LINES[Diet(d)] for d in diets]
    level = Spice(spice)
    lines.append(SPICE_LINES[level])
    if has_children and level in _SPICY:
        lines.append(
            "Der er børn med: brug chili og de stærke krydderier, så de kan tilsættes ved "
            "bordet, og lad selve retten være mild."
        )
    return lines


def valid_diets(values: Iterable[str]) -> tuple[str, ...]:
    """Kun kendte kostvalg, uden dubletter og i fast rækkefølge."""
    wanted = {str(v) for v in values}
    return tuple(d.value for d in Diet if d.value in wanted)


def valid_spice(value: str | None) -> str:
    try:
        return Spice(value or Spice.NONE).value
    except ValueError:
        return Spice.NONE.value
