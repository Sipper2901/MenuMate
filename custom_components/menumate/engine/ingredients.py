"""Ingredienser: enheder, mængder og hvad man regner med at have hjemme."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

# Ting, man som standard regner med at have i skabet. Kan ændres i indstillingerne.
DEFAULT_STAPLES: tuple[str, ...] = (
    "salt",
    "peber",
    "sort peber",
    "vand",
    "olie",
    "rapsolie",
    "olivenolie",
    "eddike",
    "sukker",
    "mel",
    "hvedemel",
    "paprika krydderi",
    "karry",
    "oregano",
    "timian",
    "basilikum tørret",
    "kanel",
    "chiliflager",
    "spidskommen",
    "bouillon",
    "bouillonterning",
)

# enhed -> (grundenhed, faktor). Grundenheder er kg, l og stk.
UNIT_TABLE: dict[str, tuple[str, float]] = {
    "kg": ("kg", 1.0),
    "g": ("kg", 0.001),
    "gram": ("kg", 0.001),
    "l": ("l", 1.0),
    "liter": ("l", 1.0),
    "dl": ("l", 0.1),
    "cl": ("l", 0.01),
    "ml": ("l", 0.001),
    "stk": ("stk", 1.0),
    "stk.": ("stk", 1.0),
    "stykke": ("stk", 1.0),
    "stykker": ("stk", 1.0),
    "fed": ("stk", 0.1),  # et helt hvidløg har ca. 10 fed
    "dåse": ("stk", 1.0),
    "dåser": ("stk", 1.0),
    "bundt": ("stk", 1.0),
    "bundter": ("stk", 1.0),
    "pose": ("stk", 1.0),
    "poser": ("stk", 1.0),
    "pakke": ("stk", 1.0),
    "pakker": ("stk", 1.0),
    "bakke": ("stk", 1.0),
    "bakker": ("stk", 1.0),
    "flaske": ("stk", 1.0),
    "flasker": ("stk", 1.0),
    "pk": ("stk", 1.0),
    "glas": ("stk", 1.0),
    "tsk": ("l", 0.005),
    "spsk": ("l", 0.015),
    # Engelske enheder, når menuen laves på engelsk.
    "pcs": ("stk", 1.0),
    "pc": ("stk", 1.0),
    "piece": ("stk", 1.0),
    "pieces": ("stk", 1.0),
    "clove": ("stk", 0.1),
    "cloves": ("stk", 0.1),
    "can": ("stk", 1.0),
    "cans": ("stk", 1.0),
    "tin": ("stk", 1.0),
    "tins": ("stk", 1.0),
    "bunch": ("stk", 1.0),
    "bunches": ("stk", 1.0),
    "pack": ("stk", 1.0),
    "packet": ("stk", 1.0),
    "package": ("stk", 1.0),
    "packs": ("stk", 1.0),
    "packets": ("stk", 1.0),
    "packages": ("stk", 1.0),
    "bag": ("stk", 1.0),
    "bags": ("stk", 1.0),
    "jar": ("stk", 1.0),
    "jars": ("stk", 1.0),
    "tsp": ("l", 0.005),
    "tbsp": ("l", 0.015),
    "teaspoon": ("l", 0.005),
    "teaspoons": ("l", 0.005),
    "tablespoon": ("l", 0.015),
    "tablespoons": ("l", 0.015),
}

# Dele af en vare i en opskrift: "2 skiver bacon" er en del af en pakke. Kun til opskrifter; på
# lageret skriver man selv, hvad man har.
_PIECES: tuple[tuple[tuple[str, ...], tuple[str, float]], ...] = (
    (("skive", "skiver", "slice", "slices"), ("stk", 0.05)),
    (("plade", "plader", "sheet", "sheets"), ("stk", 0.05)),
    (("blad", "blade", "leaf", "leaves"), ("stk", 0.05)),
    (("kvist", "kviste", "sprig", "sprigs"), ("stk", 0.1)),
    (("stilk", "stilke", "stængel", "stængler", "stalk", "stalks"), ("stk", 0.1)),
    (("terning", "terninger", "cube", "cubes"), ("stk", 0.1)),
    (("cm",), ("stk", 0.1)),  # 2 cm ingefær
    (("håndfuld", "håndfulde", "handful", "handfuls"), ("stk", 0.5)),
    (("hoved", "hoveder", "head", "heads"), ("stk", 1.0)),
    (("kop", "kopper", "cup", "cups"), ("l", 0.24)),
)
PIECE_UNITS: dict[str, tuple[str, float]] = {u: size for units, size in _PIECES for u in units}
# "1 skive", men "2 skiver": (ental, flertal) står parvis
_PIECE_FORMS = {
    u: units[i - i % 2 : i - i % 2 + 2]
    for units, _ in _PIECES
    if len(units) > 1
    for i, u in enumerate(units)
}

# Ting, der købes i små mængder og ikke giver mening at beregne pris for.
SMALL_UNITS = frozenset(
    {"tsk", "spsk", "knsp", "knivspids", "tsp", "tbsp", "teaspoon", "tablespoon", "pinch"}
)
# Enheder, der er små mængder, men ikke står i ``UNIT_TABLE``.
EXTRA_SMALL_UNITS = frozenset({"knsp", "knivspids", "pinch"})


# Små modeller staver tit enheden forkert. Uden det her forsvandt varen helt fra opskriften.
_UNIT_SLIPS = {
    **dict.fromkeys(("spbs", "spks", "spk", "sbsk", "spsp", "spiseske", "spiseskeer"), "spsk"),
    **dict.fromkeys(("spiseskefuld", "spiseskefulde"), "spsk"),
    **dict.fromkeys(("tsks", "teske", "teskeer", "teskefuld", "teskefulde"), "tsk"),
}
_SLIP = re.compile(rf"(?<=\d)(\s*)({'|'.join(sorted(_UNIT_SLIPS, key=len, reverse=True))})\b", re.I)


def fix_unit(unit: str) -> str:
    """ "spbs" og "spiseske" er "spsk". Andre enheder er uændrede."""
    return _UNIT_SLIPS.get(unit, unit)


def fix_units_in(text: str) -> str:
    """Det samme i et trin: "1 spbs olie" bliver "1 spsk olie"."""
    return _SLIP.sub(lambda m: f"{m[1] or ' '}{_UNIT_SLIPS[m[2].lower()]}", text)


@dataclass(frozen=True, slots=True)
class Amount:
    """En mængde i grundenhed."""

    value: float
    unit: str  # "kg" | "l" | "stk"


_FRACTIONS = {"½": 1 / 2, "¼": 1 / 4, "¾": 3 / 4}
_FRACTION = re.compile(
    r"(?<![\d.,/])(?:(?P<w>\d{1,2})\s*(?P<s>[½¼¾])|(?:(?P<n>\d{1,2})\s+)?(?P<a>[123])/(?P<b>[234])"
    r"(?![\d/])|(?P<o>[½¼¾]))"
)


def plain_fractions(text: str) -> str:
    """Brøker som almindelige tal: "½ kg" -> "0.5 kg", "1½ dl" og "1 1/2 dl" -> "1.5 dl"."""

    def number(match: re.Match[str]) -> str:
        whole = int(match["w"] or match["n"] or 0)
        sign = match["s"] or match["o"]
        part = _FRACTIONS[sign] if sign else int(match["a"]) / int(match["b"])
        return f"{whole + part:.4g}"

    return _FRACTION.sub(number, text)


def normalise_name(name: str) -> str:
    text = name.casefold().strip()
    text = re.sub(r"\([^)]*\)", " ", text)
    text = re.sub(r"[^\w\sæøå-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def to_base(amount: float, unit: str) -> Amount | None:
    """Gør en mængde om til kg, l eller stk. None hvis enheden er ukendt."""
    key = unit.casefold().strip().rstrip(".")
    entry = UNIT_TABLE.get(key) or UNIT_TABLE.get(unit.casefold().strip()) or PIECE_UNITS.get(key)
    if entry is None:
        return None
    family, factor = entry
    return Amount(amount * factor, family)


def clean_name(name: str) -> str:
    """Varenavnet uden bemærkninger i parentes.

    AI'en skriver tit butik eller en note i navnet, fx "rugbrød (brug allerede hjemme)" eller
    "kartofler (REMA 1000)". Så passer navnet ikke til lageret, og butikken står to gange på
    listen. Er der kun parentes, beholdes navnet, som det er."""
    text, before = str(name), ""
    while text != before:  # indefra og ud: nogle sider skriver "((2 pakker))"
        before, text = text, re.sub(r"\s*\([^()]*\)", " ", text)
    text = re.sub(r"\s*\([^)]*$", " ", text)  # en parentes, der aldrig blev lukket
    if "(" not in text:
        text = text.replace(")", " ")
    text = " ".join(text.split()).strip(" ,.-")
    return text or " ".join(str(name).split())


# Ord, der ikke ændrer, hvilken basisvare det er: "karrypulver" er "karry", "stødt kanel" er kanel.
_STAPLE_WORDS = frozenset({"tørret", "stødt", "malet", "friskkværnet", "krydderi", "groft", "fint"})
_STAPLE_SUFFIXES = ("pulver", "krydderi")


def _staple_key(name: str) -> str:
    words = [w for w in normalise_name(name).split() if w not in _STAPLE_WORDS]
    if len(words) == 1:
        for suffix in _STAPLE_SUFFIXES:
            if words[0].endswith(suffix) and len(words[0]) > len(suffix) + 2:
                words[0] = words[0][: -len(suffix)]
                break
    return " ".join(words)


# Basisvarer, der også gælder som sidste del af et ord: "oksebouillon", "hønsebouillon".
_COMPOUND_STAPLES = ("bouillon", "bouillonterning", "fond")


def is_staple(name: str, staples: tuple[str, ...] | list[str] = DEFAULT_STAPLES) -> bool:
    key = normalise_name(name)
    words = key.split()
    if len(words) == 1:
        known = {normalise_name(s) for s in staples}
        for end in _COMPOUND_STAPLES:
            if end in known and words[0].endswith(end) and len(words[0]) > len(end) + 2:
                return True
    if any(key == normalise_name(s) for s in staples):
        return True
    loose = _staple_key(name)
    return bool(loose) and any(loose == _staple_key(s) for s in staples)


# Ting, man normalt måler i liter eller kilo. "2 mælk" betyder 2 l, og "2 mel" 2 kg.
# Værdien er en almindelig pakke i grundenhed, så "+" på "mælk" uden mængde giver 1 l.
PACKAGE_SIZE: dict[str, tuple[float, str]] = {
    "mælk": (1.0, "l"),
    "sødmælk": (1.0, "l"),
    "letmælk": (1.0, "l"),
    "minimælk": (1.0, "l"),
    "skummetmælk": (1.0, "l"),
    "kærnemælk": (1.0, "l"),
    "havremælk": (1.0, "l"),
    "sojamælk": (1.0, "l"),
    "mandelmælk": (1.0, "l"),
    "fløde": (0.25, "l"),
    "piskefløde": (0.25, "l"),
    "madlavningsfløde": (0.25, "l"),
    "kaffefløde": (0.25, "l"),
    "creme fraiche": (0.2, "l"),
    "yoghurt": (1.0, "l"),
    "a38": (1.0, "l"),
    "skyr": (1.0, "l"),
    "juice": (1.0, "l"),
    "appelsinjuice": (1.0, "l"),
    "saft": (1.0, "l"),
    "olie": (1.0, "l"),
    "olivenolie": (0.5, "l"),
    "rapsolie": (1.0, "l"),
    "solsikkeolie": (1.0, "l"),
    "eddike": (0.5, "l"),
    "bouillon": (1.0, "l"),
    "kokosmælk": (0.4, "l"),
    "sojasauce": (0.15, "l"),
    "mel": (1.0, "kg"),
    "hvedemel": (1.0, "kg"),
    "rugmel": (1.0, "kg"),
    "sukker": (1.0, "kg"),
    "flormelis": (0.5, "kg"),
    "ris": (1.0, "kg"),
    "pasta": (0.5, "kg"),
    "spaghetti": (0.5, "kg"),
    "havregryn": (1.0, "kg"),
    "smør": (0.25, "kg"),
}


_NOT_A_PACKAGE = frozenset({"karamel", "kamel"})  # ender på "mel", men er ikke mel


def package_size(name: str) -> tuple[float, str] | None:
    """En almindelig pakke af varen i kg eller l, fx (1.0, "l") for mælk. Også "øko-letmælk"."""
    key = normalise_name(clean_name(name))
    if key in PACKAGE_SIZE:
        return PACKAGE_SIZE[key]
    words = key.split()
    if words and words[-1] in PACKAGE_SIZE:
        return PACKAGE_SIZE[words[-1]]
    # Sammensatte ord: "økomælk", "valnøddeolie": se på slutningen af ordet.
    last = words[-1] if words else ""
    for ending in ("mælk", "olie", "fløde", "juice", "mel"):
        if last.endswith(ending) and len(last) > len(ending) + 1 and last not in _NOT_A_PACKAGE:
            return PACKAGE_SIZE[ending]
    return None


def _half_up(value: float) -> int:
    return int(value + 0.5)


def _decimal(value: float, lang: str = "da") -> str:
    text = f"{round(value, 2):g}"
    return text.replace(".", ",") if lang == "da" else text


def format_amount(value: float, unit: str, lang: str = "da") -> str:
    """Pæn visning af en mængde, fx 0,4 kg -> "400 g" og 0,25 l -> "2,5 dl"."""
    if unit == "kg":
        if value >= 1:
            return f"{_decimal(value, lang)} kg"
        grams = value * 1000
        return f"{_half_up(grams / 10) * 10 if grams >= 100 else _half_up(grams)} g"
    if unit == "l":
        if value >= 1:
            return f"{_decimal(value, lang)} l"
        if value < 0.1:
            return f"{_half_up(value * 1000)} ml"
        half = _half_up(value * 20) / 2
        if half % 1 and abs(value * 10 - half) < 0.03:  # en kvart liter er 2,5 dl, ikke 3
            return f"{_decimal(half, lang)} dl"
        return f"{_half_up(value * 10)} dl"
    word = "pcs" if lang == "en" else "stk"
    if 0 < value < 0.875:
        # En halv citron er en halv citron, ikke "0 stk".
        frac = "¼" if value < 0.375 else "½" if value < 0.625 else "¾"
        return f"{frac} {word}"
    return f"{_half_up(value)} {word}"


CLOVES = frozenset({"fed", "clove", "cloves"})


_SPOONS = {
    **dict.fromkeys(("tsk", "tsp", "teaspoon"), ("tsk", "tsp")),
    **dict.fromkeys(("spsk", "tbsp", "tablespoon"), ("spsk", "tbsp")),
}


def piece_text(amount: float, unit: str) -> str:
    """ "1 skive" eller "4 skiver": hele stykker, i ental og flertal."""
    count = max(1, _half_up(amount))
    return f"{count} {_PIECE_FORMS.get(unit, (unit, unit))[0 if count == 1 else 1]}"


def ingredient_text(name: str, amount: float, unit: str, lang: str = "da") -> str | None:
    """En linje i en opskrift: "400 g pasta" eller "6 fed hvidløg". None ved ukendt enhed."""
    base = to_base(amount, unit)
    if base is None:
        return None
    if (spoon := _SPOONS.get(unit.casefold().rstrip("."))) and amount > 0:
        # Man måler med skeen: "2 tsk karry", ikke "10 ml karry" eller bare "karry".
        halves = max(1, _half_up(amount * 2))
        number = f"{halves // 2 or ''}{'½' if halves % 2 else ''}"
        return f"{number} {spoon[0 if lang == 'da' else 1]} {name}"
    piece = unit.casefold().rstrip(".")
    if piece in PIECE_UNITS and base.unit == "stk":
        return f"{piece_text(amount, piece)} {name}"
    if base.value <= 0.0004 or (base.unit == "stk" and base.value <= 0.01):
        return name  # fx citron til lidt citronsaft: ingen "0 stk"
    if unit.casefold() in CLOVES:
        count = max(1, _half_up(amount))
        word = "fed" if lang == "da" else "clove" if count == 1 else "cloves"
        return f"{count} {word} {name}"
    return f"{format_amount(base.value, base.unit, lang)} {name}"


def shopping_amount(value: float, unit: str) -> float:
    """Mængden, der skal købes: stykvarer købes hele, så 0,3 citron bliver til 1 citron."""
    if unit == "stk" and value > 0:
        return float(max(1, math.ceil(value - 0.15)))
    return value
