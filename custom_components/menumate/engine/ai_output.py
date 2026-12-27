"""Læs og kontrollér svar fra AI'en.

Små lokale modeller svarer ikke altid præcist. Derfor accepterer vi løse
formater, men kontrollerer alt i kode, før noget kommer på menuen.
"""

from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

from .i18n import msg
from .ingredients import (
    EXTRA_SMALL_UNITS,
    PACKAGE_SIZE,
    PIECE_UNITS,
    UNIT_TABLE,
    clean_name,
    fix_unit,
    fix_units_in,
    plain_fractions,
    to_base,
)
from .title_check import missing_from_title

MAX_STEPS = 20  # flere trin end før, så detaljerede opskrifter kan være med
BASE_SERVINGS = 4.0  # opskrifter bedes om at gælde 4 voksenportioner; koden skalerer selv

_DISH_KEYS = ("dishes", "retter", "recipes", "opskrifter", "menu", "meals")
_NAME_KEYS = ("name", "navn", "title", "titel", "ret")
_MIN_KEYS = (
    "minutes",
    "minutter",
    "tid",
    "time",
    "total_minutes",
    "cooking_time",
    "tilberedningstid",
)
_DESC_KEYS = ("description", "beskrivelse", "summary")
_ING_KEYS = ("ingredients", "ingredienser", "ingredienser_liste")
_STEP_KEYS = ("steps", "trin", "instructions", "fremgangsmåde", "fremgangsmaade", "method")
_AMOUNT_KEYS = ("amount", "mængde", "maengde", "antal", "quantity", "qty")
_UNIT_KEYS = ("unit", "enhed")
_DANISH_KEYS = ("name_da", "danish_name", "dansk", "dansk_navn", "name_dk", "da")


@dataclass(frozen=True, slots=True)
class Ingredient:
    name: str  # som vist til brugeren, på menuens sprog
    amount: float
    unit: str  # som skrevet, fx "g", "dl", "stk"
    name_da: str = ""  # det danske varenavn, når menuen er på engelsk
    was: str = ""  # det, kokken først tænkte på, når varen er byttet til en anden

    @property
    def match_name(self) -> str:
        """Navnet, der bruges til tilbud, lager, basisvarer og kostkontrol: altid dansk."""
        return self.name_da or self.name

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"name": self.name, "amount": self.amount, "unit": self.unit}
        if self.name_da:
            data["name_da"] = self.name_da
        if self.was:
            data["was"] = self.was
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Ingredient:
        # Ældre menuer kan have "rugbrød (brug allerede hjemme)": ryd op, når de læses.
        danish = str(data.get("name_da") or "")
        return cls(
            clean_name(str(data["name"])),
            float(data["amount"]),
            str(data["unit"]),
            clean_name(danish) if danish else "",
            str(data.get("was") or ""),
        )


@dataclass(frozen=True, slots=True)
class Dish:
    name: str
    minutes: int
    description: str
    ingredients: tuple[Ingredient, ...]
    steps: tuple[str, ...]
    base_servings: float = BASE_SERVINGS
    own: bool = False  # en af jeres egne opskrifter, ikke lavet af AI'en

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "name": self.name,
            "minutes": self.minutes,
            "description": self.description,
            "ingredients": [i.to_dict() for i in self.ingredients],
            "steps": list(self.steps),
            "base_servings": self.base_servings,
        }
        if self.own:
            data["own"] = True
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Dish:
        return cls(
            name=str(data["name"]),
            minutes=int(data["minutes"]),
            description=str(data.get("description", "")),
            ingredients=tuple(Ingredient.from_dict(i) for i in data["ingredients"]),
            steps=tuple(fix_units_in(step_text(s)) for s in data.get("steps", [])),
            base_servings=float(data.get("base_servings", BASE_SERVINGS)),
            own=bool(data.get("own", False)),
        )


@dataclass(slots=True)
class ParseResult:
    dishes: list[Dish] = field(default_factory=list)
    rejected: list[tuple[str, str]] = field(default_factory=list)  # (navn, årsag)
    error: str | None = None  # hele svaret kunne ikke læses


