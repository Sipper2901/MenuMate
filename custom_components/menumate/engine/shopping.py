"""Indkøbsliste: læg ingredienser sammen, træk lageret fra og vælg billigste tilbud."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import date
from typing import Any

from .ai_output import Dish
from .aisles import classify
from .i18n import msg
from .ingredients import (
    DEFAULT_STAPLES,
    SMALL_UNITS,
    format_amount,
    is_staple,
    normalise_name,
    shopping_amount,
    to_base,
)
from .matcher import collapse
from .models import PricedOffer
from .pantry import Pantry
from .stores import FAVORITE_MARGIN

# Skøn over, hvad en vare uden fundet pris koster, efter afdeling (kr. for det, der købes).
# Bruges kun som skøn, så retter med ukendte varer ikke ser gratis ud og ikke ser dyre ud.
TYPICAL_PRICE: dict[str, float] = {
    "produce": 15.0,
    "bakery": 20.0,
    "pantry": 15.0,
    "drinks": 15.0,
    "household": 25.0,
    "meat_fish": 45.0,
    "dairy": 15.0,
    "frozen": 25.0,
}
TYPICAL_OTHER = 20.0


def typical_price(item_or_aisle: ShoppingItem | str) -> float:
    """Skønnet pris for en vare uden tilbud, ud fra afdelingen."""
    aisle = item_or_aisle if isinstance(item_or_aisle, str) else item_or_aisle.aisle
    return TYPICAL_PRICE.get(aisle or "", TYPICAL_OTHER)


# Ca. vægt pr. stykke i kg, så "2 løg" kan sammenlignes med en kilopris.
AVG_PIECE_KG: dict[str, float] = {
    "løg": 0.15,
    "rødløg": 0.12,
    "gulerod": 0.1,
    "gulerødder": 0.1,
    "kartoffel": 0.12,
    "kartofler": 0.12,
    "tomat": 0.12,
    "tomater": 0.12,
    "peberfrugt": 0.2,
    "agurk": 0.4,
    "citron": 0.1,
    "æble": 0.18,
    "æbler": 0.18,
    "avocado": 0.2,
    "hvidløg": 0.05,
    "porre": 0.2,
    "broccoli": 0.4,
    "citroner": 0.1,
    "lime": 0.07,
    "ingefær": 0.05,
    "spidskål": 0.8,
    "hvidkål": 1.2,
    "rødkål": 1.0,
    "salat": 0.3,
    "icebergsalat": 0.5,
    "aubergine": 0.3,
    "fennikel": 0.25,
    "selleri": 0.6,
    "knoldselleri": 0.6,
    "mango": 0.35,
    "banan": 0.12,
    "bananer": 0.12,
    "squash": 0.3,
    "blomkål": 0.7,
    "sød kartoffel": 0.3,
    "pastinak": 0.15,
    "rødbede": 0.12,
    "rødbeder": 0.12,
}


def _money(value: float, language: str = "da") -> str:
    text = f"{value:.2f}"
    return text.replace(".", ",") if language == "da" else text


@dataclass(frozen=True, slots=True)
class Need:
    name: str  # dansk varenavn: bruges til tilbud, lager og basisvarer
    amount: float | None  # None = mængden er for lille til at regne på
    unit: str | None  # "kg" | "l" | "stk"
    label: str = ""  # navnet, der vises, hvis det er et andet (fx engelsk)


@dataclass(frozen=True, slots=True)
class ShoppingItem:
    name: str
    amount: float | None
    unit: str | None
    display: str  # fx "800 g kartofler"
    label: str = ""  # navn på menuens sprog, hvis det er et andet end ``name``
    aisle: str = ""  # afdeling i butikken, se ``aisles``
    on_offer: bool = False  # tilbud fra ugens avis (ikke bare en vare til normal pris)
    business_id: str | None = None
    store: str | None = None
    price: float | None = None  # skønnet pris for hele mængden
    packages: int | None = None
    offer_id: str | None = None
    offer_name: str | None = None
    unit_price: float | None = None
    valid_until: date | None = None
    link: str | None = None
    note: str = ""
    covered_by_pantry: bool = False
    price_unit: str | None = None  # enheden for ``unit_price``: "kg" | "l" | "stk"

    @property
    def pack_price(self) -> float | None:
        """Prisen for én pakke eller ét stykke af varen."""
        if self.price is None:
            return None
        if self.packages:
            return round(self.price / self.packages, 2)
        if self.price_unit == "stk" and self.unit_price is not None:
            return self.unit_price
        return None

    def price_text(self, language: str = "da") -> str:
        """Stykprisen, som den står i butikken, fx "12,00 kr. pr. stk · køb 2 · 24,00 kr./kg".

        Varer i løs vægt har ingen stykpris, så der står kilo- eller literprisen."""
        parts: list[str] = []
        each = self.pack_price
        if each is not None:
            parts.append(msg(language, "price_each", price=_money(each, language)))
            if self.packages and self.packages > 1:
                parts.append(msg(language, "price_buy", n=self.packages))
        if self.unit_price is not None and self.price_unit in ("kg", "l"):
            parts.append(
                msg(
                    language,
                    "price_per",
                    price=_money(self.unit_price, language),
                    unit=self.price_unit,
                )
            )
        return " · ".join(parts)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "amount": self.amount,
            "unit": self.unit,
            "display": self.display,
            "label": self.label,
            "aisle": self.aisle,
            "on_offer": self.on_offer,
            "business_id": self.business_id,
            "store": self.store,
            "price": self.price,
            "packages": self.packages,
            "offer_id": self.offer_id,
            "offer_name": self.offer_name,
            "unit_price": self.unit_price,
            "valid_until": self.valid_until.isoformat() if self.valid_until else None,
            "link": self.link,
            "note": self.note,
            "covered_by_pantry": self.covered_by_pantry,
            "price_unit": self.price_unit,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ShoppingItem:
        valid = data.get("valid_until")
        return cls(
            name=data["name"],
            amount=data.get("amount"),
            unit=data.get("unit"),
            display=data.get("display", data["name"]),
            label=data.get("label", ""),
            aisle=data.get("aisle") or classify(data["name"]),
            # Ældre lister har ikke feltet: et tilbud med slutdato er en avisvare.
            on_offer=bool(data.get("on_offer", valid is not None)),
            business_id=data.get("business_id"),
            store=data.get("store"),
            price=data.get("price"),
            packages=data.get("packages"),
            offer_id=data.get("offer_id"),
            offer_name=data.get("offer_name"),
            unit_price=data.get("unit_price"),
            valid_until=date.fromisoformat(valid) if valid else None,
            link=data.get("link"),
            note=data.get("note", ""),
            covered_by_pantry=bool(data.get("covered_by_pantry", False)),
            price_unit=data.get("price_unit"),
        )


@dataclass(slots=True)
class ShoppingList:
    items: list[ShoppingItem] = field(default_factory=list)

    @property
    def to_buy(self) -> list[ShoppingItem]:
        return [i for i in self.items if not i.covered_by_pantry]

    @property
    def estimated_total(self) -> float:
        return round(sum(i.price for i in self.to_buy if i.price is not None), 2)

    @property
    def unpriced(self) -> int:
        return sum(1 for i in self.to_buy if i.price is None)

    @property
    def guessed_total(self) -> float:
        """Skøn for varerne uden pris (se ``typical_price``)."""
        return round(sum(typical_price(i) for i in self.to_buy if i.price is None), 2)

    @property
    def total_with_guess(self) -> float:
        """Kendte priser plus skønnet for resten: det samme tal, som dagenes priser summer til."""
        return round(self.estimated_total + self.guessed_total, 2)

    def by_store(self, none_label: str = "Uden tilbud") -> dict[str, list[ShoppingItem]]:
        groups: dict[str, list[ShoppingItem]] = {}
        for item in self.to_buy:
            groups.setdefault(item.store or none_label, []).append(item)
        return groups

    def assign_store(self, business_id: str | None, name: str | None) -> ShoppingList:
        """Giv varer uden tilbud en butik, så hver vare hører til én indkøbsliste."""
        if not name:
            return self
        return ShoppingList(
            [
                i
                if i.covered_by_pantry or i.store
                else replace(i, store=name, business_id=business_id)
                for i in self.items
            ]
        )

    def store_totals(self, none_label: str = "Uden tilbud") -> dict[str, float]:
        return {
            store: round(sum(i.price for i in items if i.price is not None), 2)
            for store, items in self.by_store(none_label).items()
        }

    def to_list(self) -> list[dict[str, Any]]:
        return [i.to_dict() for i in self.items]

    @classmethod
    def from_list(cls, data: list[dict[str, Any]] | None) -> ShoppingList:
        return cls([ShoppingItem.from_dict(d) for d in data or []])


def aggregate_needs(
    dishes: list[Dish],
    household_units: float,
    *,
    staples: tuple[str, ...] | list[str] = DEFAULT_STAPLES,
    units: Mapping[str, float] | None = None,
) -> list[Need]:
    """Læg ingredienser fra alle retter sammen. Mængderne i opskrifterne gælder
    ``dish.base_servings`` voksenportioner og skaleres til husstanden.

    Varerne lægges sammen på det danske navn, så "potatoes" og "new potatoes" fra to retter
    kun bliver samlet, hvis AI'en har givet dem samme danske navn."""
    totals: dict[tuple[str, str | None], float] = {}
    names: dict[tuple[str, str | None], tuple[str, str]] = {}
    small: dict[str, tuple[str, str]] = {}

    for dish in dishes:
        # ``units`` har voksenportioner for de dage, hvor der er gæster, eller nogen ikke er med.
        eaters = units.get(dish.name, household_units) if units else household_units
        factor = eaters / dish.base_servings
        for ingredient in dish.ingredients:
            match = ingredient.match_name
            if is_staple(match, staples):
                continue
            key_name = normalise_name(match)
            label = ingredient.name if ingredient.name_da else ""
            if ingredient.unit in SMALL_UNITS:
                small.setdefault(key_name, (match, label))
                continue
            base = to_base(ingredient.amount * factor, ingredient.unit)
            if base is None:
                small.setdefault(key_name, (match, label))
                continue
            key = (key_name, base.unit)
            totals[key] = totals.get(key, 0.0) + base.value
            names.setdefault(key, (match, label))

    _merge_units(totals, names)
    needs = [
        Need(names[key][0], round(_buy(value, key[1]), 4), key[1], names[key][1])
        for key, value in totals.items()
        if value > 0
    ]
    for key, value in totals.items():
        if value <= 0:  # fx "0 stk citron" til citronsaft: varen skal med, men uden mængde
            small.setdefault(key[0], names[key])
    bought = {normalise_name(n.name) for n in needs}
    needs.extend(
        Need(name, None, None, label) for key, (name, label) in small.items() if key not in bought
    )
    return sorted(needs, key=lambda n: collapse(n.name))


