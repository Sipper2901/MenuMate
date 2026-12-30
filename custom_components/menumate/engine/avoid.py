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

# Et ord -> varer, der også hører under det. De engelske ord står i ENGLISH.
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
    "oliven": ("olivenolie",),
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
# Skrevet på engelsk: det danske ord, hvis varer også skal findes, og engelske navne som hele ord.
_FISH = (
    "fish salmon cod tuna mackerel herring trout haddock plaice pollock halibut anchovy anchovies"
)
_NUTS = "nut nuts almond almonds walnut walnuts hazelnut hazelnuts cashew cashews pecan pecans"
_CHEESE = "cheese parmesan mozzarella feta cheddar halloumi ricotta mascarpone gouda brie"
ENGLISH: dict[str, tuple[str, frozenset[str]]] = {
    key: (danish, frozenset(words.split()))
    for keys, danish, words in (
        (
            "mushroom mushrooms",
            "svampe",
            "mushroom mushrooms champignon champignons chanterelle chanterelles portobello",
        ),
        ("nut nuts", "nødder", f"{_NUTS} pistachio pistachios macadamia macadamias"),
        ("fish", "fisk", _FISH),
        (
            "shellfish seafood",
            "skaldyr",
            "shellfish shrimp shrimps prawn prawns mussel mussels crab lobster squid clam clams",
        ),
        ("cheese", "ost", _CHEESE),
        ("egg eggs", "æg", "egg eggs"),
        ("pork", "svinekød", "pork bacon ham gammon prosciutto pancetta chorizo"),
        ("raisin raisins", "rosiner", "raisin raisins"),
        ("olive olives", "oliven", "olives"),
        ("coriander cilantro", "koriander", "coriander cilantro"),
    )
    for key in keys.split()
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


def _single(key: str) -> str:
    """Engelsk ental: "tomatoes" skal også fange "tomato". Tomt, når ordet ikke er i flertal."""
    one = key[:-2] if key.endswith("oes") else key[:-1] if key.endswith("s") else ""
    return one if len(one) > 3 else ""


def _matches(names: Iterable[str], item: str) -> bool:
    """Hører et af navnene under det, der står på listen?"""
    names, key = list(names), normalise_name(item)
    if key in ENGLISH:
        danish, words = ENGLISH[key]
        # «Eggplant» og «olive oil» er noget andet, så de engelske ord skal stå for sig selv
        found = any(words & set(normalise_name(n).split()) for n in names)
        return found or _matches(names, danish)
    exclude, one = EXCLUDE.get(key, ()), _single(key)
    if one and any(w.endswith(one) for n in names for w in normalise_name(n).split()):
        return True
    return any(_hit(n, t, exclude) for n in names for t in _terms(item))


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
    return any(_matches([name], item) for item in avoid)


def avoided_in(dish: Dish, avoid: Iterable[str]) -> str | None:
    """Det første fra listen, retten indeholder, ellers None."""
    for item in avoid:
        if any(_matches([i.name, i.match_name], item) for i in dish.ingredients):
            return item
    return None
