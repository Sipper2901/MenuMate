"""Er to retter for ens? Bruges, så ugens menu ikke får den samme ret to gange i ny forklædning.

Navnet alene er ikke nok: "Kyllingebryst med kartoffel-broccoli-mos og ristede tomater" og
"Kyllingebryst med kartoffel-broccoli-mos og ristede stilktomater" er den samme ret. Derfor
sammenlignes både ordene i navnet (også sammensatte ord) og selve ingredienserne.
"""

from __future__ import annotations

import re
from functools import lru_cache

from .ai_output import Dish
from .ingredients import is_staple, normalise_name, to_base

# Hovedprotein: (gruppe, ord der afslører den). Rækkefølgen betyder noget: "kyllingebryst" er
# kylling, før det kan blive noget andet.
PROTEINS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("kylling", ("kylling", "chicken", "høne", "hønse", "suppehøne", "majskylling", "landkylling")),
    ("kalkun", ("kalkun", "turkey")),
    ("and", ("andebryst", "andelår", "andesteg", "juleand", "duck")),
    ("laks", ("laks", "salmon")),
    ("tun", ("tun", "tuna")),
    ("rejer", ("reje", "tigerreje", "kæmpereje", "jomfruhummer", "shrimp", "prawn", "scampi")),
    (
        "hvid fisk",
        (
            (
                "torsk",
                "sej",
                "mørksej",
                "kuller",
                "kulmule",
                "rødspætte",
                "helleflynder",
                "hellefisk",
                "søtunge",
                "pangasius",
                "tilapia",
                "havtaske",
                "havkat",
                "skrubbe",
                "fisk",
                "cod",
                "fish",
                "haddock",
                "halibut",
                "hake",
                "plaice",
            )
        ),
    ),
    (
        "fed fisk",
        (
            "ørred",
            "havørred",
            "regnbueørred",
            "fjeldørred",
            "makrel",
            "sild",
            "sardin",
            "trout",
            "mackerel",
            "herring",
        ),
    ),
    (
        "svin",
        (
            "svin",
            "flæsk",
            "bacon",
            "skinke",
            "mørbrad",
            "kotelet",
            "nakke",
            "pork",
            "ham",
            "gris",
            "ribben",
            "spareribs",
            "kamsteg",
            "kassler",
            "pancetta",
            "stegeflæsk",
            "frilandsgris",
        ),
    ),
    ("lam", ("lam", "lamb")),
    (
        "okse",
        (
            "okse",
            "bøf",
            "beef",
            "kalv",
            "veal",
            "entrecote",
            "entrecôte",
            "ribeye",
            "culotte",
            "flanksteak",
            "tyksteg",
            "tykkam",
            "roastbeef",
            "hereford",
            "steak",
        ),
    ),
    ("hakket kød", ("hakket", "hakkekød", "hakkebøf", "kødfars", "minced", "ground")),
    (
        "pølser",
        (
            "pølse",
            "grillpølse",
            "wienerpølse",
            "wiener",
            "frankfurter",
            "cocktailpølse",
            "ristepølse",
            "medister",
            "chorizo",
            "salsiccia",
            "bratwurst",
            "sausage",
        ),
    ),
    ("æg", ("æg", "skrabeæg", "egg")),
    (
        "bælgfrugter",
        (
            "linse",
            "kikært",
            "bønne",
            "kidneybønne",
            "edamame",
            "smørbønne",
            "falafel",
            "lentil",
            "chickpea",
            "bean",
        ),
    ),
    ("tofu", ("tofu", "tempeh")),
)

# Sammenhængende retter: to retter med samme protein og en stor del af de samme ingredienser.
INGREDIENT_OVERLAP = 0.6
NAME_OVERLAP = 0.6

_STOP = frozenset(
    {
        *("med", "og", "i", "på", "af", "til", "à", "a", "la", "en", "et"),
        *("den", "det", "de", "fra", "som", "the", "with", "and", "of", "in", "on"),
    }
)


@lru_cache(maxsize=4096)
def _words(name: str) -> tuple[str, ...]:
    return tuple(
        w for w in re.findall(r"[\wæøå]+", name.casefold()) if w not in _STOP and len(w) > 1
    )


def _same_word(a: str, b: str) -> bool:
    """ "tomater" og "stilktomater" er det samme ord; "mos" og "kartoffelmos" også."""
    if a == b:
        return True
    short, long = (a, b) if len(a) <= len(b) else (b, a)
    return len(short) >= 3 and (long.endswith(short) or long.startswith(short))