def _buy(value: float, unit: str | None) -> float:
    return shopping_amount(value, unit) if unit else value


def piece_weight(name: str) -> float | None:
    """Ca. vægt i kg for ét stk af en vare, fx et løg. Kigger også efter sidste ord ("røde løg")."""
    key = normalise_name(name)
    if key in AVG_PIECE_KG:
        return AVG_PIECE_KG[key]
    for word in reversed(key.split()):
        if word in AVG_PIECE_KG:
            return AVG_PIECE_KG[word]
    return None


def _merge_units(
    totals: dict[tuple[str, str | None], float],
    names: dict[tuple[str, str | None], tuple[str, str]],
) -> None:
    """Saml den samme vare, når retterne har skrevet den med forskellige enheder.

    "520 g broccoli" fra én ret og "3 stk broccoli" fra en anden bliver til én vare, så den kun
    står ét sted på listen (og i én butik). Der regnes om til den enhed, der fylder mest."""
    for name in {n for n, _ in totals}:
        if (name, "kg") not in totals or (name, "stk") not in totals:
            continue
        weight = piece_weight(name)
        if not weight:
            continue
        kg, pieces = totals[(name, "kg")], totals[(name, "stk")]
        if pieces * weight >= kg:
            totals[(name, "stk")] = pieces + kg / weight
            del totals[(name, "kg")]
            names.pop((name, "kg"), None)
        else:
            totals[(name, "kg")] = kg + pieces * weight
            del totals[(name, "stk")]
            names.pop((name, "stk"), None)


