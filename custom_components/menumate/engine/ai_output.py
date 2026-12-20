"""Læs og kontrollér svar fra AI'en.

Små lokale modeller svarer ikke altid præcist. Derfor accepterer vi løse
formater, men kontrollerer alt i kode, før noget kommer på menuen.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from .ingredients import UNIT_TABLE, to_base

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


@dataclass(frozen=True, slots=True)
class Ingredient:
    name: str
    amount: float
    unit: str  # som skrevet, fx "g", "dl", "stk"

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "amount": self.amount, "unit": self.unit}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Ingredient:
        return cls(str(data["name"]), float(data["amount"]), str(data["unit"]))


@dataclass(frozen=True, slots=True)
class Dish:
    name: str
    minutes: int
    description: str
    ingredients: tuple[Ingredient, ...]
    steps: tuple[str, ...]
    base_servings: float = BASE_SERVINGS

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "minutes": self.minutes,
            "description": self.description,
            "ingredients": [i.to_dict() for i in self.ingredients],
            "steps": list(self.steps),
            "base_servings": self.base_servings,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Dish:
        return cls(
            name=str(data["name"]),
            minutes=int(data["minutes"]),
            description=str(data.get("description", "")),
            ingredients=tuple(Ingredient.from_dict(i) for i in data["ingredients"]),
            steps=tuple(str(s) for s in data.get("steps", [])),
            base_servings=float(data.get("base_servings", BASE_SERVINGS)),
        )


@dataclass(slots=True)
class ParseResult:
    dishes: list[Dish] = field(default_factory=list)
    rejected: list[tuple[str, str]] = field(default_factory=list)  # (navn, årsag)
    error: str | None = None  # hele svaret kunne ikke læses


def extract_json(text: str) -> Any:
    """Find JSON i et svar, også når modellen har pakket det ind i tekst eller kodeblokke."""
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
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
    raise ValueError("Ingen læsbar JSON i svaret")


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
        text = value.strip().replace(",", ".")
        match = re.search(r"\d+(?:\.\d+)?", text)
        if match:
            number = float(match.group(0))
            # "1/2" eller "½"
            if "½" in text and number == 0:
                return 0.5
            return number
        if "½" in text:
            return 0.5
    return None


_STRING_INGREDIENT_RE = re.compile(
    r"^\s*(?P<amount>\d+(?:[.,]\d+)?|½)\s*(?P<unit>[a-zæøå.]+)?\s+(?P<name>.+?)\s*$", re.IGNORECASE
)


def _parse_ingredient(raw: Any) -> Ingredient | str:
    """Returnerer en ingrediens, eller en tekst med årsagen til afvisning."""
    if isinstance(raw, str):
        match = _STRING_INGREDIENT_RE.match(raw)
        if not match:
            return f"kan ikke læse ingrediensen '{raw[:40]}'"
        amount = _to_number(match.group("amount"))
        unit = (match.group("unit") or "stk").strip(".")
        name = match.group("name")
        if unit.casefold() not in UNIT_TABLE and unit.casefold() not in ("knsp", "knivspids"):
            # "2 røde løg": 'røde' er ikke en enhed, men en del af navnet
            name = f"{unit} {name}"
            unit = "stk"
    elif isinstance(raw, dict):
        name = _first(raw, _NAME_KEYS)
        amount = _to_number(_first(raw, _AMOUNT_KEYS))
        unit_value = _first(raw, _UNIT_KEYS)
        unit = str(unit_value).strip().strip(".") if unit_value else "stk"
    else:
        return "ingrediens har et ukendt format"

    if not name or not str(name).strip():
        return "ingrediens uden navn"
    if amount is None or amount <= 0:
        return f"ingrediensen '{name}' mangler en mængde"
    unit_key = unit.casefold()
    if unit_key not in UNIT_TABLE and unit_key not in ("knsp", "knivspids"):
        return f"ukendt enhed '{unit}' ved '{name}'"
    return Ingredient(str(name).strip(), float(amount), unit_key)


def _parse_steps(raw: Any) -> tuple[str, ...]:
    if isinstance(raw, str):
        parts = [p.strip(" -•\t") for p in re.split(r"\n+|\s(?=\d+\.\s)", raw)]
    elif isinstance(raw, list):
        parts = [str(p).strip() for p in raw]
    else:
        return ()
    cleaned = [re.sub(r"^\d+[.)]\s*", "", p) for p in parts if p]
    return tuple(p for p in cleaned if p)[:15]


def parse_dishes(text: str, *, max_minutes: int) -> ParseResult:
    """Læs retter ud af et AI-svar og afvis alt, der ikke holder."""
    result = ParseResult()
    try:
        data = extract_json(text)
    except ValueError as err:
        result.error = str(err)
        return result

    items: Any = data
    if isinstance(data, dict):
        items = _first(data, _DISH_KEYS)
        if items is None and _first(data, _NAME_KEYS) and _first(data, _ING_KEYS):
            items = [data]
    if not isinstance(items, list) or not items:
        result.error = "Svaret indeholder ingen liste med retter"
        return result

    for raw in items:
        if not isinstance(raw, dict):
            result.rejected.append(("?", "ret har et ukendt format"))
            continue
        name = _first(raw, _NAME_KEYS)
        label = str(name).strip() if name else "?"
        if not name or not 3 <= len(label) <= 90:
            result.rejected.append((label, "retten mangler et brugbart navn"))
            continue

        minutes_raw = _to_number(_first(raw, _MIN_KEYS))
        if minutes_raw is None or minutes_raw <= 0:
            result.rejected.append((label, "mangler tilberedningstid"))
            continue
        minutes = round(minutes_raw)
        if minutes > max_minutes:
            result.rejected.append(
                (label, f"tager {minutes} min, mere end de {max_minutes} min, der er tilladt")
            )
            continue

        raw_ingredients = _first(raw, _ING_KEYS)
        if not isinstance(raw_ingredients, list) or not raw_ingredients:
            result.rejected.append((label, "mangler ingredienser"))
            continue
        ingredients: list[Ingredient] = []
        problems: list[str] = []
        for item in raw_ingredients:
            parsed = _parse_ingredient(item)
            if isinstance(parsed, Ingredient):
                ingredients.append(parsed)
            else:
                problems.append(parsed)
        if not ingredients or len(problems) > len(raw_ingredients) * 0.4:
            result.rejected.append(
                (label, "for mange ingredienser kunne ikke læses: " + "; ".join(problems[:2]))
            )
            continue

        steps = _parse_steps(_first(raw, _STEP_KEYS))
        if not steps:
            result.rejected.append((label, "mangler fremgangsmåde"))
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
        result.error = "Svaret indeholder ingen retter"
    return result


def ingredient_base_amount(ingredient: Ingredient):
    """Ingrediensens mængde i kg, l eller stk (None for knivspids og ukendte enheder)."""
    return to_base(ingredient.amount, ingredient.unit)
