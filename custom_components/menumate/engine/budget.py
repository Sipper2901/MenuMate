"""Økonomi: hvad maden har kostet, og hvor meget der er tilbage af budgettet.

Tre slags tal:

- **Køb (skøn):** når en vare fra menuen krydses af på indkøbslisten, huskes dens pris (tilbuddets
  pris eller skønnet normalpris). Fjernes krydset, fjernes købet igen.
- **Kvitteringer (faktisk):** det beløb, I rent faktisk betalte for en tur, skrevet ind i kortet
  eller med en handling. En kvittering dækker også det, der ikke står på menuen (morgenmad,
  toiletpapir …).
- **Måltider:** hvad en ret kostede, når den er lavet, ud fra alt det, den brugte (også det, der
  kom fra lageret).

En kvittering afløser skønnet for de varer, den dækker (se ``Ledger.covered``). Afkrydsede varer
uden en kvittering tæller med deres pris, så tallet er et skøn, indtil kvitteringen er skrevet ind.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from .ai_output import Dish
from .ingredients import DEFAULT_STAPLES, SMALL_UNITS, is_staple, normalise_name, to_base
from .pricebook import PriceBook, convert_amount
from .purchases import Bought
from .shopping import ShoppingItem, ShoppingList
from .stores import same_store

KEEP_DAYS = 400  # så længe gemmes køb, kvitteringer og måltider
SAME_TRIP_DAYS = 3  # så tæt på hinanden hører et kryds og en bon fra samme butik sammen
MAX_AMOUNT = 100_000.0  # et beløb over dette er en tastefejl


def _date(value: Any) -> date | None:
    try:
        return date.fromisoformat(str(value)) if value else None
    except (TypeError, ValueError):
        return None


def _money(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    if number != number or number < 0:  # NaN eller negativ
        return 0.0
    return round(min(number, MAX_AMOUNT), 2)


def _qty(value: Any) -> float | None:
    """Mængden i kg, l eller stk. 125 g må ikke blive til 120 g, når den gemmes."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return round(number, 4) if 0 < number <= MAX_AMOUNT else None


def week_key(day: date) -> str:
    year, week, _ = day.isocalendar()
    return f"{year}-W{week:02d}"


def month_key(day: date) -> str:
    return f"{day.year}-{day.month:02d}"


def month_bounds(day: date) -> tuple[date, date]:
    """Første og sidste dag i måneden."""
    first = day.replace(day=1)
    nxt = (first + timedelta(days=32)).replace(day=1)
    return first, nxt - timedelta(days=1)


@dataclass(slots=True)
class Purchase:
    """En vare fra menuen, der er krydset af som købt."""

    id: str  # menuens id + varens nøgle, så samme vare ikke tælles to gange
    day: date
    name: str
    amount: float
    store: str = ""
    estimated: bool = False  # True: skønnet normalpris; False: pris fra avis eller butik
    product: str = ""  # varens navn uden mængde, til oversigten over købte varer
    qty: float | None = None
    unit: str | None = None
    receipt: str = ""  # kvitteringen, varen er fundet på
    stored: bool = False  # kom på lageret, da den blev krydset af
    used: bool = False  # I har sagt, at den er brugt, selv om ingen ret brugte den
    kept: bool = False  # I har sagt, at skønnet skal blive, selv om der ingen kvittering er
    saved: float = 0.0  # kr. sparet på et tilbud i forhold til normalprisen

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "day": self.day.isoformat(),
            "name": self.name,
            "amount": self.amount,
            "store": self.store,
            "estimated": self.estimated,
            "product": self.product,
            "qty": self.qty,
            "unit": self.unit,
            "receipt": self.receipt,
            "stored": self.stored,
            "used": self.used,
            "kept": self.kept,
            "saved": self.saved,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Purchase | None:
        day = _date(data.get("day"))
        if day is None or not data.get("id"):
            return None
        return cls(
            id=str(data["id"]),
            day=day,
            name=str(data.get("name") or ""),
            amount=_money(data.get("amount")),
            store=str(data.get("store") or ""),
            estimated=bool(data.get("estimated", False)),
            product=str(data.get("product") or ""),
            qty=_qty(data.get("qty")),
            unit=str(data["unit"]) if data.get("unit") else None,
            receipt=str(data.get("receipt") or ""),
            stored=bool(data.get("stored", False)),
            used=bool(data.get("used", False)),
            kept=bool(data.get("kept", False)),
            saved=_money(data.get("saved")),
        )