def subtract_pantry(
    needs: list[Need], pantry: Pantry, language: str = "da"
) -> list[tuple[Need, Need | None, str]]:
    """Træk lageret fra. Returnerer (oprindeligt behov, rest eller None, note)."""
    result: list[tuple[Need, Need | None, str]] = []
    for need in needs:
        item = pantry.find(need.name) or (pantry.find(need.label) if need.label else None)
        if item is None:
            result.append((need, need, ""))
            continue
        have = item.base_amount()
        if need.amount is None or have is None:
            # Lageret siger kun, at man har noget; vi tror på det.
            result.append((need, None, msg(language, "on_hand")))
        elif have.unit != need.unit:
            result.append((need, need, msg(language, "pantry_other_unit")))
        elif have.value >= need.amount:
            result.append((need, None, msg(language, "covered_by_pantry")))
        else:
            rest = Need(need.name, round(need.amount - have.value, 4), need.unit, need.label)
            amount = format_amount(have.value, have.unit, language)
            result.append((need, rest, msg(language, "pantry_partial", amount=amount)))
    return result


def _amount_in_offer_unit(need: Need, offer: PricedOffer) -> float | None:
    if need.amount is None or need.unit is None or offer.unit is None:
        return None
    if need.unit == offer.unit:
        return need.amount
    weight = piece_weight(need.name)
    if weight and need.unit == "stk" and offer.unit == "kg":
        return need.amount * weight
    if weight and need.unit == "kg" and offer.unit == "stk":
        # Opskriften siger gram, men butikken sælger stykvis: køb hele stykker.
        return shopping_amount(need.amount / weight, "stk")
    return None


