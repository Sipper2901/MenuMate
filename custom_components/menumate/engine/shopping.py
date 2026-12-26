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
from .packs import MEAT_PACKS_KG, MIN_REST, pack_plan
from .pantry import Pantry, PantryItem, in_unit
from .pricebook import (  # noqa: F401 (piece_weight og AVG_PIECE_KG bruges også udefra)
    AVG_PIECE_KG,
    DEFAULT_BOOK,
    TYPICAL_OTHER,
    TYPICAL_PRICE,
    PriceBook,
    piece_weight,
    typical_for_aisle,
)
from .pricecheck import CHEAPER_ELSEWHERE, cheaper_regular, confidence
from .rema import ID_PREFIX
from .stores import FAVORITE_MARGIN


def typical_price(item_or_aisle: ShoppingItem | str) -> float:
    """Skønnet pris for en vare uden tilbud: varens eget skøn (se ``pricebook``), ellers et fast
    beløb ud fra afdelingen."""
    if isinstance(item_or_aisle, str):
        return typical_for_aisle(item_or_aisle)
    if item_or_aisle.guess is not None:
        return item_or_aisle.guess
    return typical_for_aisle(item_or_aisle.aisle)


_SHORT_DAYS = {
    "da": ("man.", "tir.", "ons.", "tor.", "fre.", "lør.", "søn."),
    "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
}