@dataclass(slots=True)
class Receipt:
    """Det, en indkøbstur faktisk kostede."""

    id: str
    day: date
    amount: float
    store: str = ""
    note: str = ""
    no_date: bool = False  # datoen kunne ikke læses; ``day`` er dagen, den blev gemt
    lines: list[Bought] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)  # advarsler, I har sagt er i orden

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "day": self.day.isoformat(),
            "amount": self.amount,
            "store": self.store,
            "note": self.note,
            "no_date": self.no_date,
            "lines": [x.to_dict() for x in self.lines],
            "kept": self.kept,
        }

    def summary(self) -> dict[str, Any]:
        """Til kortet: uden linjerne, som hentes for sig."""
        data = {k: v for k, v in self.to_dict().items() if k not in ("lines", "kept")}
        unknown = sum(1 for x in self.lines if not x.name)
        return {**data, "items": len(self.lines), "unknown": unknown}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Receipt | None:
        day = _date(data.get("day"))
        if day is None:
            return None
        return cls(
            id=str(data.get("id") or uuid.uuid4().hex[:12]),
            day=day,
            amount=_money(data.get("amount")),
            store=str(data.get("store") or ""),
            note=str(data.get("note") or ""),
            no_date=bool(data.get("no_date", False)),
            lines=[
                x
                for raw in data.get("lines") or []
                if isinstance(raw, dict) and (x := Bought.from_dict(raw)) is not None
            ],
            kept=[str(x) for x in data.get("kept") or []],
        )


