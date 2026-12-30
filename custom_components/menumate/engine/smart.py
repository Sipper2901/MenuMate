"""Prisvagt, ugens opgørelse, familiens stemmer og stregkoder. Ren kode uden netværk."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from .budget import Ledger
from .ingredients import clean_name, is_staple, normalise_name
from .models import PricedOffer
from .pricebook import MEMORY_DAYS, PriceBook, convert_amount, reference_price
from .purchases import NOT_FOOD
from .units import parse_package

OFTEN_DAYS = 120  # så langt tilbage ses der på, hvad I plejer at købe
OFTEN_TIMES = 3  # købt på mindst så mange forskellige dage
MAX_WATCHED = 25
CHEAP = 0.7  # så stor en del af normalprisen må et usædvanligt godt tilbud højst koste
TOO_CHEAP = 0.15  # derunder er pakken nok læst forkert
MAX_BARGAINS = 8
RESCUE_DAYS = 2  # brugt så tæt på udløb (eller efter) tæller som reddet
KEEP_RESCUED = 400


# --- prisvagt ---------------------------------------------------------------------------------


def often_bought(
    ledger: Ledger, favorites: Iterable[str], staples: Iterable[str], today: date
) -> list[str]:
    """Det, I tit køber, det hyppigste først. Ting, I har markeret som favoritter, er altid med."""
    days: dict[str, set[date]] = defaultdict(set)
    names: dict[str, str] = {}
    oldest = today - timedelta(days=OFTEN_DAYS)

    def note(name: str, day: date) -> None:
        name = clean_name(name)
        key = normalise_name(name)
        if key and day >= oldest:
            names.setdefault(key, name)
            days[key].add(day)

    for purchase in ledger.purchases.values():
        note(purchase.product or "", purchase.day)
    for receipt in ledger.receipts:
        for line in receipt.lines:
            if line.name and line.category not in NOT_FOOD:
                note(line.name, receipt.day)
    staples = tuple(staples)
    found = [normalise_name(n) for n in favorites if n.strip()]
    names.update({normalise_name(n): n for n in favorites if n.strip()})
    usual = sorted((k for k in days if len(days[k]) >= OFTEN_TIMES), key=lambda k: -len(days[k]))
    found += [k for k in usual if not is_staple(names[k], staples)]
    return [names[k] for k in dict.fromkeys(found)][:MAX_WATCHED]


def normal_rate(book: PriceBook, name: str, today: date) -> tuple[float, str] | None:
    """Normalprisen pr. kg, l eller stk: butikkens faste pris, ellers tabellen. Aldrig et tilbud
    og heller ikke det, I selv gav, for det kan have været et tilbud."""
    entry = book.seen.get(normalise_name(name))
    oldest = today - timedelta(days=MEMORY_DAYS)
    if entry and entry.regular and entry.regular_seen and entry.regular_seen >= oldest:
        return entry.regular, entry.unit
    return reference_price(name)


@dataclass(frozen=True, slots=True)
class Bargain:
    name: str
    product: str
    store: str
    price: float
    unit_price: float
    unit: str
    normal: float
    until: date | None
    offer_id: str

    @property
    def percent(self) -> int:
        return round((1 - self.unit_price / self.normal) * 100)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "product": self.product,
            "store": self.store,
            "price": round(self.price, 2),
            "unit_price": round(self.unit_price, 2),
            "unit": self.unit,
            "normal": round(self.normal, 2),
            "percent": self.percent,
            "until": self.until.isoformat() if self.until else None,
            "offer_id": self.offer_id,
        }


def find_bargains(
    names: Iterable[str],
    offers: Mapping[str, Iterable[PricedOffer]],
    book: PriceBook,
    today: date,
    cheap: float = CHEAP,
    most: int = MAX_BARGAINS,
) -> list[Bargain]:
    """Avistilbud, der er langt under normalprisen lige nu. Den største besparelse først."""
    found: dict[str, Bargain] = {}
    for name in names:
        normal = normal_rate(book, name, today)
        if normal is None:
            continue
        best: Bargain | None = None
        for o in offers.get(normalise_name(name)) or ():
            if o.offer.source != "publication" or not o.rankable or not o.price or not o.unit:
                continue
            if (o.offer.valid_from or today) > today or (o.offer.valid_until or today) < today:
                continue
            rate = convert_amount(name, 1.0, o.unit, normal[1])
            if not rate:
                continue
            usual = normal[0] * rate
            if not usual * TOO_CHEAP <= (o.unit_price or 0) <= usual * cheap:
                continue
            if best is None or (o.unit_price or 0) / usual < best.unit_price / best.normal:
                best = Bargain(
                    name,
                    o.offer.name,
                    o.offer.business_name,
                    o.price,
                    o.unit_price or 0.0,
                    o.unit,
                    usual,
                    o.offer.valid_until,
                    o.offer.id,
                )
        if best is not None:
            found.setdefault(best.offer_id, best)
    return sorted(found.values(), key=lambda b: -b.percent)[:most]


# --- ugens opgørelse --------------------------------------------------------------------------


def saved_on_offer(
    book: PriceBook, name: str, amount: float | None, unit: str | None, paid: float, today: date
) -> float:
    """Kroner sparet på et tilbud i forhold til normalprisen. 0, når den ikke er kendt."""
    normal = normal_rate(book, name, today)
    if normal is None or not amount or not unit or paid <= 0:
        return 0.0
    qty = convert_amount(name, amount, unit, normal[1])
    full = qty * normal[0] if qty else 0.0
    # Mere end 85 % rabat er næsten altid en pakke, der er læst forkert
    return round(full - paid, 2) if paid < full < paid / TOO_CHEAP else 0.0


def week_report(ledger: Ledger, rescued: Iterable[Mapping[str, Any]], day: date) -> dict[str, Any]:
    """Ugen, som ``day`` ligger i: brugt, sparet, lavet og reddet fra skraldespanden."""
    first = day - timedelta(days=day.weekday())
    last = first + timedelta(days=6)
    spent, _, estimated = ledger.spent_between(first, last)
    before, _, _ = ledger.spent_between(first - timedelta(days=7), first - timedelta(days=1))
    saved = sum(p.saved for p in ledger.purchases.values() if first <= p.day <= last)
    meals = [m for m in ledger.meals.values() if first <= m.day <= last]
    kept = [r for r in rescued if first.isoformat() <= str(r.get("day")) <= last.isoformat()]
    return {
        "from": first.isoformat(),
        "to": last.isoformat(),
        "spent": spent,
        "estimated": estimated > 0,
        "before": before or None,
        "saved": round(saved, 2),
        "meals": len(meals),
        "portions": round(sum(m.portions for m in meals), 1),
        "rescued": list(dict.fromkeys(str(r.get("name")) for r in kept)),
        "rescued_value": round(sum(float(r.get("value") or 0) for r in kept), 2),
    }


# --- familiens stemmer ------------------------------------------------------------------------


def tally(
    votes: Mapping[str, Mapping[str, int]], choices: Iterable[str], names: Mapping[str, str]
) -> list[dict[str, Any]]:
    """Stemmerne på dagens ret (den første) og de andre forslag. Ukendte personer tæller ikke."""
    rows = []
    for dish in choices:
        given = {p: v for p, v in (votes.get(dish) or {}).items() if p in names}
        rows.append(
            {
                "dish": dish,
                "up": [names[p] for p, v in given.items() if v > 0],
                "down": [names[p] for p, v in given.items() if v < 0],
                "score": sum(given.values()),
            }
        )
    return rows


def winner(rows: list[dict[str, Any]]) -> str | None:
    """Forslaget, der har slået dagens ret. Står det lige, bliver retten stående."""
    if len(rows) < 2:
        return None
    best = max(rows[1:], key=lambda r: r["score"])
    return best["dish"] if best["score"] > max(rows[0]["score"], 0) else None


# --- stregkoder -------------------------------------------------------------------------------


def clean_barcode(value: Any) -> str | None:
    """EAN-8, UPC-A eller EAN-13 med rigtigt kontrolciffer. Ellers None."""
    code = re.sub(r"[\s-]", "", str(value or ""))
    if not re.fullmatch(r"\d{8}|\d{12,13}", code):
        return None
    digits = [int(c) for c in code.zfill(13)] if len(code) != 8 else [int(c) for c in code]
    weights = [3, 1] if len(digits) == 8 else [1, 3]
    total = sum(d * weights[i % 2] for i, d in enumerate(digits[:-1]))
    if (10 - total % 10) % 10 != digits[-1]:
        return None
    return code if len(code) == 8 else code.zfill(13)


def read_product(data: Any) -> dict[str, str] | None:
    """Navn og størrelse fra Open Food Facts. Det danske navn, hvis det findes."""
    product = data.get("product") if isinstance(data, Mapping) else None
    if not isinstance(product, Mapping):
        return None
    name = next(
        (
            text
            for key in ("product_name_da", "product_name")
            if (text := " ".join(str(product.get(key) or "").split()))
        ),
        "",
    )[:80]
    if not name:
        return None
    return {"name": name, "amount": package_text(str(product.get("quantity") or ""))}


def package_text(text: str) -> str:
    """ "500 g ℮" -> "500 g", som feltet på kortet kan læse. Tom, når den er uvis."""
    size = parse_package(text)
    if size is None or size.is_range or size.amount <= 0:
        return ""
    if size.unit in ("kg", "l") and size.amount < 1:
        return f"{size.amount * 1000:g} {'g' if size.unit == 'kg' else 'ml'}"
    return f"{size.amount:g} {size.unit}"