def name_overlap(a: str, b: str) -> float:
    """Hvor stor en del af ordene i to retnavne, der er de samme (0-1)."""
    wa, wb = _words(a), _words(b)
    if not wa or not wb:
        return 1.0 if a.strip().casefold() == b.strip().casefold() else 0.0
    matched = sum(1 for w in wa if any(_same_word(w, x) for x in wb))
    matched_b = sum(1 for w in wb if any(_same_word(w, x) for x in wa))
    return (matched + matched_b) / (len(wa) + len(wb))


def names_overlap(a: str, b: str, share: float) -> bool:
    """Er mindst ``share`` af ordene de samme? Som ``name_overlap``, men stopper, når det er
    afgjort: historikken sammenligner hundredvis af retter med hinanden."""
    wa, wb = _words(a), _words(b)
    if not wa or not wb:
        return a.strip().casefold() == b.strip().casefold()
    total = len(wa) + len(wb)
    misses = 0
    for these, those in ((wa, wb), (wb, wa)):
        for word in these:
            if word in those or any(_same_word(word, x) for x in those):
                continue
            misses += 1
            if (total - misses) / total < share:
                return False
    return True


def protein_of(dish: Dish) -> str | None:
    """Rettens hovedprotein, fx "kylling", ud fra den tungeste proteinvare (eller navnet)."""
    best: tuple[float, str] | None = None
    for ingredient in dish.ingredients:
        group = protein_group(ingredient.match_name)
        if group is None:
            continue
        base = to_base(ingredient.amount, ingredient.unit)
        weight = base.value if base is not None and base.unit == "kg" else 0.05
        if best is None or weight > best[0]:
            best = (weight, group)
    if best is not None:
        return best[1]
    return protein_group(dish.name)


# Smager af det, men er det ikke: kyllingebouillon, fiskesauce, kyllingekrydderi.
FLAVOURINGS = ("bouillon", "bouillonterning", "fond", "krydderi", "sauce", "sovs", "stock")
# Begynder med navnet på noget kød, men er det ikke
_NOT_PROTEIN = (
    *("bøftomat", "grissini", "lambrusco", "lamel", "tunge", "hampefrø", "hampehjerter", "hemp"),
    *("æggenud", "æggeplante", "ægplante", "eggplant", "bønnespire", "skinkekryd", "pålæg"),
)
_MINCED_KINDS = ("kød", "fars", "bøf", "bøffer", "meat")


def protein_group(text: str) -> str | None:
    words = [
        w for w in re.findall(r"[\wæøå]+", normalise_name(text)) if not w.endswith(FLAVOURINGS)
    ]
    if words and words[-1] == "and":
        return "and"  # "hel and"; på engelsk står "and" aldrig sidst
    for group, starts in PROTEINS:
        # "hakket persille" og "ground cumin" er ikke kød
        minced = len(words) == 1 or any(w.endswith(_MINCED_KINDS) for w in words)
        if group == "hakket kød" and not minced:
            continue
        for word in words:
            if word.startswith("hamburger") and not word.startswith("hamburgerryg"):
                continue  # "ham" er skinke på engelsk, men en hamburger er det ikke
            if word.startswith(_NOT_PROTEIN):
                continue
            if any(word.startswith(s) for s in starts) or (group == "æg" and word.endswith("æg")):
                return group
    return None


def _ingredient_keys(dish: Dish) -> set[str]:
    keys: set[str] = set()
    for ingredient in dish.ingredients:
        if is_staple(ingredient.match_name):
            continue
        words = _words(normalise_name(ingredient.match_name))
        if words:
            keys.add(words[-1])  # "Alexandra kartofler" -> "kartofler"
    return keys


def ingredient_overlap(a: Dish, b: Dish) -> float:
    ka, kb = _ingredient_keys(a), _ingredient_keys(b)
    if not ka or not kb:
        return 0.0
    same = sum(1 for x in ka if any(_same_word(x, y) for y in kb))
    return same / min(len(ka), len(kb))


def too_similar(a: Dish, b: Dish) -> bool:
    """Er retterne så ens, at de ikke bør stå på den samme menu?"""
    if name_overlap(a.name, b.name) >= 0.85:
        return True
    same_protein = protein_of(a) is not None and protein_of(a) == protein_of(b)
    if not same_protein:
        return False
    return (
        name_overlap(a.name, b.name) >= NAME_OVERLAP
        or ingredient_overlap(a, b) >= INGREDIENT_OVERLAP + 0.15
    )