def _answer_only(text: str) -> str:
    """Svaret uden modellens tanker. Nogle modeller sender kun slutmærket, ``</think>``."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    return re.split(r"</think>", text, flags=re.IGNORECASE)[-1]


def extract_json(text: str) -> Any:
    """Find JSON i et svar, også når modellen har pakket det ind i tekst eller kodeblokke."""
    cleaned = _answer_only(text)
    cleaned = re.sub(r"```(?:json)?", "", cleaned, flags=re.IGNORECASE).strip()
    decoder = json.JSONDecoder()
    for start in (m.start() for m in re.finditer(r"[\[{]", cleaned)):
        candidate = cleaned[start:]
        for attempt in (candidate, re.sub(r",\s*([}\]])", r"\1", candidate)):
            try:
                value, _ = decoder.raw_decode(attempt)
            except json.JSONDecodeError:
                continue
            if isinstance(value, (dict, list)):
                return value
    raise ValueError("no readable JSON")


def whole_dishes(text: str) -> list[Any]:
    """De hele retter i et svar, der blev klippet over, fordi modellen nåede sin grænse.

    Den sidste, halve ret kommer ikke med: den kunne mangle ingredienser."""
    cleaned = _answer_only(text)
    found: list[Any] = []
    decoder = json.JSONDecoder()
    start = re.search(r"\[\s*(?=\{)", cleaned)
    at = start.end() if start else len(cleaned)
    while at < len(cleaned) and cleaned[at] == "{":
        try:
            value, at = decoder.raw_decode(cleaned, at)
        except json.JSONDecodeError:
            break
        if not _first(value, _ING_KEYS):
            break  # det er ingredienserne i én ret, ikke en liste med retter
        found.append(value)
        at += len(cleaned[at:]) - len(cleaned[at:].lstrip(" \t\r\n,"))
    return found


def _first(data: dict[str, Any], keys: tuple[str, ...]) -> Any:
    lowered = {str(k).casefold(): v for k, v in data.items()}
    for key in keys:
        if key in lowered and lowered[key] not in (None, ""):
            return lowered[key]
    return None


def _to_number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        match = re.search(r"\d+(?:\.\d+)?", plain_fractions(value).replace(",", "."))
        return float(match.group(0)) if match else None
    return None


_HOURS = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(?:timer?|t|hours?|hrs?|h)\b\.?(?:\D*?(\d+)\s*(?:m|min\w*)\b)?",
    re.IGNORECASE,
)


def _to_minutes(value: Any) -> float | None:
    """Tiden i minutter. "1 time 30 min" er 90, ikke 1."""
    if isinstance(value, str) and (match := _HOURS.search(plain_fractions(value))):
        return float(match.group(1).replace(",", ".")) * 60 + float(match.group(2) or 0)
    return _to_number(value)


_STRING_INGREDIENT_RE = re.compile(
    r"^\s*(?P<amount>\d+(?:[.,]\d+)?)\s*(?P<unit>[a-zæøå.]+)?\s+(?P<name>.+?)\s*$", re.IGNORECASE
)
_UNIT_AFTER = re.compile(r"\d\s*([a-zæøå]+)\.?\s*$", re.IGNORECASE)


def _known_unit(unit: str) -> bool:
    return unit in UNIT_TABLE or unit in PIECE_UNITS or unit in EXTRA_SMALL_UNITS


def _parse_ingredient(raw: Any, lang: str = "da") -> Ingredient | str:
    """Returnerer en ingrediens, eller en tekst med årsagen til afvisning."""
    name_da = ""
    if isinstance(raw, str):
        match = _STRING_INGREDIENT_RE.match(plain_fractions(raw))
        if not match:
            return msg(lang, "rej_unreadable_ingredient", text=raw[:40])
        amount = _to_number(match.group("amount"))
        unit = (match.group("unit") or "stk").strip(".")
        name = match.group("name")
        if not _known_unit(fix_unit(unit.casefold())):
            # "2 røde løg": 'røde' er ikke en enhed, men en del af navnet
            name = f"{unit} {name}"
            unit = "stk"
    elif isinstance(raw, dict):
        name = _first(raw, _NAME_KEYS)
        amount_value = _first(raw, _AMOUNT_KEYS)
        amount = _to_number(amount_value)
        unit_value = _first(raw, _UNIT_KEYS)
        if not unit_value and isinstance(amount_value, str):
            # Enheden står sammen med mængden: "500 g" er ikke 500 stk.
            after = _UNIT_AFTER.search(plain_fractions(amount_value))
            unit_value = after.group(1) if after else None
        unit = str(unit_value).strip().strip(".") if unit_value else "stk"
        danish = _first(raw, _DANISH_KEYS)
        name_da = str(danish).strip() if danish else ""
    else:
        return msg(lang, "rej_unknown_ingredient")

    if not name or not str(name).strip():
        return msg(lang, "rej_no_ingredient_name")
    if amount is None or amount <= 0:
        return msg(lang, "rej_no_amount", name=name)
    unit_key = fix_unit(unit.casefold())
    if not _known_unit(unit_key):
        return msg(lang, "rej_unknown_unit", unit=unit, name=name)
    name = tidy_name(clean_name(str(name)))
    name_da = tidy_name(clean_name(name_da)) if name_da else ""
    if name_da.casefold() == name.casefold():
        name_da = ""
    return Ingredient(name, float(amount), unit_key, name_da)


_BRAND_WORD = re.compile(r"^[A-ZÆØÅ0-9&'.-]{3,}$")


@lru_cache(maxsize=1)
def _vocabulary() -> tuple[str, ...]:
    from .pricebook import REFERENCE_PRICES  # undgå ring-import

    words = {*REFERENCE_PRICES, *PACKAGE_SIZE}
    return tuple(sorted(words, key=lambda w: (-len(w.split()), -len(w))))


def tidy_name(name: str) -> str:
    """Et almindeligt varenavn: små bogstaver og uden mærkenavn.

    AI'en kopierer tit navnet fra tilbudsavisen: "KYLLINGEBRYSTFILET" bliver "kyllingebrystfilet",
    og "COMBINO Pasta i bronzeform" bliver "pasta", så varen kan findes i butikken og på lageret.
    """
    words = name.split()
    if not words:
        return name
    capitals = [w for w in words if sum(c.isalpha() for c in w) >= 3 and _BRAND_WORD.match(w)]
    lowered = " ".join(words).lower()
    if not capitals or len(capitals) == len(words):
        return lowered
    # Blandet versaler og almindelige ord: et mærkenavn og en vare ("COMBINO Pasta", "Arla
    # SKYR"). Findes en almindelig vare i navnet, er det den. Ellers beholdes hele navnet.
    plain = lowered.split()
    for known in _vocabulary():
        parts = known.split()
        for i in range(len(plain) - len(parts) + 1):
            if plain[i : i + len(parts)] == parts:
                return known
    return lowered


def step_text(raw: Any) -> str:
    """Teksten i et trin. Nogle modeller svarer med ``{"step": "Kog ris"}`` i stedet for tekst.

    Sådan et trin kan også være gemt som tekst (``"{'step': 'Kog ris'}"``) fra før 0.33.3."""
    if isinstance(raw, str):
        text = raw.strip()
        if not (text.startswith("{") and text.endswith("}")):
            return text
        try:
            raw = ast.literal_eval(text)
        except (ValueError, SyntaxError, MemoryError, RecursionError):
            return text
        if not isinstance(raw, dict):
            return text
    if isinstance(raw, dict):
        # {"step": 1, "text": "Kog ris"}: selve trinnet er den længste tekst
        return max((v.strip() for v in raw.values() if isinstance(v, str)), key=len, default="")
    return "" if raw is None else str(raw).strip()


def _parse_steps(raw: Any) -> tuple[str, ...]:
    if isinstance(raw, str):
        parts = [p.strip(" -•\t") for p in re.split(r"\n+|\s(?=\d+\.\s)", raw)]
    elif isinstance(raw, list):
        parts = [step_text(p) for p in raw]
    else:
        return ()
    cleaned = [re.sub(r"^\d+[.)]\s*", "", p) for p in parts if p]
    return tuple(fix_units_in(p) for p in cleaned if p)[:MAX_STEPS]


def parse_dishes(text: str, *, max_minutes: int, language: str = "da") -> ParseResult:
    """Læs retter ud af et AI-svar og afvis alt, der ikke holder.

    Er menuen på engelsk, skal hver ingrediens have et dansk navn (``name_da``), som bruges til
    tilbud, lager og kostkontrol, mens det engelske navn vises til brugeren.
    """
    result = ParseResult()
    try:
        data = extract_json(text)
    except ValueError:
        result.error = msg(language, "ai_no_json")
        return result

    items: Any = data
    if isinstance(data, dict):
        items = _first(data, _DISH_KEYS)
        if items is None and _first(data, _NAME_KEYS) and _first(data, _ING_KEYS):
            items = [data]
            # Blev svaret klippet over, er det første, der kan læses, kun den første ret.
            if len(whole := whole_dishes(text)) > 1:
                items = whole
    if not isinstance(items, list) or not items:
        result.error = msg(language, "ai_no_list")
        return result

    for raw in items:
        if not isinstance(raw, dict):
            result.rejected.append(("?", msg(language, "rej_unknown_dish")))
            continue
        name = _first(raw, _NAME_KEYS)
        label = str(name).strip() if name else "?"
        if not name or not 3 <= len(label) <= 90:
            result.rejected.append((label, msg(language, "rej_no_name")))
            continue

        minutes_raw = _to_minutes(_first(raw, _MIN_KEYS))
        if minutes_raw is None or minutes_raw <= 0:
            result.rejected.append((label, msg(language, "rej_no_time")))
            continue
        minutes = round(minutes_raw)
        if minutes > max_minutes:
            result.rejected.append(
                (label, msg(language, "rej_too_slow", minutes=minutes, limit=max_minutes))
            )
            continue

        raw_ingredients = _first(raw, _ING_KEYS)
        if not isinstance(raw_ingredients, list) or not raw_ingredients:
            result.rejected.append((label, msg(language, "rej_no_ingredients")))
            continue
        ingredients: list[Ingredient] = []
        problems: list[str] = []
        for item in raw_ingredients:
            parsed = _parse_ingredient(item, language)
            if isinstance(parsed, Ingredient):
                ingredients.append(parsed)
            else:
                problems.append(parsed)
        if not ingredients or len(problems) > len(raw_ingredients) * 0.4:
            result.rejected.append(
                (
                    label,
                    msg(language, "rej_bad_ingredients", problems="; ".join(problems[:2])),
                )
            )
            continue

        if language == "en":
            # Uden det danske navn kan en vare hverken sammenlignes med tilbud eller lageret.
            nameless = next((i.name for i in ingredients if not i.name_da), None)
            if nameless:
                result.rejected.append((label, msg(language, "rej_no_danish_name", name=nameless)))
                continue

        # Navnet må ikke love noget, som ingredienserne ikke har ("med pasta" uden pasta).
        missing = missing_from_title(label, [n for i in ingredients for n in (i.name, i.name_da)])
        if missing:
            result.rejected.append(
                (label, msg(language, "rej_title_mismatch", words=", ".join(missing)))
            )
            continue

        steps = _parse_steps(_first(raw, _STEP_KEYS))
        if not steps:
            result.rejected.append((label, msg(language, "rej_no_steps")))
            continue

        description = _first(raw, _DESC_KEYS)
        result.dishes.append(
            Dish(
                name=label,
                minutes=minutes,
                description=str(description).strip() if description else "",
                ingredients=tuple(ingredients),
                steps=steps,
            )
        )
    if not result.dishes and not result.rejected:
        result.error = msg(language, "ai_no_dishes")
    return result


def ingredient_base_amount(ingredient: Ingredient):
    """Ingrediensens mængde i kg, l eller stk (None for knivspids og ukendte enheder)."""
    return to_base(ingredient.amount, ingredient.unit)