def _cost(need: Need, offer: PricedOffer) -> tuple[float, int | None] | None:
    amount = _amount_in_offer_unit(need, offer)
    if amount is None or offer.unit_price is None:
        return None
    if offer.package_amount and offer.price is not None:
        packages = max(1, math.ceil(amount / offer.package_amount - 1e-9))
        return packages * offer.price, packages
    return amount * offer.unit_price, None


def choose_offer(
    need: Need,
    candidates: list[PricedOffer],
    *,
    prefer: frozenset[str] = frozenset(),
) -> tuple[PricedOffer, float, int | None] | None:
    """Vælg tilbuddet, der er billigst for den mængde, vi faktisk skal bruge.

    Har brugeren faste butikker (``prefer``, kæde-id'er), vinder deres bedste tilbud, hvis det
    højst er ``FAVORITE_MARGIN`` dyrere end det billigste.
    """
    best: tuple[PricedOffer, float, int | None] | None = None
    best_preferred: tuple[PricedOffer, float, int | None] | None = None
    for offer in candidates:
        if not offer.rankable:
            continue
        cost = _cost(need, offer)
        if cost is None:
            continue
        total, packages = cost
        entry = (offer, total, packages)
        if best is None or (total, offer.unit_price or 0) < (best[1], best[0].unit_price or 0):
            best = entry
        if offer.offer.business_id in prefer and (
            best_preferred is None
            or (total, offer.unit_price or 0)
            < (best_preferred[1], best_preferred[0].unit_price or 0)
        ):
            best_preferred = entry
    if (
        best is not None
        and best_preferred is not None
        and best_preferred is not best
        and best_preferred[1] <= best[1] * (1 + FAVORITE_MARGIN) + 1e-9
    ):
        return best_preferred
    return best


def _display(need: Need, language: str = "da") -> str:
    """Teksten på listen. På engelsk står det danske navn i parentes, så man kan finde varen."""
    name = f"{need.label} ({need.name})" if need.label else need.name
    if need.amount is None or need.unit is None:
        return name
    return f"{format_amount(need.amount, need.unit, language)} {name}"


def _priced_item(
    rest: Need,
    note: str,
    choice: tuple[PricedOffer, float, int | None],
    *,
    favorite: bool = False,
    language: str = "da",
) -> ShoppingItem:
    offer, total, packages = choice
    notes = [note] if note else []
    if offer.uses_app_price:
        notes.append(msg(language, "needs_app"))
    if favorite:
        notes.append(msg(language, "favorite_pick", store=offer.offer.business_name))
    return ShoppingItem(
        name=rest.name,
        amount=rest.amount,
        unit=rest.unit,
        display=_display(rest, language),
        label=rest.label,
        aisle=classify(rest.name),
        on_offer=offer.offer.source == "publication",
        business_id=offer.offer.business_id,
        store=offer.offer.business_name,
        price=round(total, 2),
        packages=packages,
        offer_id=offer.offer.id,
        offer_name=offer.offer.name,
        unit_price=offer.unit_price,
        valid_until=offer.offer.valid_until,
        link=offer.offer.link,
        note="; ".join(notes),
        price_unit=offer.unit,
    )


