"""Lageret: ting man har hjemme og gerne vil have brugt."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import date
from typing import Any

from .i18n import msg
from .ingredients import UNIT_TABLE, Amount, format_amount, normalise_name, to_base
from .matcher import name_matches

MAX_PROMPT_ITEMS = 30  # så mange ting på lageret fortæller vi AI'en om

_NUMBER = r"\d+(?:[.,]\d+)?"
_UNITS = "|".join(re.escape(u) for u in sorted(UNIT_TABLE, key=len, reverse=True))
_LETTER = "A-Za-zÆØÅæøåéÉüÜöÖäÄ"
# "2 kg kartofler", "2kg kartofler", "6 æg", "1,5 l mælk" (enheden må udelades)
_LEADING = re.compile(
    rf"^(?P<n>{_NUMBER})\s*(?:(?P<u>{_UNITS})(?![{_LETTER}])\.?)?\s+(?P<name>.+)$", re.IGNORECASE
)
# "kartofler 2 kg", "æg 6"
_TRAILING = re.compile(
    rf"^(?P<name>.+?)\s+(?P<n>{_NUMBER})\s*(?:(?P<u>{_UNITS})(?![{_LETTER}])\.?)?$", re.IGNORECASE
)
_SPLIT = re.compile(r"(?<!\d),(?!\d)|[;\n]")


def split_pantry_text(text: str) -> list[str]:
    """Del en tekst med flere ting op: "2 kg kartofler, 6 æg" bliver til to."""
    return [part.strip() for part in _SPLIT.split(text) if part.strip()]


def parse_pantry_text(text: str) -> PantryItem:
    """Læs en ting skrevet i fri tekst. Rejser ``ValueError``, hvis der ikke er noget navn.

    Eksempler: "2 kg kartofler", "6 æg" (stk), "1,5 l mælk", "kartofler 2 kg", "hakket oksekød".
    """
    raw = " ".join(text.split())
    for pattern in (_LEADING, _TRAILING):
        match = pattern.match(raw)
        if match is None:
            continue
        name = match.group("name").strip(" ,.-")
        if not name or not re.search(rf"[{_LETTER}]", name) or name.casefold() in UNIT_TABLE:
            continue
        amount = float(match.group("n").replace(",", "."))
        unit = (match.group("u") or "stk").casefold()
        return PantryItem(name=name, amount=amount, unit=unit)
    words = [w for w in raw.casefold().split() if w.rstrip(".") not in UNIT_TABLE]
    if not any(re.search(rf"[{_LETTER}]", w) for w in words):
        raise ValueError("no name")
    return PantryItem(name=raw)


@dataclass(frozen=True, slots=True)
class PantryItem:
    name: str
    amount: float | None = None  # None = "har noget", mængde ukendt
    unit: str | None = None
    use_first: bool = True  # skal bruges først
    expires: date | None = None

    def amount_text(self, language: str = "da") -> str:
        """Mængden som tekst, fx "2 kg". Tom, hvis mængden ikke er kendt."""
        base = self.base_amount()
        if base is not None and self.unit and self.amount is not None:
            plain = self.unit.casefold().rstrip(".") in {"stk", "stykke", "stykker", "pcs", "pc"}
            if base.unit == "stk" and not plain:
                return f"{self.amount:g} {self.unit}"  # "3 dåser", "1 pose"
            return format_amount(base.value, base.unit, language)
        if self.amount is not None and self.unit:
            return f"{self.amount:g} {self.unit}"
        return ""

    def text(self, language: str = "da") -> str:
        """Hele tingen som tekst, fx "2 kg kartofler"."""
        amount = self.amount_text(language)
        return f"{amount} {self.name}" if amount else self.name

    def base_amount(self) -> Amount | None:
        if self.amount is None or not self.unit:
            return None
        return to_base(self.amount, self.unit)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "amount": self.amount,
            "unit": self.unit,
            "use_first": self.use_first,
            "expires": self.expires.isoformat() if self.expires else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PantryItem:
        expires = data.get("expires")
        return cls(
            name=str(data["name"]),
            amount=float(data["amount"]) if data.get("amount") is not None else None,
            unit=data.get("unit"),
            use_first=bool(data.get("use_first", True)),
            expires=date.fromisoformat(expires) if expires else None,
        )


@dataclass(slots=True)
class Pantry:
    items: list[PantryItem] = field(default_factory=list)

    def add(self, item: PantryItem) -> None:
        """Læg til lageret. Findes varen allerede, lægges mængden sammen."""
        key = normalise_name(item.name)
        for i, existing in enumerate(self.items):
            if normalise_name(existing.name) != key:
                continue
            a, b = existing.base_amount(), item.base_amount()
            if a is not None and b is not None and a.unit == b.unit:
                total = a.value + b.value
                merged = replace(
                    existing,
                    amount=total,
                    unit=a.unit,
                    use_first=existing.use_first or item.use_first,
                    expires=min((d for d in (existing.expires, item.expires) if d), default=None),
                )
            else:
                merged = replace(
                    item,
                    expires=min((d for d in (existing.expires, item.expires) if d), default=None),
                )
            self.items[i] = merged
            return
        self.items.append(item)

    def remove(self, name: str) -> bool:
        key = normalise_name(name)
        before = len(self.items)
        self.items = [i for i in self.items if normalise_name(i.name) != key]
        return len(self.items) < before

    def use_first(self, today: date) -> list[PantryItem]:
        """Det, der skal bruges først: udløber snarest, derefter resten."""
        wanted = [i for i in self.items if i.use_first]
        return sorted(wanted, key=lambda i: (i.expires or date.max, i.name.casefold()))

    def prompt_items(
        self, today: date, language: str = "da", limit: int = MAX_PROMPT_ITEMS
    ) -> list[str]:
        """Det, der skal bruges først, som tekst til AI'en: "kartofler (2 kg)", udløb først."""
        lines: list[str] = []
        for item in self.use_first(today)[:limit]:
            details = [d for d in (item.amount_text(language),) if d]
            if item.expires:
                stamp = item.expires.strftime("%d.%m" if language == "da" else "%d/%m")
                details.append(msg(language, "pantry_expires", date=stamp))
            lines.append(f"{item.name} ({', '.join(details)})" if details else item.name)
        return lines

    def unused(self, today: date, ingredients: Iterable[str]) -> list[PantryItem]:
        """Ting, der skulle bruges først, men ikke er i nogen af ingredienserne."""
        names = list(ingredients)
        return [
            item
            for item in self.use_first(today)
            if not any(name_matches(name, item.name) for name in names)
        ]

    def find(self, ingredient: str) -> PantryItem | None:
        for item in self.items:
            if name_matches(ingredient, item.name):
                return item
        return None

    def to_list(self) -> list[dict[str, Any]]:
        return [i.to_dict() for i in self.items]

    @classmethod
    def from_list(cls, data: list[dict[str, Any]] | None) -> Pantry:
        return cls([PantryItem.from_dict(d) for d in data or []])
