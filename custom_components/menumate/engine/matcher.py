"""Hører en avisvare til en ingrediens? Enkel, forklarlig matching på ordstammer.

Dansk har mange bøjningsformer og sammensatte ord, så matchingen er bevidst
forsigtig: hellere ingen vare end en forkert vare på indkøbslisten.
"""

from __future__ import annotations

import re

from .models import Offer

_STOPWORDS = frozenset(
    {
        "og",
        "med",
        "til",
        "af",
        "i",
        "på",
        "fra",
        "eller",
        "friske",
        "frisk",
        "fersk",
        "ferske",
        "dansk",
        "danske",
        "økologisk",
        "økologiske",
        "stor",
        "store",
        "lille",
        "små",
        "hel",
        "hele",
        "ca",
        "pr",
        "pk",
        "stk",
        "kg",
        "gram",
        "liter",
    }
)
_SUFFIXES = ("erne", "ene", "er", "en", "et", "ne", "e", "r", "s")

# Udskæringer, der gør to varer forskellige, selv om de deler et dyrenavn.
CUT_WORDS = (
    "bryst",
    "lår",
    "filet",
    "mørbrad",
    "kotelet",
    "nakke",
    "bov",
    "skinke",
    "ribben",
    "vinge",
    "spegepølse",
    "pølse",
    "bacon",
    "hakket",
    "strimler",
    "tern",
    "skiver",
    "overlår",
    "underlår",
    "kam",
    "culotte",
    "tykstegsfilet",
    "bof",
    "entrecote",
)

# Ord i en avisvare, der gør den til noget andet end ingrediensen, hvis man ikke selv nævnte dem.
DEFAULT_EXCLUDES = (
    "med grønt",
    "med grøntsager",
    "hundefoder",
    "kattefoder",
    "til hunde",
    "til katte",
    "legetøj",
    "parfume",
    "shampoo",
    "vaskemiddel",
    "chips",
    "pommes frites",
    "mos",
    "færdigret",
    "snack",
)


_FOLD = str.maketrans({"æ": "e", "ø": "o", "å": "a", "é": "e", "ä": "e", "ö": "o", "ü": "u"})


def collapse(text: str) -> str:
    """Små bogstaver, uden tegnsætning, æ/ø/å lavet om til e/o/a og dobbelte
    bogstaver slået sammen. Kun til sammenligning, aldrig til visning."""
    lowered = re.sub(r"[^\wæøåéäöü]+", " ", text.casefold())
    lowered = re.sub(r"\s+", " ", lowered).strip().translate(_FOLD)
    return re.sub(r"(.)\1+", r"\1", lowered)


def _root(token: str) -> str:
    base = collapse(token)
    for suffix in _SUFFIXES:
        if base.endswith(suffix) and len(base) - len(suffix) >= 4:
            base = base[: -len(suffix)]
            break
    if len(base) > 6:
        base = base[:-1]
    return base


def _parts(token: str) -> list[str]:
    """Del et sammensat ord ved en udskæring: kyllingebryst -> kylling + bryst."""
    flat = collapse(token)
    for cut in sorted(CUT_WORDS, key=len, reverse=True):
        cut_flat = collapse(cut)
        index = flat.find(cut_flat)
        if index > 0:
            prefix = flat[:index]
            if prefix[-1] in "es" and len(prefix) - 1 >= 3:
                prefix = prefix[:-1]
            if len(prefix) >= 3:
                return [prefix, cut_flat]
    return [flat]


# Korte ingrediensord, som alligevel er meningsfulde ("æg").
_SHORT_OK = frozenset({"æg", "øl"})

# Korte ord, der ofte er slutningen af et sammensat produktnavn: basmatiris, rødløg, skiveost.
_SHORT_HEADS = frozenset(collapse(w) for w in ("ris", "løg", "ost", "kål", "æg"))

# Ord, der ender på ét af de korte ord uden at have noget med det at gøre ("frilandsgris").
_NOT_HEADED = ("gris", "frost", "kost", "rost", "post", "skal", "katalog", "dialog", "blog")


def significant_tokens(text: str) -> list[str]:
    words = re.findall(r"[\wæøå]+", text.casefold())
    return [w for w in words if w not in _STOPWORDS and (len(w) >= 3 or w in _SHORT_OK)]


def _word_has_root(token: str, flat: str) -> bool:
    """Findes ``token`` i den sammenlignelige tekst ``flat``?

    Almindelige ord må gerne stå inde i et sammensat ord. Helt korte ord (højst tre bogstaver,
    fx "ris") skal være et helt ord eller slutningen af et sammensat ord, ellers rammer "ris"
    også "frilandsgris".
    """
    root = collapse(token)
    if len(root) > 3:
        return _root(token) in flat.replace(" ", "")
    for word in flat.split():
        if word == root:
            return True
        if (
            root in _SHORT_HEADS
            and len(word) >= len(root) + 3
            and word.endswith(root)
            and not word.endswith(_NOT_HEADED)
        ):
            return True
    return False