def _guarantee_favorites(
    items: list[ShoppingItem],
    slots: dict[int, tuple[Need, str, list[PricedOffer]]],
    prefer: frozenset[str],
    minimum: int,
    language: str = "da",
) -> None:
    """Sørg for mindst ``minimum`` varer fra hver fast butik, hvis den har tilbud, der passer.

    De varer flyttes, hvor det koster mindst ekstra at købe dem i den faste butik.
    """
    for favorite in sorted(prefer):
        have = sum(1 for item in items if item.business_id == favorite)
        while have < minimum:
            best: tuple[float, int, tuple[PricedOffer, float, int | None]] | None = None
            for index, (rest, _note, candidates) in slots.items():
                current = items[index]
                if current.business_id in prefer:
                    continue
                choice = choose_offer(
                    rest, [c for c in candidates if c.offer.business_id == favorite]
                )
                if choice is None:
                    continue
                extra = choice[1] - (current.price or 0.0)
                if best is None or extra < best[0]:
                    best = (extra, index, choice)
            if best is None:
                break
            _, index, choice = best
            rest, note, _ = slots[index]
            items[index] = _priced_item(rest, note, choice, favorite=True, language=language)
            have += 1


def _drop_small_stores(
    items: list[ShoppingItem],
    slots: dict[int, tuple[Need, str, list[PricedOffer]]],
    prefer: frozenset[str],
    minimum: int,
    language: str = "da",
) -> None:
    """Drop en ekstra butik, hvis der kun skal købes få ting dér.

    Med faste butikker er det ikke turen værd at køre i Lidl for én vare på tilbud. Varerne
    flyttes til den faste butik med det bedste tilbud på varen, eller købes uden tilbud i
    hovedbutikken (se ``ShoppingList.assign_store``)."""
    counts: dict[str, int] = {}
    for item in items:
        if item.business_id and not item.covered_by_pantry:
            counts[item.business_id] = counts.get(item.business_id, 0) + 1
    small = {b for b, n in counts.items() if b not in prefer and n < minimum}
    if not small:
        return
    for index, (rest, note, candidates) in slots.items():
        if items[index].business_id not in small:
            continue
        own = [c for c in candidates if c.offer.business_id in prefer]
        choice = choose_offer(rest, own)
        if choice is not None:
            items[index] = _priced_item(rest, note, choice, language=language)
            continue
        items[index] = ShoppingItem(
            name=rest.name,
            amount=rest.amount,
            unit=rest.unit,
            display=_display(rest, language),
            label=rest.label,
            aisle=classify(rest.name),
            note=note or msg(language, "no_offer"),
        )


def build_shopping_list(
    dishes: list[Dish],
    household_units: float,
    pantry: Pantry,
    offers: dict[str, list[PricedOffer]],
    *,
    staples: tuple[str, ...] | list[str] = DEFAULT_STAPLES,
    prefer: frozenset[str] = frozenset(),
    guarantee: int = 0,
    language: str = "da",
    units: Mapping[str, float] | None = None,
    min_extra: int = 0,
) -> ShoppingList:
    """Byg hele indkøbslisten. ``offers`` er nøglet på ingrediensens normaliserede navn.

    ``prefer`` er id'erne på brugerens faste butikker, se ``choose_offer``. Med ``guarantee``
    købes mindst så mange varer i hver fast butik, hvis den har tilbud, der passer, også selvom
    det bliver lidt dyrere. Med ``min_extra`` droppes en butik, der ikke er fast, hvis der skal
    købes færre end så mange varer dér."""
    needs = aggregate_needs(dishes, household_units, staples=staples, units=units)
    items: list[ShoppingItem] = []
    slots: dict[int, tuple[Need, str, list[PricedOffer]]] = {}

    for original, rest, note in subtract_pantry(needs, pantry, language):
        if rest is None:
            items.append(
                ShoppingItem(
                    name=original.name,
                    amount=original.amount,
                    unit=original.unit,
                    display=_display(original, language),
                    label=original.label,
                    aisle=classify(original.name),
                    note=note,
                    covered_by_pantry=True,
                )
            )
            continue

        candidates = offers.get(normalise_name(rest.name), [])
        choice = choose_offer(rest, candidates, prefer=prefer)
        if choice is None:
            reason = note or msg(language, "no_offer" if not candidates else "not_comparable")
            items.append(
                ShoppingItem(
                    name=rest.name,
                    amount=rest.amount,
                    unit=rest.unit,
                    display=_display(rest, language),
                    label=rest.label,
                    aisle=classify(rest.name),
                    note=reason,
                )
            )
            continue

        slots[len(items)] = (rest, note, candidates)
        items.append(_priced_item(rest, note, choice, language=language))

    if prefer and guarantee > 0:
        _guarantee_favorites(items, slots, prefer, guarantee, language)
    if prefer and min_extra > 0:
        _drop_small_stores(items, slots, prefer, min_extra, language)

    items.sort(key=lambda i: (i.covered_by_pantry, (i.store or "~").casefold(), collapse(i.name)))
    return ShoppingList(items)