def offer_end_text(
    until: date | None, today: date | None, language: str = "da", *, short: bool = False
) -> str:
    """Hvornår et tilbud slutter, fx "tilbud til og med tor. 24.12" eller "tilbuddet slutter i
    morgen". Tom tekst, hvis der ikke er en slutdato."""
    if until is None:
        return ""
    day = f"{_SHORT_DAYS.get(language, _SHORT_DAYS['da'])[until.weekday()]} {until:%d.%m}"
    if today is not None:
        if until < today:
            return msg(language, "offer_ended", date=day)
        if until == today:
            return msg(language, "offer_today")
        if (until - today).days == 1:
            return msg(language, "offer_tomorrow")
    return msg(language, "offer_short" if short else "offer_until", date=day)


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
    # Skønnet normalpris for en vare uden fundet pris, og hvor skønnet kommer fra:
    # "memory" (set før), "reference" (tabel), "aisle" (afdeling) eller "typical" (fast beløb).
    guess: float | None = None
    guess_source: str = ""
    # Det, der faktisk købes, i ``unit`` (hele pakker/bakker). None = det samme som ``amount``.
    bought_amount: float | None = None
    # Hvor sikker prisen er: "both", "conflict", "store", "leaflet" eller "estimate"
    check: str = ""
    alerts: tuple[str, ...] = ()  # fx "12 kr. billigere i Netto"

    @property
    def leftover(self) -> float:
        """Hvad der er tilovers af pakken, når menuen har brugt sit (kommer på lageret)."""
        if self.bought_amount is None or self.amount is None or self.unit is None:
            return 0.0
        rest = round(self.bought_amount - self.amount, 4)
        return rest if rest >= MIN_REST.get(self.unit, 0.0) else 0.0

    @property
    def offer_ends(self) -> date | None:
        """Sidste dag med tilbudsprisen. Kun for avisvarer: butikkens faste priser har også en
        slutdato fra kilden, men den siger ikke noget om, hvornår prisen stiger."""
        return self.valid_until if self.on_offer else None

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
        if self.offer_id and self.offer_id.startswith(ID_PREFIX):
            # Prisen er fra REMA selv: vis hvilken vare det er, så den kan findes og tjekkes.
            parts.append(msg(language, "rema_item", name=self.offer_name or self.name))
        elif self.offer_id and self.offer_id.startswith("salling-"):
            parts.append(
                msg(
                    language,
                    "shelf_item",
                    store=self.store or "Salling",
                    name=self.offer_name or self.name,
                )
            )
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
            "guess": self.guess,
            "guess_source": self.guess_source,
            "bought_amount": self.bought_amount,
            "check": self.check,
            "alerts": list(self.alerts),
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
            guess=data.get("guess"),
            guess_source=str(data.get("guess_source") or ""),
            bought_amount=data.get("bought_amount"),
            check=str(data.get("check") or ""),
            alerts=tuple(str(a) for a in data.get("alerts") or ()),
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

    def store_totals(
        self, none_label: str = "Uden tilbud", *, with_guess: bool = False
    ) -> dict[str, float]:
        """Pris pr. butik. Med ``with_guess`` tæller varer uden pris med deres skøn, så butikkerne
        tilsammen giver ``total_with_guess``."""
        return {
            store: round(
                sum(
                    i.price if i.price is not None else (typical_price(i) if with_guess else 0.0)
                    for i in items
                ),
                2,
            )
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
    found = [pantry.find(n.name) or (pantry.find(n.label) if n.label else None) for n in needs]

    def exact(index: int) -> bool:
        item = found[index]
        return item is not None and normalise_name(item.name) == normalise_name(needs[index].name)

    # Det samme på lageret kan kun bruges én gang. Den vare, der hedder det samme, får det først.
    left: dict[str, float] = {}
    result: dict[int, tuple[Need, Need | None, str]] = {}
    for index in sorted(range(len(needs)), key=lambda i: not exact(i)):
        result[index] = _take(needs[index], found[index], left, language)
    return [result[i] for i in range(len(needs))]


def _take(
    need: Need, item: PantryItem | None, left: dict[str, float], language: str
) -> tuple[Need, Need | None, str]:
    """Hvad der mangler af ``need``, når ``item`` er brugt. ``left`` er, hvad der er tilbage."""
    if item is None:
        return need, need, ""
    item = item.in_part(need.unit)  # "200 g + 1 pose": den mængde, der passer til opskriften
    have = item.base_amount()
    if need.amount is None or need.unit is None or have is None:
        # Lageret siger kun, at man har noget; vi tror på det.
        return need, None, msg(language, "on_hand")
    key = f"{normalise_name(item.name)}|{have.unit}"
    stock = left.get(key, have.value)
    usable = in_unit(need.name, stock, have.unit, need.unit)
    if usable is None:
        return need, need, msg(language, "pantry_other_unit")
    if usable <= 0:
        return need, need, ""
    if usable >= need.amount:
        left[key] = stock * (1 - need.amount / usable)
        return need, None, msg(language, "covered_by_pantry")
    left[key] = 0.0
    missing = shopping_amount(need.amount - usable, need.unit)
    amount = format_amount(stock, have.unit, language)
    rest = Need(need.name, round(missing, 4), need.unit, need.label)
    return need, rest, msg(language, "pantry_partial", amount=amount)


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
    bought = _offer_bought(rest, offer, packages)
    display = _buy_display(rest, offer, packages, language)
    if display != _display(rest, language) and rest.amount is not None and rest.unit:
        # Listen viser det, der købes; noten siger, hvad menuen bruger.
        notes.append(
            msg(language, "menu_uses", amount=format_amount(rest.amount, rest.unit, language))
        )
    if bought is not None and rest.amount is not None and rest.unit:
        rest_text = _rest_note(bought - rest.amount, rest.unit, language)
        if rest_text:
            notes.append(rest_text)
    if offer.uses_app_price:
        notes.append(msg(language, "needs_app"))
    if favorite:
        notes.append(msg(language, "favorite_pick", store=offer.offer.business_name))
    return ShoppingItem(
        name=rest.name,
        amount=rest.amount,
        unit=rest.unit,
        display=display,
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
        bought_amount=bought,
    )


def _buy_display(rest: Need, offer: PricedOffer, packages: int | None, language: str = "da") -> str:
    """Det, der skal i kurven: "2 × 400 g hakket oksekød", "5 stk broccoli" eller "1 × 1 kg ..."

    Uden hele pakker (løs vægt) er det den mængde, menuen bruger."""
    name = f"{rest.label} ({rest.name})" if rest.label else rest.name
    size, unit = offer.package_amount, offer.unit
    if not packages or not size or unit is None:
        return _display(rest, language)
    if unit == "stk" and abs(size - 1) < 1e-9:
        return f"{format_amount(packages, 'stk', language)} {name}"
    return f"{packages} × {format_amount(size, unit, language)} {name}"


def _offer_bought(rest: Need, offer: PricedOffer, packages: int | None) -> float | None:
    """Hvor meget der købes med tilbuddet, i behovets enhed, når det er hele pakker."""
    if not packages or not offer.package_amount or rest.amount is None:
        return None
    if offer.unit != rest.unit:
        return None
    bought = round(packages * offer.package_amount, 4)
    return bought if bought > rest.amount else None


def _packs_text(packs: tuple[float, ...], unit: str, language: str) -> str:
    """ "2 × 450 g" eller "800 g + 450 g": det, der skal i kurven."""
    sizes = sorted(packs, reverse=True)
    if len(set(sizes)) == 1:
        one = format_amount(sizes[0], unit, language)
        return one if len(sizes) == 1 else f"{len(sizes)} × {one}"
    return " + ".join(format_amount(p, unit, language) for p in sizes)


def _rest_note(rest: float, unit: str, language: str) -> str:
    if rest < MIN_REST.get(unit, 0.0):
        return ""
    return msg(language, "pack_rest", amount=format_amount(rest, unit, language))


def _unpriced_item(
    rest: Need,
    note: str,
    prices: PriceBook,
    language: str = "da",
    packs: tuple[float, ...] = MEAT_PACKS_KG,
) -> ShoppingItem:
    """En vare uden fundet pris, med et skøn over normalprisen.

    Varen købes i hele pakker (kød i bakker på 450, 700 eller 800 g), så skønnet er for det, der
    faktisk købes, og resten noteres, så den kan komme på lageret."""
    aisle = classify(rest.name)
    plan = pack_plan(rest.name, rest.amount, rest.unit, packs)
    bought = None
    notes = [note] if note else []
    shown_text = ""
    if plan is not None and rest.amount is not None and rest.unit:
        left = plan.rest(rest.amount)
        if left > 0:
            bought = plan.total
            sizes = _packs_text(plan.packs, plan.unit, language)
            name = f"{rest.label} ({rest.name})" if rest.label else rest.name
            shown_text = f"{sizes} {name}"
            notes.append(
                msg(
                    language,
                    "pack_buy",
                    packs=sizes,
                    need=format_amount(rest.amount, rest.unit, language),
                    rest=format_amount(left, rest.unit, language),
                )
            )
    estimate = prices.estimate(rest.name, bought or rest.amount, rest.unit, aisle)
    return ShoppingItem(
        name=rest.name,
        amount=rest.amount,
        unit=rest.unit,
        display=shown_text or _display(rest, language),
        label=rest.label,
        aisle=aisle,
        note="; ".join(notes),
        guess=estimate.price,
        guess_source=estimate.source,
        bought_amount=bought,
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
    prices: PriceBook = DEFAULT_BOOK,
    packs: tuple[float, ...] = MEAT_PACKS_KG,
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
        items[index] = _unpriced_item(
            rest, note or msg(language, "no_offer"), prices, language, packs
        )


def _check_prices(
    items: list[ShoppingItem],
    slots: dict[int, tuple[Need, str, list[PricedOffer]]],
    language: str,
) -> None:
    """Skriv på hver vare, hvor sikker prisen er, og om der er noget billigere."""
    for index, item in enumerate(items):
        if item.covered_by_pantry:
            continue
        rest, _, candidates = slots.get(index, (None, "", []))
        chosen = next((c for c in candidates if c.offer.id == item.offer_id), None)
        alerts: list[str] = []
        if chosen is None:
            check = "estimate"
        else:
            check = confidence(chosen, (ID_PREFIX, "salling-"))
            if check == "conflict" and chosen.leaflet_price is not None:
                alerts.append(
                    msg(
                        language,
                        "check_conflict",
                        leaflet=_money(chosen.leaflet_price, language),
                        store=chosen.offer.business_name,
                        price=_money(chosen.price or 0, language),
                    )
                )
            regular = cheaper_regular(chosen, candidates)
            if regular is not None and regular.unit:
                alerts.append(
                    msg(
                        language,
                        "check_fake",
                        name=regular.offer.name,
                        store=regular.offer.business_name,
                        price=_money(regular.unit_price or 0, language),
                        unit=regular.unit,
                    )
                )
        if rest is not None:
            now = item.price if item.price is not None else item.guess
            elsewhere = choose_offer(
                rest, [c for c in candidates if c.offer.business_id != item.business_id]
            )
            if elsewhere is not None and now is not None:
                saved = now - elsewhere[1]
                if saved >= CHEAPER_ELSEWHERE:
                    alerts.append(
                        msg(
                            language,
                            "check_elsewhere",
                            amount=round(saved),
                            store=elsewhere[0].offer.business_name,
                        )
                    )
        items[index] = replace(item, check=check, alerts=tuple(alerts))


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
    prices: PriceBook | None = None,
    packs: tuple[float, ...] = MEAT_PACKS_KG,
) -> ShoppingList:
    """Byg hele indkøbslisten. ``offers`` er nøglet på ingrediensens normaliserede navn.

    ``prefer`` er id'erne på brugerens faste butikker, se ``choose_offer``. Med ``guarantee``
    købes mindst så mange varer i hver fast butik, hvis den har tilbud, der passer, også selvom
    det bliver lidt dyrere. Med ``min_extra`` droppes en butik, der ikke er fast, hvis der skal
    købes færre end så mange varer dér. Varer uden pris får et skøn fra ``prices`` (se
    ``pricebook``)."""
    prices = prices or DEFAULT_BOOK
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
            items.append(_unpriced_item(rest, reason, prices, language, packs))
            continue

        slots[len(items)] = (rest, note, candidates)
        items.append(_priced_item(rest, note, choice, language=language))

    if prefer and guarantee > 0:
        _guarantee_favorites(items, slots, prefer, guarantee, language)
    if prefer and min_extra > 0:
        _drop_small_stores(items, slots, prefer, min_extra, language, prices, packs)

    _check_prices(items, slots, language)
    items.sort(key=lambda i: (i.covered_by_pantry, (i.store or "~").casefold(), collapse(i.name)))
    return ShoppingList(items)