@dataclass(slots=True)
class MealCost:
    """Hvad en ret kostede, da den blev lavet."""

    day: date
    dish: str
    cost: float
    portions: float  # voksenportioner, den blev lavet til
    estimated_share: float = 0.0  # hvor stor en del af prisen, der er skøn (0-1)

    @property
    def per_portion(self) -> float:
        return round(self.cost / self.portions, 2) if self.portions > 0 else self.cost

    def to_dict(self) -> dict[str, Any]:
        return {
            "day": self.day.isoformat(),
            "dish": self.dish,
            "cost": self.cost,
            "portions": self.portions,
            "estimated_share": self.estimated_share,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MealCost | None:
        day = _date(data.get("day"))
        if day is None:
            return None
        try:
            portions = max(0.0, float(data.get("portions") or 0.0))
            share = min(1.0, max(0.0, float(data.get("estimated_share") or 0.0)))
        except (TypeError, ValueError):
            portions, share = 0.0, 0.0
        return cls(
            day=day,
            dish=str(data.get("dish") or ""),
            cost=_money(data.get("cost")),
            portions=portions,
            estimated_share=share,
        )


@dataclass(slots=True)
class Ledger:
    purchases: dict[str, Purchase] = field(default_factory=dict)
    receipts: list[Receipt] = field(default_factory=list)
    meals: dict[str, MealCost] = field(default_factory=dict)  # dato -> måltid

    # --- køb -------------------------------------------------------------------

    def record_purchase(self, purchase: Purchase) -> bool:
        """Husk et køb. Samme vare fra samme menu tælles kun én gang."""
        if purchase.id in self.purchases or purchase.amount <= 0:
            return False
        self.purchases[purchase.id] = purchase
        return True

    def forget_purchase(self, purchase_id: str) -> bool:
        return self.purchases.pop(purchase_id, None) is not None

    # --- kvitteringer ------------------------------------------------------------

    def add_receipt(
        self, day: date, amount: float, store: str = "", note: str = "", *, no_date: bool = False
    ) -> Receipt:
        value = _money(amount)
        if value <= 0:
            raise ValueError("amount")
        receipt = Receipt(uuid.uuid4().hex[:12], day, value, store.strip(), note.strip(), no_date)
        self.receipts.append(receipt)
        self.receipts.sort(key=lambda r: r.day)
        return receipt

    def remove_receipt(self, receipt_id: str) -> bool:
        before = len(self.receipts)
        self.receipts = [r for r in self.receipts if r.id != receipt_id]
        for p in self.purchases.values():
            if p.receipt == receipt_id:
                p.receipt = ""
        return len(self.receipts) != before

    # --- måltider ----------------------------------------------------------------

    def record_meal(self, meal: MealCost) -> None:
        self.meals[meal.day.isoformat()] = meal

    def forget_meal(self, day: date) -> bool:
        return self.meals.pop(day.isoformat(), None) is not None

    def meal_on(self, day: date) -> MealCost | None:
        return self.meals.get(day.isoformat())

    # --- tal -----------------------------------------------------------------------

    def _in(self, items: Iterable[Any], first: date, last: date) -> list[Any]:
        return [i for i in items if first <= i.day <= last]

    def covered(self, purchases: Iterable[Purchase] | None = None) -> dict[str, str]:
        """Afkrydsede varer, en kvittering allerede dækker: køb -> kvittering.

        Enten er varen fundet på bonen, eller også er der en bon fra samme butik fra de samme
        dage. En bon uden butik (eller et køb uden) dækker sin uge. Alt andet tæller stadig med,
        så en kvittering fra én butik ikke sletter det, der er købt i en anden."""
        ids = {r.id for r in self.receipts}
        by_day: dict[date, list[Receipt]] = {}
        for r in self.receipts:
            by_day.setdefault(r.day, []).append(r)
        near = sorted(range(-6, 7), key=abs)  # en uge til hver side er nok, nærmeste dag først
        result: dict[str, str] = {}
        for p in self.purchases.values() if purchases is None else purchases:
            if p.receipt in ids:
                result[p.id] = p.receipt
                continue
            for apart in near:
                fits = next(
                    (
                        r.id
                        for r in by_day.get(p.day + timedelta(days=apart), ())
                        if (
                            abs(apart) <= SAME_TRIP_DAYS and same_store(r.store, p.store)
                            if r.store and p.store
                            else week_key(r.day) == week_key(p.day)
                        )
                    ),
                    None,
                )
                if fits is not None:
                    result[p.id] = fits
                    break
        return result

    def spent_between(self, first: date, last: date) -> tuple[float, float, float]:
        """(brugt i alt, heraf faktisk fra kvitteringer, heraf skøn fra afkrydsede varer).

        Afkrydsede varer, en kvittering dækker, tæller ikke med igen (se ``covered``)."""
        bought = self._in(self.purchases.values(), first, last)
        covered = self.covered(bought)
        actual = sum(r.amount for r in self._in(self.receipts, first, last))
        estimated = sum(p.amount for p in bought if p.id not in covered)
        return round(actual + estimated, 2), round(actual, 2), round(estimated, 2)

    def weeks(self, first: date, last: date) -> list[dict[str, Any]]:
        """Uge for uge i perioden: hvad der er brugt, og om det er faktisk eller skøn."""
        result: list[dict[str, Any]] = []
        start = first - timedelta(days=first.weekday())
        while start <= last:
            end = start + timedelta(days=6)
            lo, hi = max(start, first), min(end, last)
            total, actual, estimated = self.spent_between(lo, hi)
            meals = self._in(self.meals.values(), lo, hi)
            result.append(
                {
                    "week": week_key(start),
                    "from": lo.isoformat(),
                    "to": hi.isoformat(),
                    "spent": total,
                    "actual": actual,
                    "estimated": estimated,
                    "source": "both"
                    if actual > 0 and estimated > 0
                    else "actual"
                    if actual > 0
                    else "estimated"
                    if estimated
                    else "none",
                    "meals": len(meals),
                    "meal_cost": round(sum(m.cost for m in meals), 2),
                }
            )
            start = end + timedelta(days=1)
        return result

    def summary(self, today: date, budget: float = 0.0, planned: float = 0.0) -> dict[str, Any]:
        """Månedens tal til sensoren og kortet.

        ``planned`` er det, der står tilbage på indkøbslisten (ikke krydset af), så man kan se,
        hvor man lander, hvis resten købes."""
        first, last = month_bounds(today)
        total, actual, estimated = self.spent_between(first, last)
        week_first = today - timedelta(days=today.weekday())
        week_total, week_actual, week_estimated = self.spent_between(
            week_first, week_first + timedelta(days=6)
        )
        meals = sorted(self._in(self.meals.values(), first, last), key=lambda m: m.day)
        by_store: dict[str, float] = {}
        for r in self._in(self.receipts, first, last):
            name = r.store or ""
            by_store[name] = round(by_store.get(name, 0.0) + r.amount, 2)
        meal_total = round(sum(m.cost for m in meals), 2)
        portions = sum(m.portions for m in meals)
        days_left = (last - today).days + 1
        data: dict[str, Any] = {
            "month": month_key(today),
            "spent": total,
            "actual": actual,
            "estimated": estimated,
            "week_spent": week_total,
            "week_actual": week_actual,
            "week_estimated": week_estimated,
            "planned": round(planned, 2),
            "days_left": days_left,
            "weeks": self.weeks(first, last),
            "meals": [
                {
                    "day": m.day.isoformat(),
                    "dish": m.dish,
                    "cost": m.cost,
                    "per_portion": m.per_portion,
                    "estimated_share": m.estimated_share,
                }
                for m in meals
            ],
            "meal_total": meal_total,
            "meal_count": len(meals),
            "meal_per_portion": round(meal_total / portions, 2) if portions > 0 else None,
            "receipts": [
                r.summary()
                for r in sorted(self.receipts, key=lambda r: (r.no_date, r.day), reverse=True)
            ][:20],
            "budget": round(budget, 2) if budget > 0 else None,
            # Kvitteringer pr. butik i måneden ("" = uden butik), største først
            "receipts_by_store": dict(
                sorted(by_store.items(), key=lambda kv: (-kv[1], kv[0].casefold()))
            ),
        }
        if budget > 0:
            remaining = round(budget - total, 2)
            data["remaining"] = remaining
            data["per_day_left"] = round(remaining / days_left, 2) if days_left > 0 else None
            data["after_list"] = round(remaining - planned, 2)
            data["used_share"] = round(min(total / budget, 9.99), 3)
            if remaining < 0:
                data["status"] = "over"
            elif remaining - planned < 0:
                data["status"] = "tight"
            else:
                data["status"] = "ok"
        return data

    # --- vedligehold og gem ---------------------------------------------------------

    def prune(self, today: date) -> None:
        oldest = today - timedelta(days=KEEP_DAYS)
        self.purchases = {k: p for k, p in self.purchases.items() if p.day >= oldest}
        self.receipts = [r for r in self.receipts if r.day >= oldest]
        self.meals = {k: m for k, m in self.meals.items() if m.day >= oldest}

    def to_dict(self) -> dict[str, Any]:
        return {
            "purchases": [p.to_dict() for p in self.purchases.values()],
            "receipts": [r.to_dict() for r in self.receipts],
            "meals": [m.to_dict() for m in self.meals.values()],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> Ledger:
        ledger = cls()
        data = data if isinstance(data, dict) else {}
        for raw in data.get("purchases") or []:
            if isinstance(raw, dict) and (p := Purchase.from_dict(raw)) is not None:
                ledger.purchases[p.id] = p
        for raw in data.get("receipts") or []:
            if isinstance(raw, dict) and (r := Receipt.from_dict(raw)) is not None:
                ledger.receipts.append(r)
        ledger.receipts.sort(key=lambda r: r.day)
        for raw in data.get("meals") or []:
            if isinstance(raw, dict) and (m := MealCost.from_dict(raw)) is not None:
                ledger.meals[m.day.isoformat()] = m
        return ledger


def price_meal(
    dish: Dish,
    cook_units: float,
    shopping: ShoppingList,
    prices: PriceBook,
    *,
    staples: tuple[str, ...] | list[str] = DEFAULT_STAPLES,
) -> tuple[float, float]:
    """Hvad retten kostede, lavet til ``cook_units`` voksenportioner: (kr., andel der er skøn).

    Hver vare koster den pris pr. kg, l eller stk., den havde på indkøbslisten. Det gælder også
    det, der kom fra lageret, så en ret lavet af lagervarer ikke ser gratis ud. Varer, der ikke
    stod med pris på listen, får en skønnet normalpris (se ``pricebook``). Krydderier og
    basisvarer (salt, olie …) tæller ikke med."""
    if cook_units <= 0 or dish.base_servings <= 0:
        return 0.0, 0.0
    factor = cook_units / dish.base_servings
    listed: dict[str, ShoppingItem] = {}
    for item in shopping.items:
        if item.price is not None and item.amount and item.unit:
            listed.setdefault(normalise_name(item.name), item)
    total = 0.0
    guessed = 0.0
    for ingredient in dish.ingredients:
        name = ingredient.match_name
        if ingredient.amount <= 0 or ingredient.unit in SMALL_UNITS or is_staple(name, staples):
            continue
        base = to_base(ingredient.amount * factor, ingredient.unit)
        if base is None or base.value <= 0:
            continue
        item = listed.get(normalise_name(name))
        cost: float | None = None
        if item is not None and item.price is not None and item.amount and item.unit:
            # Prisen er for hele pakken; det, der bliver tilovers, betaler en anden ret.
            per = item.price / (item.bought_amount or item.amount)
            qty = convert_amount(name, base.value, base.unit, item.unit)
            if qty is not None:
                cost = per * qty
        if cost is None:
            rate, _source = prices.rate(name, base.unit)
            cost = rate * base.value
            guessed += cost
        total += cost
    if total <= 0:
        return 0.0, 0.0
    return round(total, 2), round(guessed / total, 3)
