"""Lageret: ting man har hjemme og gerne vil have brugt."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date
from typing import Any

from .ingredients import Amount, normalise_name, to_base
from .matcher import name_matches


@dataclass(frozen=True, slots=True)
class PantryItem:
    name: str
    amount: float | None = None  # None = "har noget", mængde ukendt
    unit: str | None = None
    use_first: bool = True  # skal bruges først
    expires: date | None = None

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
