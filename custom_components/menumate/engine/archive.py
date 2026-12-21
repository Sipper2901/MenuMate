"""Historik: tidligere menuer, så man kan kigge tilbage (som standard et år).

Når en dag er gået, eller en ny menu erstatter den gamle, gemmes dagens ret, som den så ud:
opskrift, mængder til husstanden, skønnet pris, hvad den kostede at lave, og om den blev lavet
eller sprunget over. Bedømmelsen gemmes ikke her, men læses fra ``History``, så den altid er den
seneste.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

DEFAULT_KEEP_DAYS = 365
KEEP_CHOICES = (90, 182, 365, 730)
MAX_STEPS = 30
MAX_LINES = 40


def _text(value: Any, limit: int = 2000) -> str:
    return str(value or "")[:limit]


def _texts(values: Any, limit: int) -> list[str]:
    if not isinstance(values, list | tuple):
        return []
    return [_text(v, 500) for v in values[:limit] if v]


def _num(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return round(number, 2) if number == number else None  # NaN -> None


@dataclass(slots=True)
class ArchivedDinner:
    day: date
    dish: str
    minutes: int = 0
    description: str = ""
    ingredients: list[str] = field(default_factory=list)  # mængder til husstanden den dag
    steps: list[str] = field(default_factory=list)
    status: str = "planned"  # "cooked" | "skipped" | "planned" (ikke markeret)
    leftovers_from: date | None = None
    portions: float | None = None
    estimated_cost: float | None = None
    meal_cost: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "day": self.day.isoformat(),
            "dish": self.dish,
            "minutes": self.minutes,
            "description": self.description,
            "ingredients": self.ingredients,
            "steps": self.steps,
            "status": self.status,
            "leftovers_from": self.leftovers_from.isoformat() if self.leftovers_from else None,
            "portions": self.portions,
            "estimated_cost": self.estimated_cost,
            "meal_cost": self.meal_cost,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ArchivedDinner | None:
        try:
            day = date.fromisoformat(str(data["day"]))
        except (KeyError, TypeError, ValueError):
            return None
        dish = _text(data.get("dish"), 200).strip()
        if not dish:
            return None
        try:
            minutes = max(0, int(data.get("minutes") or 0))
        except (TypeError, ValueError):
            minutes = 0
        status = data.get("status")
        leftovers = data.get("leftovers_from")
        try:
            leftovers_from = date.fromisoformat(leftovers) if leftovers else None
        except (TypeError, ValueError):
            leftovers_from = None
        return cls(
            day=day,
            dish=dish,
            minutes=minutes,
            description=_text(data.get("description")),
            ingredients=_texts(data.get("ingredients"), MAX_LINES),
            steps=_texts(data.get("steps"), MAX_STEPS),
            status=status if status in ("cooked", "skipped", "planned") else "planned",
            leftovers_from=leftovers_from,
            portions=_num(data.get("portions")),
            estimated_cost=_num(data.get("estimated_cost")),
            meal_cost=_num(data.get("meal_cost")),
        )

    @classmethod
    def from_attributes(cls, attrs: Mapping[str, Any]) -> ArchivedDinner | None:
        """Fra ``MenuMateManager.dinner_attributes``: sådan som dagen ser ud lige nu."""
        status = "cooked" if attrs.get("cooked") else "skipped" if attrs.get("skipped") else ""
        return cls.from_dict({**attrs, "day": attrs.get("date"), "status": status or "planned"})


@dataclass(slots=True)
class Archive:
    days: dict[str, ArchivedDinner] = field(default_factory=dict)  # dato -> ret

    def record(self, dinner: ArchivedDinner) -> None:
        """Gem (eller opdatér) dagens ret."""
        self.days[dinner.day.isoformat()] = dinner

    def record_all(self, dinners: Iterable[ArchivedDinner | None]) -> int:
        count = 0
        for dinner in dinners:
            if dinner is not None:
                self.record(dinner)
                count += 1
        return count

    def get(self, day: date) -> ArchivedDinner | None:
        return self.days.get(day.isoformat())

    def between(self, first: date, last: date) -> list[ArchivedDinner]:
        return sorted(
            (d for d in self.days.values() if first <= d.day <= last), key=lambda d: d.day
        )

    @property
    def first_day(self) -> date | None:
        return min((d.day for d in self.days.values()), default=None)

    def prune(self, today: date, keep_days: int = DEFAULT_KEEP_DAYS) -> None:
        oldest = today - timedelta(days=max(1, keep_days))
        self.days = {k: d for k, d in self.days.items() if d.day >= oldest}

    def to_list(self) -> list[dict[str, Any]]:
        return [d.to_dict() for d in sorted(self.days.values(), key=lambda d: d.day)]

    @classmethod
    def from_list(cls, data: Any) -> Archive:
        archive = cls()
        for raw in data if isinstance(data, list) else []:
            if isinstance(raw, Mapping) and (dinner := ArchivedDinner.from_dict(raw)) is not None:
                archive.record(dinner)
        return archive


def valid_keep_days(value: Any) -> int:
    try:
        days = int(value)
    except (TypeError, ValueError):
        return DEFAULT_KEEP_DAYS
    return days if days in KEEP_CHOICES else DEFAULT_KEEP_DAYS
