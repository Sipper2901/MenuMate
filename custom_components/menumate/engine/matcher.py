"""Hører en avisvare til en ingrediens? Enkel, forklarlig matching på ordstammer.

Dansk har mange bøjningsformer og sammensatte ord, så matchingen er bevidst
forsigtig: hellere ingen vare end en forkert vare på indkøbslisten.
"""

from __future__ import annotations

import re
from functools import lru_cache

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
        "øko",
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
    "hakkede tomater",
    "flåede tomater",
    "soltørrede",
    "sweet chili",
    "søde kartofler",
    "sødkartofler",
    # "Cupnudler oksekød" er nudler, ikke oksekød.
    "nudler",
    "nudel",
    "noodles",
    "ramen",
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


# Sammensatte ord, der er en anden vare end deres sidste (eller første) led: hvidløg er ikke løg,
# og kokosmælk er ikke mælk.
NOT_A_KIND_OF: dict[str, tuple[str, ...]] = {
    "løg": ("hvidløg", "rødløg", "forårsløg", "purløg", "skalotteløg", "perleløg"),
    "smør": ("jordnøddesmør", "peanutsmør", "mandelsmør", "kakaosmør", "smørrebrød", "smørdej"),
    "æg": ("påskeæg", "chokoladeæg", "pålæg"),
    "ris": ("grødris",),
    "peber": ("cayennepeber", "peberfrugt", "citronpeber"),
    "mælk": (
        *("kokosmælk", "kærnemælk", "havremælk", "sojamælk", "mandelmælk", "rismælk"),
        *("mælkechokolade", "mælkesnitte", "mælkeskummer"),
    ),
    "fløde": ("madlavningsfløde", "madfløde", "flødeost", "flødeboller", "flødeis", "kaffefløde"),
    "ost": ("flødeost", "smøreost", "smelteost", "hytteost", "leverpost"),
    "salat": (
        *("kartoffelsalat", "pastasalat", "tunsalat", "rejesalat", "skinkesalat", "hønsesalat"),
        *("æggesalat", "laksesalat", "karrysalat"),
    ),
    "sukker": ("sukkerærter", "sukkerfri"),
    "bønner": ("kaffebønner", "bønnespirer"),
    "ærter": ("kikærter",),
    "citron": ("citrongræs", "citronmelisse", "citronmåne", "citronpeber"),
    "lime": ("limeblade",),
    "persille": ("persillerod", "persillerødder"),
    "pasta": ("tomatpasta", "karrypasta", "currypasta", "chilipasta", "misopasta", "pastasalat"),
    "hvidløg": ("hvidløgsbrød", "hvidløgssmør", "hvidløgsflutes"),
    "kartofler": ("kartoffelsalat",),
    "ingefær": ("ingefærøl", "ingefærshot"),
    "kylling": ("kyllingesalat", "kyllingenuggets", "kyllingepølse"),
    "laks": ("laksesalat",),
    "rejer": ("rejesalat", "rejeost"),
    "skinke": ("skinkesalat", "skinkeost"),
    "honning": ("honningmelon", "honningsennep"),
    "chokolade": ("chokolademælk", "chokoladeis"),
    "yoghurt": ("yoghurtis",),
    "kokos": ("kokosmælk", "kokosfløde"),
    "vand": ("vandmelon", "vandkastanjer"),
    "peanuts": ("peanutbutter",),
    "salt": ("saltstænger", "saltlakrids"),
    "kaffe": ("kaffefiltre", "kaffefilter", "kaffefløde", "kaffemaskine"),
    "brød": ("brødrister", "brødkasse"),
    "æbler": ("æbleskiver",),
}
# Slutninger, der gør råvaren til et andet produkt: kartoffelmel, tomatsauce, kyllingebouillon.
_PRODUCT_ENDINGS = tuple(
    collapse(w)
    for w in (
        *("mel", "sauce", "sovs", "suppe", "bouillon", "fond", "krydderi", "pulver", "puré"),
        *("pure", "ketchup", "juice", "saft", "marmelade", "dressing", "postej", "pålæg", "kiks"),
        *("olie", "eddike", "kage", "kager", "vand", "most", "lasagne"),
        "smag",  # "oksekødssmag"
    )
)


# Efter stammen, så "citron" og "citroner" er det samme.
_OTHER_GOODS = {_root(k): frozenset(_root(w) for w in v) for k, v in NOT_A_KIND_OF.items()}


@lru_cache(maxsize=4096)
def _other_goods(token: str) -> frozenset[str]:
    return _OTHER_GOODS.get(_root(token), frozenset())


def _is_other_goods(token: str, word: str) -> bool:
    """Er ``word`` (fx "kartofelmel") en anden vare end ``token`` ("kartofler")?"""
    if _root(word) in _other_goods(token):
        return True
    own = collapse(token)
    return any(
        word.endswith(e) and len(word) > len(e) + 2 and not own.endswith(e)
        for e in _PRODUCT_ENDINGS
    )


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
        stem = _root(token)
        hits = [word for word in flat.split() if stem in word]
        if hits:
            return any(not _is_other_goods(token, word) for word in hits)
        return stem in flat.replace(" ", "")
    for word in flat.split():
        if _is_other_goods(token, word):
            continue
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


_MIXED = re.compile(r"\d gron(?:t|tsager)(?!\w)")  # som ``collapse`` skriver det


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

    # "Hk. oksekød, 35% grønt" er en blanding og ikke rent hakket oksekød.
    if _MIXED.search(flat) and not _MIXED.search(ingredient_flat):
        return False

    wanted = _cuts(ingredient)
    return not wanted or bool(wanted & _cuts(candidate))


_ORGANIC = re.compile(r"(?<!\w)(økolog\w*|øko(?!\w)|organic|bio(?!\w)|ø-mærk\w*)", re.IGNORECASE)


def is_organic(offer: Offer) -> bool:
    """Er varen økologisk? Kilden har intet felt for det, så vi læser navn og beskrivelse."""
    return bool(_ORGANIC.search(f"{offer.name} {offer.description or ''}"))


def asks_organic(text: str) -> bool:
    return bool(_ORGANIC.search(text))


# Frugt og grønt sælges ikke i liter: "Appelsin 1,5 l" er juice, medmindre man skrev det.
_LIQUID = re.compile(
    r"juice|saft|nektar|smoothie|drik|sodavand|cider|shot|most|suppe|sauce|sovs|olie|eddike"
    r"|sirup|drink|soup|syrup|\bis\b",
    re.IGNORECASE,
)


def sold_as_drink(ingredient: str, aisle: str, unit: str | None) -> bool:
    """Er varen i liter en drik og ikke den frugt eller grøntsag, der er skrevet?"""
    return unit == "l" and aisle == "produce" and not _LIQUID.search(ingredient)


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
    from .aisles import classify  # undgå ring-import

    found = _department(ingredient)
    if found not in (None, "colonial") and classify(ingredient) == "pantry":
        return None  # "kyllingebouillon" står ikke ved kødet, og "kartoffelmel" ikke ved grønt
    return found


def _department(ingredient: str) -> str | None:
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
