"""Mængderne i fremgangsmåden, så de passer til det antal, der laves mad til.

Opskrifterne er skrevet til 4 portioner, og ingredienslisten regnes om til husstanden. Trinene skal
følge med: ellers står der "2 stk æg" i listen og "Pisk 4 æg" i trinene.
"""

from __future__ import annotations

import re
from collections.abc import Callable

from .ai_output import Dish
from .ingredients import (
    PIECE_UNITS,
    format_amount,
    normalise_name,
    piece_text,
    plain_fractions,
    to_base,
)
from .pantry import without_thousands

_PIECES = "|".join(
    # "i 2 cm stykker" er en størrelse, ikke en mængde
    sorted(
        (u for u, s in PIECE_UNITS.items() if s[0] == "stk" and u != "cm"), key=len, reverse=True
    )
)
_UNITS = f"kg|gram|g|dl|cl|ml|liter|l|spsk|tsk|stk|fed|tbsp|tsp|pcs|cloves|clove|{_PIECES}"
_NUMBER = re.compile(
    rf"(?<![\d.,/–-])(?P<n>\d+(?:[.,]\d+)?)\s*(?:(?P<u>{_UNITS})\b\.?)?\s+"
    r"(?P<after>(?:[^\W\d]+\s+){0,2}[^\W\d]+)",
    re.IGNORECASE,
)
# "2-3 æg": begge tal følger med
_RANGE = re.compile(
    rf"(?<![\d.,/–-])(?P<a>\d+(?:[.,]\d+)?)\s*[-–]\s*(?P<b>\d+(?:[.,]\d+)?)"
    rf"(?P<rest>\s*(?:(?P<u>{_UNITS})\b\.?)?\s+(?:[^\W\d]+\s+){{0,2}}[^\W\d]+)",
    re.IGNORECASE,
)
_AMOUNT = re.compile(r"([\d.,]*[¼½¾]?)\s*([^\W\d]+)")  # tallet og enheden i en færdig mængde
_MEASURES = frozenset({"kg", "g", "l", "dl", "ml"})
_SPOONS = frozenset({"spsk", "tsk", "tbsp", "tsp"})
_QUARTERS = {0: "", 1: "¼", 2: "½", 3: "¾"}
_LIQUID = ("vand", "water")
# "en 3 l gryde med kartofler" er grydens størrelse, og "3 min" er en tid
_NOT_FOOD = (
    "gryde",
    "pande",
    "skål",
    "fad",
    "bradepande",
    "min",
    "minut",
    "minutter",
    "pot",
    "pan",
)


def _spoons(value: float) -> str:
    whole, part = divmod(max(1, round(value * 4)), 4)
    return f"{whole or ''}{_QUARTERS[part]}"


def _same(word: str, name: str) -> bool:
    """Er ordet i trinet varen? "tomat" er "tomater", og "laksefilet" er "laks"."""
    return any(
        w == word or (min(len(w), len(word)) >= 3 and (w.startswith(word) or word.startswith(w)))
        for w in normalise_name(name).split()
    )


def _scaled(amount: float, unit: str, lang: str) -> str:
    key = unit.casefold()
    if key in _SPOONS:
        return f"{_spoons(amount)} {unit}"
    if key in ("fed", "clove", "cloves"):
        return f"{max(1, int(amount + 0.5))} {unit}"
    if key in PIECE_UNITS:
        return piece_text(amount, key)
    base = to_base(amount, unit)
    return format_amount(base.value, base.unit, lang) if base else f"{amount:g} {unit}"


def scaled_steps(
    dish: Dish,
    factor: float,
    lang: str = "da",
    exact: Callable[[float, str, str], str] | None = None,
) -> list[str]:
    """Trinene med mængder ganget med ``factor``.

    Kun tal lige foran en af rettens varer (eller vand) ændres, så tid, temperatur, blus,
    grydens størrelse og "form 12 boller" bliver stående.

    ``exact`` viser mængden, når den ikke må rundes, fx til kager."""
    if abs(factor - 1) < 1e-9 or factor <= 0:
        return list(dish.steps)

    def fix(match: re.Match[str]) -> str:
        unit = match["u"]
        words = normalise_name(match["after"]).split()
        # Uden enhed skal varen stå lige efter tallet: "4 æg", men ikke "3 min på panden".
        near = words if unit else words[:1]
        if not words or words[0] in _NOT_FOOD:
            return match[0]
        hit = [i for i in dish.ingredients if any(_same(w, i.name) for w in near)]
        if unit:
            if not hit and not any(w in _LIQUID for w in near[:2]):
                return match[0]
        elif not any(i.unit in ("stk", "pcs") for i in hit):
            return match[0]
        amount = float(match["n"].replace(",", ".")) * factor
        if exact:
            text = exact(amount, unit or "stk", lang)
        elif unit:
            text = _scaled(amount, unit, lang)
        else:
            text = format_amount(amount, "stk", lang).rsplit(" ", 1)[0]
        return f"{text} {match['after']}"

    def fix_text(text: str) -> str:
        return _NUMBER.sub(fix, text)

    def both(match: re.Match[str]) -> str:
        low = fix_text(f"{match['a']}{match['rest']}")
        high = fix_text(f"{match['b']}{match['rest']}")
        if low == f"{match['a']}{match['rest']}":
            return match[0]
        if low == high:
            return high
        first, last = _AMOUNT.match(low), _AMOUNT.match(high)
        if first is None:
            return high
        # "50 ml–1 dl": skifter enheden undervejs, skal den stå ved begge tal
        both_units = match["u"] and first[2] in _MEASURES and last and first[2] != last[2]
        return f"{first[0] if both_units else first[1]}–{high}"

    def scale(step: str) -> str:
        # Læs også "½ dl" og "1 1/2 dl". Ændres der intet i trinet, bliver det stående, som det er.
        plain = plain_fractions(without_thousands(step))
        done = fix_text(_RANGE.sub(both, plain))
        return step if done == plain else done

    return [scale(step) for step in dish.steps]
