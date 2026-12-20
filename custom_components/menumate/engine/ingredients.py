"""Ingredienser: enheder, mængder og hvad man regner med at have hjemme."""

from __future__ import annotations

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
    "fed": ("stk", 1.0),
    "dåse": ("stk", 1.0),
    "dåser": ("stk", 1.0),
    "bundt": ("stk", 1.0),
    "pose": ("stk", 1.0),
    "pakke": ("stk", 1.0),
    "pk": ("stk", 1.0),
    "glas": ("stk", 1.0),
    "tsk": ("l", 0.005),
    "spsk": ("l", 0.015),
}

# Ting, der købes i små mængder og ikke giver mening at beregne pris for.
SMALL_UNITS = frozenset({"tsk", "spsk", "knsp", "knivspids"})


@dataclass(frozen=True, slots=True)
class Amount:
    """En mængde i grundenhed."""

    value: float
    unit: str  # "kg" | "l" | "stk"


def normalise_name(name: str) -> str:
    text = name.casefold().strip()
    text = re.sub(r"\([^)]*\)", " ", text)
    text = re.sub(r"[^\w\sæøå-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def to_base(amount: float, unit: str) -> Amount | None:
    """Gør en mængde om til kg, l eller stk. None hvis enheden er ukendt."""
    key = unit.casefold().strip().rstrip(".")
    entry = UNIT_TABLE.get(key) or UNIT_TABLE.get(unit.casefold().strip())
    if entry is None:
        return None
    family, factor = entry
    return Amount(amount * factor, family)


def is_staple(name: str, staples: tuple[str, ...] | list[str] = DEFAULT_STAPLES) -> bool:
    key = normalise_name(name)
    return any(key == normalise_name(s) for s in staples)


def _half_up(value: float) -> int:
    return int(value + 0.5)


def _decimal(value: float) -> str:
    return f"{round(value, 2):g}".replace(".", ",")


def format_amount(value: float, unit: str) -> str:
    """Pæn visning af en mængde, fx 0,4 kg -> "400 g" og 0,25 l -> "3 dl"."""
    if unit == "kg":
        if value >= 1:
            return f"{_decimal(value)} kg"
        grams = value * 1000
        return f"{_half_up(grams / 10) * 10 if grams >= 100 else _half_up(grams)} g"
    if unit == "l":
        if value >= 1:
            return f"{_decimal(value)} l"
        if value < 0.1:
            return f"{_half_up(value * 1000)} ml"
        return f"{_half_up(value * 10)} dl"
    return f"{_half_up(value)} stk"
