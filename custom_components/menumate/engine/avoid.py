"""Ting, I ikke vil have i maden: "svampe", "koriander", "rosiner".

AI'en får listen at vide, og MenuMate kontrollerer selv opskrifterne bagefter. En ret med noget
fra listen bliver afvist, så der laves en ny i stedet. Nogle ord dækker over flere varer, fx er
champignon og kantareller svampe.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from .ai_output import Dish
from .ingredients import normalise_name

MAX_AVOID = 40

# Et ord -> varer, der også hører under det. Kun danske navne: det er dem, der kontrolleres.
GROUPS: dict[str, tuple[str, ...]] = {
    "svampe": (
        "svamp",
        "champignon",
        "kantarel",
        "shiitake",
        "portobello",
        "østershat",
        "karl johan",
        "trompetsvamp",
    ),
    "nødder": (
        "nød",
        "mandel",
        "mandler",
        "valnød",
        "hasselnød",
        "cashew",
        "pekan",
        "pistacie",
        "macadamia",
        "paranød",
    ),
    "peanuts": ("peanut", "jordnød"),
    "fisk": (
        "laks",
        "torsk",
        "sej",
        "rødspætte",
        "makrel",
        "tun",
        "sild",
        "kuller",
        "ørred",
        "pangasius",
        "fiskefilet",
    ),
    "skaldyr": ("rejer", "reje", "muslinger", "musling", "krabbe", "hummer", "blæksprutte"),
    "oliven": ("oliven",),
    "koriander": ("koriander",),
    "rosiner": ("rosin",),
    "æg": ("ægge",),  # æggeblomme, æggenudler
    "tun": ("tunfisk", "tunbøf", "tunsteak"),
    "ost": ("parmesan", "mozzarella", "feta", "cheddar", "halloumi", "ricotta", "mascarpone"),
    "svinekød": ("svine", "gris", "bacon", "skinke", "flæsk", "medister", "hamburgerryg"),
}


# Ord, der ligner, men er noget andet. "Løg" er kun almindelige løg: ikke hvidløg, forårsløg,
# rødløg, skalotteløg, perleløg eller purløg. Dem skriver man for sig, hvis de skal undgås.
EXCLUDE: dict[str, tuple[str, ...]] = {
    "løg": ("hvid", "forår", "rød", "skalot", "perle", "pur", "sylte"),
    "nødder": ("muskat", "kokos"),
    "fisk": ("tørrede",),  # "soltørrede tomater" er ikke ørred
    "ørred": ("tørrede",),
    "svinekød": ("grissini",),
    "ris": ("gris", "anis", "radis"),
    "is": ("ris", "anis", "radis"),
    "æg": ("pålæg",),
    "ost": ("frost", "most", "kompost"),
    "and": ("vand",),
    "vin": ("svin",),
    "mel": ("karamel",),
    "peber": ("peberfrugt", "peberrod", "pebermynte"),
    "ærter": ("kikært", "hjært"),
    "bønner": ("kaffebøn",),
    "mælk": ("kokosmælk", "havremælk", "sojamælk", "mandelmælk", "rismælk"),
    "smør": ("jordnøddesmør", "peanutsmør", "mandelsmør", "kakaosmør"),
}
# Ord, der kun rammer sig selv som et helt ord, ikke sidst i et sammensat ord.
WHOLE_WORD = frozenset({"løg", "te"})


def parse_avoid(text: str | Iterable[str] | None) -> tuple[str, ...]:
    """Listen som tekst (komma eller linjer) eller som liste. Dubletter fjernes."""
    if text is None:
        return ()
    parts = re.split(r"(?<!\d),|,(?!\d)|[;\n]", text) if isinstance(text, str) else list(text)
    found: list[str] = []
    for part in parts:
        clean = " ".join(str(part).split()).strip(" .")
        if clean and normalise_name(clean) not in {normalise_name(f) for f in found}:
            found.append(clean)
    return tuple(found[:MAX_AVOID])


def format_avoid(items: Iterable[str]) -> str:
    return ", ".join(items)


def _terms(item: str) -> tuple[str, ...]:
    key = normalise_name(item)
    extra = GROUPS.get(key, ())
    # "svampe" skal også fange "svamp", og "rosiner" "rosin": tag en kort stamme med.
    stem = key[:-1] if key.endswith(("e", "r")) and len(key) > 4 else key
    # "tomater" skal også fange "tomat"
    short = key[:-2] if key.endswith("er") and len(key) > 5 else key
    return tuple(dict.fromkeys([key, stem, short, *extra]))


def _hit(name: str, term: str, exclude: tuple[str, ...] = ()) -> bool:
    if not term:
        return False
    words = normalise_name(name).split()
    if any(x in w for w in words for x in exclude):
        return False  # fx "røde løg" eller "hvidløgsfed", når der står "løg" på listen
    if term in WHOLE_WORD:
        return term in words
    if len(term) <= 3:  # korte ord som "tun": hele ord eller sidst i et sammensat ord
        return any(w == term or w.endswith(term) for w in words)
    return term in " ".join(words)


def avoids_name(name: str, avoid: Iterable[str]) -> bool:
    """Er varen en af dem på listen?"""
    return any(
        _hit(name, t, EXCLUDE.get(normalise_name(item), ())) for item in avoid for t in _terms(item)
    )


def avoided_in(dish: Dish, avoid: Iterable[str]) -> str | None:
    """Det første fra listen, retten indeholder, ellers None."""
    for item in avoid:
        terms = _terms(item)
        exclude = EXCLUDE.get(normalise_name(item), ())
        for ingredient in dish.ingredients:
            names = [ingredient.name, ingredient.match_name]
            if any(_hit(n, t, exclude) for n in names for t in terms):
                return item
    return None
