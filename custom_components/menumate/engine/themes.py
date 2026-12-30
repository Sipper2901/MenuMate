"""Faste dage ("fredag = pizza") og det, I gerne vil have hver uge ("fisk 1", "kylling 2").

Teksten er fri. AI'en får den som et krav, og koden kontrollerer det, den kan: fisk,
vegetar, kød, en kendt slags kød og enkelte ord som "pizza" eller "suppe". En længere
tekst kan koden ikke efterprøve, så dér stoler den på AI'en.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import replace

from .ai_output import Dish
from .avoid import avoided_in
from .diet import Diet
from .diet import violation as diet_violation
from .ingredients import normalise_name
from .matcher import _NOT_HEADED
from .similarity import FLAVOURINGS, protein_group, protein_of

MAX_THEME = 60
WEEKDAYS = {
    "da": ("mandag", "tirsdag", "onsdag", "torsdag", "fredag", "lørdag", "søndag"),
    "en": ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"),
}

_FISH_WORDS = frozenset({"fisk", "fish", "fiskeret", "fiskeretter", "skaldyr", "seafood"})
_MEAT_WORDS = frozenset({"kød", "meat", "kødret", "kødretter"})
_FISH_GROUPS = frozenset({"laks", "tun", "rejer", "hvid fisk", "fed fisk"})
_FILLER = frozenset(
    {
        *("noget", "nogle", "med", "uden", "og", "eller", "en", "et", "gerne", "ret", "retter"),
        *("mad", "dag", "i", "på", "til", "af", "something", "some", "with", "a", "an", "the"),
        *("dish", "dishes", "food", "day"),
    }
)
_MEAT_GROUPS = frozenset(
    {"kylling", "kalkun", "and", "svin", "lam", "okse", "hakket kød", "pølser"}
)
_VEGAN = re.compile(r"\b(?:vegansk\w*|vegan|plantebaseret|plant.?based)\b")
# Et køkken eller en stemning kan ikke ses på varerne: "italiensk" står sjældent i opskriften.
_LOOSE = re.compile(
    r"^(?:dansk|nordisk|italiensk|mexi[ck]ansk|asiatisk|indisk|kinesisk|japansk|koreansk|thai|"
    r"thailandsk|vietnamesisk|græsk|tyrkisk|spansk|fransk|amerikansk|marokkansk|libanesisk|"
    r"mellemøstlig|traditionel|klassisk|hverdag|hurtig|nem|let|billig|sund|hygge|luksus|festlig|"
    r"varm|kold|grøn|børnevenlig|danish|nordic|italian|mexican|asian|indian|chinese|japanese|"
    r"korean|greek|turkish|spanish|french|american|traditional|classic|quick|easy|light|cheap|"
    r"healthy|cosy|cozy|warm|cold|green)(?:e|t|s|mad)?$"
)
_VEGETARIAN = re.compile(r"\b(?:vegetar\w*|veggie|kødfri\w*|uden kød|meat.?free)")
MAX_WEEKLY = 8
MAX_TIMES = 7


def clean_themes(raw: object) -> dict[int, str]:
    """{"4": " pizza "} -> {4: "pizza"}. Ugyldige dage og tomme tekster springes over."""
    found: dict[int, str] = {}
    if isinstance(raw, Mapping):
        for key, value in raw.items():
            text = " ".join(str(value or "").split())[:MAX_THEME]
            if str(key).isdigit() and 0 <= int(key) <= 6 and text:
                found[int(key)] = text
    return dict(sorted(found.items()))


def parse_themes(text: object) -> dict[int, str]:
    """ "fredag = pizza, tirsdag: noget med fisk" -> {1: "noget med fisk", 4: "pizza"}."""
    names = {n: i for days in WEEKDAYS.values() for i, n in enumerate(days)}
    pattern = "|".join(names)
    found: dict[str, str] = {}
    hits = list(re.finditer(rf"\b({pattern})\w*\s*[=:]\s*", str(text or ""), re.IGNORECASE))
    for hit, after in zip(hits, [*hits[1:], None], strict=False):
        value = str(text)[hit.end() : after.start() if after else None]
        found[str(names[hit.group(1).casefold()])] = value.strip(" ,;\n\r\t")
    return clean_themes(found)


def format_themes(themes: Mapping[int, str], language: str = "da") -> str:
    names = WEEKDAYS.get(language, WEEKDAYS["da"])
    return "\n".join(f"{names[d]} = {t}" for d, t in sorted(themes.items()))


def is_fish(dish: Dish) -> bool:
    if protein_of(dish) in _FISH_GROUPS:
        return True
    # Fiskesauce i en kyllingeret gør den ikke til en fiskeret.
    real = tuple(
        i for i in dish.ingredients if not normalise_name(i.match_name).endswith(FLAVOURINGS)
    )
    return avoided_in(replace(dish, ingredients=real), ("fisk", "skaldyr")) is not None


def is_vegetarian(dish: Dish, language: str = "da") -> bool:
    return diet_violation(dish, (Diet.VEGETARIAN,), language) is None


def _words(theme: str) -> list[str]:
    return [w for w in re.findall(r"[\wæøå]+", normalise_name(theme)) if w not in _FILLER]


def can_check(theme: str) -> bool:
    """Kan koden selv se, om en ret passer? Det kan den ikke med en længere tekst."""
    text = normalise_name(theme)
    if _VEGETARIAN.search(text) or _VEGAN.search(text):
        return True
    words = _words(theme)
    return len(words) == 1 and not _LOOSE.match(words[0])


def needs_animal(theme: str) -> bool:
    """Kød eller fisk, som ikke giver mening i en vegetarisk husstand."""
    if _VEGETARIAN.search(normalise_name(theme)) or _VEGAN.search(normalise_name(theme)):
        return False
    words = _words(theme)
    return any(
        w in _FISH_WORDS or w in _MEAT_WORDS or protein_group(w) in _MEAT_GROUPS | _FISH_GROUPS
        for w in words
    )


def fits(dish: Dish, theme: str, language: str = "da") -> bool:
    """Passer retten til temaet? Kan det ikke afgøres, er svaret ja."""
    if _VEGAN.search(normalise_name(theme)):
        return diet_violation(dish, (Diet.VEGAN,), language) is None
    if _VEGETARIAN.search(normalise_name(theme)):
        return is_vegetarian(dish, language)
    words = _words(theme)
    if len(words) != 1 or _LOOSE.match(words[0]):
        return True
    word = words[0]
    if word in _FISH_WORDS:
        return is_fish(dish)
    if word in _MEAT_WORDS:
        return protein_of(dish) in _MEAT_GROUPS
    group = protein_group(word)
    if group is not None:
        return any(protein_group(i.match_name) == group for i in dish.ingredients)
    stem = re.sub(r"(?:erne|er|en|e|s)$", "", word) if len(word) > 4 else word
    text = " ".join(
        [dish.name, dish.description, *dish.steps, *(i.name for i in dish.ingredients)]
    ).casefold()
    if len(stem) <= 3:  # "ris" er i "jasminris", men ikke i "friske"
        return any(
            w == stem or (w.endswith(stem) and not w.endswith(_NOT_HEADED))
            for w in re.findall(r"[^\W\d_]+", text)
        )
    return stem in text


def clean_weekly(raw: object) -> dict[str, int]:
    """Det, I gerne vil have hver uge: {"kylling": 2, "suppe": 1}."""
    found: dict[str, int] = {}
    known: set[str] = set()
    for key, value in raw.items() if isinstance(raw, Mapping) else ():
        text = " ".join(str(key).split()).strip(" .")[:MAX_THEME]
        try:
            times = min(int(value), MAX_TIMES)
        except (TypeError, ValueError):
            continue
        if text and times > 0 and text.casefold() not in known:
            known.add(text.casefold())
            found[text] = times
    return dict(list(found.items())[:MAX_WEEKLY])


def parse_weekly(text: object) -> dict[str, int]:
    """ "2 kylling, suppe = 1" eller én pr. linje. Uden et tal er det én gang."""
    found: dict[str, int] = {}
    for part in re.split(r"[,;\n]", str(text or "")):
        first = re.fullmatch(r"\s*(\d+)\s*(?:x|gange|×)?\s+(.+?)\s*", part)
        last = re.fullmatch(r"\s*(.+?)\s*(?:[=:x×]\s*|\s)(\d+)\s*", part)
        if first:
            found[first.group(2)] = int(first.group(1))
        elif last:
            found[last.group(1)] = int(last.group(2))
        elif part.strip():
            found[part.strip()] = 1
    return clean_weekly(found)


def format_weekly(weekly: Mapping[str, int]) -> str:
    return "\n".join(f"{text} = {times}" for text, times in weekly.items())
