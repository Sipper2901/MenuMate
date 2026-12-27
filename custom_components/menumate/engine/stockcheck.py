"""«Har I stadig det her?»: hvornår en ting på lageret skal tjekkes.

Alt på lageret har en dag, hvor MenuMate spørger. Dagen regnes fra den dag, tingen kom på lageret
eller sidst blev bekræftet, og afhænger af, hvad det er: fersk kød længe før pasta. Man kan også
selv vælge en dato for én ting. Tiderne er kun til at spørge efter. De siger intet om, hvor længe
maden kan spises."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from .aisles import classify
from .ingredients import normalise_name
from .pantry import PantryItem

LATER_DAYS = 7  # «spørg igen» og den næste besked, hvis ingen svarer
MAX_DAYS = 730
MAX_LISTED = 8  # så mange ting nævnes i én besked

# Dage, før der spørges. 0 = spørg aldrig om den slags.
DEFAULT_DAYS: dict[str, int] = {
    "meat_fish": 3,
    "bakery": 5,
    "produce": 7,
    "dairy": 10,
    "sturdy": 21,
    "pantry": 90,
    "frozen": 90,
}

# Holder længere end resten af grøntsagerne og mejerivarerne
_STURDY = re.compile(
    r"kartof|\bløg\b|rødløg|skalotteløg|hvidløg|gulerod|gulerød|rødbede|pastinak|selleri(?!stang)"
    r"|persillerod|jordskok|hvidkål|rødkål|græskar|ingefær|æbler?\b|citron|\bæg\b|smør\b|\bost\b"
    r"|parmesan|potato|\bonions?\b|garlic|carrot|beetroot|parsnip|cabbage|ginger|\bapples?\b"
    r"|lemon|\beggs?\b|\bbutter\b|\bcheese\b",
    re.IGNORECASE,
)


def group(item: PantryItem) -> str:
    """Hvilken af tiderne i ``DEFAULT_DAYS`` tingen følger."""
    aisle = classify(item.name)
    if item.frozen or aisle == "frozen":
        return "frozen"
    if aisle in ("produce", "dairy") and _STURDY.search(item.name):
        return "sturdy"
    return aisle if aisle in DEFAULT_DAYS else "pantry"


def valid_days(raw: Any) -> dict[str, int]:
    """Tiderne fra indstillingerne. Mangler en, eller er den forkert, gælder standarden."""
    given = raw if isinstance(raw, Mapping) else {}
    result = {}
    for key, default in DEFAULT_DAYS.items():
        try:
            result[key] = max(0, min(int(given.get(key, default)), MAX_DAYS))
        except (TypeError, ValueError):
            result[key] = default
    return result


def _have(item: PantryItem) -> dict[str, float]:
    found: dict[str, float] = {}
    for part in item.parts():
        base = part.base_amount()
        if base is not None:
            found[base.unit] = round(found.get(base.unit, 0.0) + base.value, 4)
    return found


@dataclass(slots=True)
class Check:
    since: date  # kom på lageret eller blev sidst bekræftet
    on: date | None = None  # en dato, man selv har valgt
    later: date | None = None  # «spørg igen» tidligst denne dag
    told: date | None = None  # sidste besked
    have: dict[str, float] = field(default_factory=dict)
    frozen: bool = False

    def to_dict(self) -> dict[str, Any]:
        dates = {"since": self.since, "on": self.on, "later": self.later, "told": self.told}
        return {
            **{k: d.isoformat() for k, d in dates.items() if d},
            "have": self.have,
            "frozen": self.frozen,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Check:
        def day(key: str) -> date | None:
            return date.fromisoformat(str(data[key])) if data.get(key) else None

        since = day("since")
        if since is None:
            raise ValueError("since")
        return cls(
            since,
            day("on"),
            day("later"),
            day("told"),
            {str(k): float(v) for k, v in (data.get("have") or {}).items()},
            bool(data.get("frozen")),
        )


class StockChecks:
    def __init__(self) -> None:
        self.checks: dict[str, Check] = {}

    def load(self, raw: Any) -> None:
        self.checks = {}
        for key, data in (raw if isinstance(raw, Mapping) else {}).items():
            try:
                self.checks[str(key)] = Check.from_dict(data)
            except (AttributeError, TypeError, ValueError):
                continue

    def to_dict(self) -> dict[str, Any]:
        return {k: c.to_dict() for k, c in self.checks.items()}

    def sync(self, items: Iterable[PantryItem], today: date) -> None:
        """Følg med lageret. Nyt, og det, der er kommet mere af, begynder forfra."""
        seen: dict[str, Check] = {}
        for item in items:
            key, have = normalise_name(item.name), _have(item)
            check = self.checks.get(key)
            if check is None:
                check = Check(today)
            elif item.frozen != check.frozen or any(
                value > check.have.get(unit, 0.0) + 1e-6 for unit, value in have.items()
            ):
                check.since, check.later, check.told = today, None, None
            check.have, check.frozen = have, item.frozen
            seen[key] = check
        self.checks = seen

    def due_on(self, item: PantryItem, days: Mapping[str, int], *, dated: bool) -> date | None:
        """Dagen, der spørges. ``dated``: en ting med holdbarhed har sin egen påmindelse."""
        check = self.checks.get(normalise_name(item.name))
        if check is None:
            return None
        if check.on is not None:
            due = check.on
        else:
            wait = days.get(group(item), 0)
            if wait <= 0 or (dated and item.expires is not None):
                return None
            due = check.since + timedelta(days=wait)
        return max(due, check.later) if check.later else due

    def due(
        self, items: Iterable[PantryItem], days: Mapping[str, int], today: date, *, dated: bool
    ) -> list[PantryItem]:
        """Det, der skal tjekkes nu. Det, der har ventet længst, først."""
        found = [
            (day, item.name.casefold(), item)
            for item in items
            if (day := self.due_on(item, days, dated=dated)) is not None and day <= today
        ]
        return [item for _day, _name, item in sorted(found, key=lambda x: x[:2])]

    def untold(self, items: Iterable[PantryItem], today: date) -> list[PantryItem]:
        """Det, der ikke er sendt besked om den seneste uge."""
        limit = today - timedelta(days=LATER_DAYS)
        return [
            i
            for i in items
            if (c := self.checks.get(normalise_name(i.name))) and (not c.told or c.told <= limit)
        ]

    def mark_told(self, items: Iterable[PantryItem], today: date) -> None:
        for item in items:
            if check := self.checks.get(normalise_name(item.name)):
                check.told = today

    def confirm(self, name: str, today: date) -> None:
        if check := self.checks.get(normalise_name(name)):
            check.since, check.on, check.later, check.told = today, None, None, None

    def later(self, name: str, today: date) -> None:
        if check := self.checks.get(normalise_name(name)):
            check.later, check.told = today + timedelta(days=LATER_DAYS), None

    def set_date(self, name: str, day: date | None) -> None:
        if check := self.checks.get(normalise_name(name)):
            check.on, check.later, check.told = day, None, None