def _cuts(text: str) -> set[str]:
    flat = collapse(text).replace(" ", "")
    return {c for c in CUT_WORDS if collapse(c) in flat}


def name_matches(
    ingredient: str, candidate: str, *, excludes: tuple[str, ...] = DEFAULT_EXCLUDES
) -> bool:
    """Passer ``candidate`` (fx et produktnavn) til ``ingredient``?"""
    tokens = significant_tokens(ingredient)
    if not tokens:
        return False
    flat = collapse(candidate)
    flat_nospace = flat.replace(" ", "")
    for token in tokens:
        parts = _parts(token)
        if len(parts) > 1:
            if not all(_root(part) in flat_nospace for part in parts):
                return False
        elif not _word_has_root(token, flat):
            return False

    ingredient_flat = collapse(ingredient)
    for phrase in excludes:
        phrase_flat = collapse(phrase)
        # Enkeltord må gerne være slutningen af et sammensat ord ("kartoffelmos").
        left = "" if " " not in phrase_flat else r"(?<!\w)"
        pattern = rf"{left}{re.escape(phrase_flat)}(?!\w)"
        in_candidate = re.search(pattern, flat)
        in_ingredient = re.search(pattern, ingredient_flat)
        if in_candidate and not in_ingredient:
            return False

    wanted = _cuts(ingredient)
    return not wanted or bool(wanted & _cuts(candidate))


_ORGANIC = re.compile(r"(?<!\w)(økolog\w*|øko(?!\w)|organic|bio(?!\w)|ø-mærk\w*)", re.IGNORECASE)


def is_organic(offer: Offer) -> bool:
    """Er varen økologisk? Kilden har intet felt for det, så vi læser navn og beskrivelse."""
    return bool(_ORGANIC.search(f"{offer.name} {offer.description or ''}"))


def offer_matches(ingredient: str, offer: Offer) -> bool:
    return name_matches(ingredient, offer.name)


# Gæt på afdeling, så vi ikke får hundemad, når vi leder efter kød.
_DEPARTMENT_HINTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "meat-and-fish",
        (
            "kød",
            "oksekød",
            "svinekød",
            "kylling",
            "kalkun",
            "flæsk",
            "bacon",
            "bøf",
            "steg",
            "frikadelle",
            "laks",
            "torsk",
            "fisk",
            "rejer",
            "makrel",
            "sild",
            "tun",
            "mørbrad",
            "kotelet",
            "medister",
            "pølse",
            "and",
            "lam",
        ),
    ),
    (
        "fruits-and-vegetables",
        (
            "kartof",
            "gulerod",
            "løg",
            "porre",
            "broccoli",
            "blomkål",
            "tomat",
            "agurk",
            "salat",
            "peberfrugt",
            "squash",
            "spinat",
            "svamp",
            "champignon",
            "æble",
            "banan",
            "citron",
            "appelsin",
            "hvidløg",
            "ingefær",
            "kål",
            "rødbede",
            "selleri",
            "majs",
            "ærter",
            "bønner",
            "avocado",
            "pastinak",
            "persille",
            "grønt",
        ),
    ),
    (
        "dairy-and-cold",
        (
            "mælk",
            "fløde",
            "smør",
            "ost",
            "yoghurt",
            "skyr",
            "æg",
            "creme fraiche",
            "cremefraiche",
            "mozzarella",
            "feta",
            "parmesan",
            "kærnemælk",
        ),
    ),
    ("frozen", ("frost", "frossen", "frosne")),
    ("bread-and-cakes", ("brød", "boller", "tortilla", "wrap", "rugbrød", "toast")),
    (
        "colonial",
        (
            "pasta",
            "spaghetti",
            "penne",
            "ris",
            "nudler",
            "mel",
            "sukker",
            "bønner dåse",
            "hakkede tomater",
            "flåede tomater",
            "kokosmælk",
            "linser",
            "kikærter",
            "bouillon",
            "ketchup",
            "sennep",
            "olie",
            "havregryn",
            "cornflakes",
            "müsli",
            "pesto",
            "tomatpuré",
        ),
    ),
)


_SUFFIX_OK = frozenset(collapse(w) for w in ("løg", "ost", "kål", "æg"))


def _hint_in_word(hint: str, word: str) -> bool:
    if len(hint) >= 4:
        return hint in word
    if hint in _SUFFIX_OK:
        return word.endswith(hint)
    return word == hint


def guess_department(ingredient: str) -> str | None:
    """Gæt på hvilken afdeling en ingrediens hører til. None hvis uvist."""
    text = collapse(ingredient)
    words = text.split()
    # "hakkede tomater" er tørvarer, ikke grønt.
    if any(collapse(p) in text for p in ("hakkede tomater", "flåede tomater", "tomatpuré")):
        return "colonial"
    for department, hints in _DEPARTMENT_HINTS:
        for hint in hints:
            hint_flat = collapse(hint)
            if " " in hint_flat:
                if hint_flat in text:
                    return department
                continue
            if any(_hint_in_word(hint_flat, word) for word in words):
                return department
    return None
