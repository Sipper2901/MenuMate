"""Husstandens køkkenmaskiner: hvad retterne må laves med.

Man skriver enten bare typen ("pizzaovn") eller modellen ("Ooni Koda 16"). AI'en får teksten,
som den står, og selve typen, når den kan kendes. Koden afviser bagefter retter, hvis
fremgangsmåden bruger en maskine, der ikke er i køkkenet.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

from .ai_output import Dish
from .i18n import msg

MAX_MACHINES = 20
MAX_LENGTH = 60
DEFAULT_KITCHEN = {"da": ("ovn", "komfur"), "en": ("oven", "hob")}


@dataclass(frozen=True, slots=True)
class Kind:
    key: str
    da: str
    en: str
    owned: str  # sådan kendes typen i det, man skriver
    used: str  # sådan ser det ud i en fremgangsmåde
    strict: bool = True  # skal retten afvises, når maskinen mangler?
    special: bool = True  # er det værd at bygge en ret op om?


# Rækkefølgen betyder noget: "pizzaovn" og "mikroovn" er ikke en almindelig ovn.
KINDS: tuple[Kind, ...] = (
    Kind(
        "pizza", "pizzaovn", "pizza oven",
        r"pizza ?ovn|pizza oven|\booni\b|\bgozney\b|\broccbox\b|\beffeuno\b",
        r"pizza ?ovn|pizza oven",
    ),
    Kind(
        "airfryer", "airfryer", "air fryer",
        r"air ?fryer|airfry|\bcosori\b|varmluftsfrituregryde",
        r"air ?fryer",
    ),
    Kind(
        "slow", "slowcooker", "slow cooker",
        r"slow ?cooker|crock.?pot|langtidskoger",
        r"slow ?cooker|crock.?pot",
    ),
    Kind(
        "pressure", "trykkoger", "pressure cooker",
        r"trykkoger|pressure cooker|instant pot",
        r"trykkoger|pressure cooker|instant pot",
    ),
    Kind(
        "sousvide", "sous vide", "sous vide",
        r"sous.?vide|\banova\b",
        r"sous.?vide",
    ),
    Kind(
        "rice", "riskoger", "rice cooker", r"riskoger|rice cooker", r"riskoger|rice cooker"
    ),
    Kind(
        "micro", "mikroovn", "microwave",
        r"mi[ck]ro(?:bølge)?[ -]?ovn|microwave",
        r"mi[ck]ro(?:bølge)?[ -]?ovn|microwave",
        special=False,
    ),
    Kind(
        "grill", "grill", "grill",
        r"\b(?:gas|kul|kugle|el|bord)?grill\b|\bweber\b|barbecue|\bbbq\b",
        r"\b(?:gas|kul|kugle)grill(?:en)?\b|\bpå (?:en varm )?grill(?:en)?\b|\btænd grillen\b"
        r"|\bbarbecue\b|\bon the grill\b",
    ),
    Kind(
        "smoker", "rygeovn", "smoker", r"r[yø]geovn|\bsmoker\b", r"r[yø]geovn|\bsmoker\b"
    ),
    Kind(
        "mixer", "røremaskine", "stand mixer",
        r"røremaskine|stand mixer|\bkitchenaid\b|\bankarsrum\b",
        r"røremaskine|stand mixer",
        strict=False, special=False,
    ),
    Kind(
        "blender", "blender", "blender", r"blender", r"blender", strict=False, special=False
    ),
    Kind(
        "oven", "ovn", "oven",
        r"(?<!brænde)(?<!pille)(?<!masse)ovn(?:en)?\b|\boven\b",
        r"\b(?:varmluft\w*|damp|bage|kombi)?ovne?n?\b|\bovens?\b",
        special=False,
    ),
    Kind(
        "hob", "komfur", "hob",
        r"komfur|kogeplade|induktion|\bhob\b|\bstove\b|cooktop|induction",
        r"komfur|kogeplade|\bhob\b|\bstove\b",
        strict=False, special=False,
    ),
)  # fmt: skip


def parse_kitchen(value: object, language: str = "da") -> tuple[str, ...]:
    """Listen over maskiner. Er der aldrig valgt noget, er det ovn og komfur."""
    if value is None:
        return DEFAULT_KITCHEN.get(language, DEFAULT_KITCHEN["da"])
    parts = re.split(r"[,;\n]", value) if isinstance(value, str) else list(value)  # type: ignore[call-overload]
    found: list[str] = []
    for part in parts:
        clean = " ".join(str(part).split()).strip(" .")[:MAX_LENGTH]
        if clean and clean.casefold() not in {f.casefold() for f in found}:
            found.append(clean)
    return tuple(found[:MAX_MACHINES])


def kind_of(text: str) -> Kind | None:
    """Hvilken slags maskine er det? None, når teksten ikke kan kendes."""
    low = text.casefold()
    return next((k for k in KINDS if re.search(k.owned, low)), None)


def kinds_in(text: str) -> list[Kind]:
    """Alle maskiner i teksten: "ovn med airfryer" er begge dele, men "pizzaovn" er kun én."""
    low, found = text.casefold(), []
    for kind in KINDS:
        if re.search(kind.owned, low):
            found.append(kind)
            low = re.sub(kind.owned, " ", low)
    return found


def label(text: str, language: str = "da") -> str:
    """ "Ooni Koda 16" -> "Ooni Koda 16 (pizzaovn)"."""
    kind = kind_of(text)
    if kind is None:
        return text
    name = kind.en if language == "en" else kind.da
    low = text.casefold()
    return text if name in low or kind.da in low or kind.en in low else f"{text} ({name})"


def _mentioned(step: str) -> list[Kind]:
    text = step.casefold()
    found = []
    for kind in KINDS:
        if re.search(kind.used, text):
            found.append(kind)
            text = re.sub(kind.used, " ", text)  # "pizzaovn" skal ikke også være en ovn
    return found


def missing_machine(dish: Dish, kitchen: Iterable[str], language: str = "da") -> str | None:
    """Den første maskine, retten kræver, og som ikke er i køkkenet.

    Nævner trinet også en, man har ("i ovnen eller airfryeren"), er det i orden. En maskine, der
    ikke kan kendes på teksten, siger intet om de andre, så så er vi forsigtige med ovnen."""
    machines = list(kitchen)
    if not machines:
        return None
    owned = {k.key for m in machines for k in kinds_in(m)}
    for step in dish.steps:
        used = _mentioned(step)
        if any(k.key in owned for k in used if k.strict):
            continue
        for kind in used:
            if kind.strict and kind.key not in owned:
                return kind.en if language == "en" else kind.da
    return None


def machines_for(dish: Dish, kitchen: Iterable[str]) -> list[str]:
    """De særlige maskiner i køkkenet, retten bruger (ikke ovn og komfur). Til kortet."""
    used = {k.key for step in dish.steps for k in _mentioned(step)}
    text = " ".join(dish.steps).casefold()
    found = []
    for machine in kitchen:
        kind = kind_of(machine)
        if kind is None:
            if len(machine) >= 4 and machine.casefold() in text:
                found.append(machine)
        elif kind.special and kind.key in used:
            found.append(machine)
    return found


def prompt_lines(kitchen: Iterable[str], language: str = "da") -> list[str]:
    machines = list(kitchen)
    if not machines:
        return []
    joined = ", ".join(label(m, language) for m in machines)
    lines = [msg(language, "prompt_kitchen", items=joined)]
    special = [m for m in machines if (k := kind_of(m)) is None or k.special]
    if special:
        names = ", ".join(label(m, language) for m in special)
        lines.append(msg(language, "prompt_kitchen_special", items=names))
    return lines
