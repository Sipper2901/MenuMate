"""Datamodeller. Ingen Home Assistant-afhængigheder."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Any


class Sex(StrEnum):
    """Køn bruges kun til at regne portionsstørrelse ud."""

    MALE = "male"
    FEMALE = "female"
    OTHER = "other"  # ikke oplyst eller andet: der bruges et gennemsnit


class Kind(StrEnum):
    """Om personen spiser som voksen eller som barn. Uden valg afgør alderen (18 år)."""

    ADULT = "adult"
    CHILD = "child"


class Verdict(StrEnum):
    """Hvad man synes om en ret, efter man har spist den."""

    HIT = "hit"
    FINE = "fine"  # ganske fin
    DISLIKE = "dislike"  # kan ikke lide


@dataclass(frozen=True, slots=True)
class Person:
    """En person i husstanden."""

    id: str
    name: str
    sex: Sex
    age: int
    age_as_of: date  # dato, hvor alderen blev oplyst
    kind: Kind | None = None  # None = afgøres af alderen
    born: date | None = None

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Navn må ikke være tomt")
        if not 0 <= self.age <= 120:
            raise ValueError("Alder skal være mellem 0 og 120 år")

    def age_on(self, today: date) -> int:
        """Alder på en given dag. Brug fødselsdagen eller årsdagen for oplysningen."""
        if self.born:
            try:
                anniversary = self.born.replace(year=today.year)
            except ValueError:
                anniversary = date(today.year, 2, 28)
            return max(0, today.year - self.born.year - int(today < anniversary))
        if today <= self.age_as_of:
            return self.age
        years = today.year - self.age_as_of.year
        if (today.month, today.day) < (self.age_as_of.month, self.age_as_of.day):
            years -= 1
        return self.age + years

    def is_adult_on(self, today: date) -> bool:
        """Voksen eller barn. Et valg af type går forud for alderen."""
        if self.kind is not None:
            return self.kind is Kind.ADULT
        return self.age_on(today) >= 18

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "sex": self.sex.value,
            "age": self.age,
            "age_as_of": self.age_as_of.isoformat(),
        }
        if self.born:
            data["born"] = self.born.isoformat()
        if self.kind is not None:
            data["kind"] = self.kind.value
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Person:
        return cls(
            id=str(data["id"]),
            name=str(data["name"]),
            sex=Sex(data.get("sex", Sex.OTHER)),
            age=int(data["age"]),
            age_as_of=date.fromisoformat(data["age_as_of"]),
            born=date.fromisoformat(data["born"]) if data.get("born") else None,
            kind=Kind(data["kind"]) if data.get("kind") in ("adult", "child") else None,
        )


@dataclass(frozen=True, slots=True)
class Offer:
    """En avisvare eller et produkt, som kilden oplyser det."""

    id: str
    name: str
    description: str
    business_id: str
    business_name: str
    price: float | None
    app_price: float | None
    unit_price: float | None  # som kilden oplyser den (kan være forkert)
    base_unit: str | None  # "kilogram" | "liter" | "piece" som kilden oplyser
    valid_from: date | None
    valid_until: date | None
    source: str  # "publication" (avis) eller "business_product" (fast sortiment)
    link: str | None = None
    # Kilden har selv fundet varen til søgeordet, så navnet skal ikke kontrolleres igen
    matched: bool = False
    loose: bool = False  # løsvægt: størrelsen er ét stk, ikke en pakke, man skal købe

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "business_id": self.business_id,
            "business_name": self.business_name,
            "price": self.price,
            "app_price": self.app_price,
            "unit_price": self.unit_price,
            "base_unit": self.base_unit,
            "valid_from": self.valid_from.isoformat() if self.valid_from else None,
            "valid_until": self.valid_until.isoformat() if self.valid_until else None,
            "source": self.source,
            "link": self.link,
        }


@dataclass(frozen=True, slots=True)
class PricedOffer:
    """En avisvare med en enhedspris, som MenuMate selv har regnet efter."""

    offer: Offer
    price: float | None  # pris pr. pakke, der faktisk kan bruges
    unit_price: float | None  # kr. pr. kg, l eller stk.
    unit: str | None  # "kg" | "l" | "stk"
    basis: str  # "tekst" | "kilde" | "ukendt"
    package_amount: float | None  # pakkens størrelse i kg, l eller stk
    multi: bool  # dækker flere forskellige varer ("frit valg" osv.)
    suspicious: bool  # tallene passer ikke sammen
    uses_app_price: bool = False
    warnings: tuple[str, ...] = ()
    check: str = ""  # "both" eller "conflict", se ``pricecheck``
    leaflet_price: float | None = None  # avisens pris, når butikkens egen er en anden

    @property
    def rankable(self) -> bool:
        """Kan tilbuddet bruges til at sammenligne priser?"""
        return self.unit_price is not None and not self.multi and not self.suspicious


@dataclass(frozen=True, slots=True)
class Store:
    """En fysisk butik."""

    id: str
    business_id: str
    business_name: str
    name: str
    address: str
    postal_code: str
    city: str
    latitude: float | None
    longitude: float | None

    @property
    def label(self) -> str:
        parts = [self.business_name]
        if self.address:
            parts.append(self.address)
        return ", ".join(parts)


@dataclass(frozen=True, slots=True)
class Business:
    """En butikskæde med mindst én avis."""

    id: str
    name: str
