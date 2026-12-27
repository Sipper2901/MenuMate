"""Pakkestørrelser og enhedspriser.

Kilden (eTilbudsavis) oplyser en enhedspris, men den kan være forkert, fx
stykpris på en vare, der sælges efter vægt. Derfor regner MenuMate selv
efter ud fra pakkestørrelsen i teksten og bruger kildens tal som kontrol.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from .models import Offer, PricedOffer

LOCAL_TZ = ZoneInfo("Europe/Copenhagen")

# Afdelinger, hvor en stykpris næsten altid er en fejl (sælges efter vægt).
WEIGHT_DEPARTMENTS = frozenset({"meat-and-fish", "cold-cuts"})

# Rimelige grænser for enhedspriser i kr. Alt udenfor regnes for mistænkeligt.
PLAUSIBLE: dict[str, tuple[float, float]] = {
    "kg": (1.0, 1000.0),
    "l": (1.0, 500.0),
    "stk": (0.1, 500.0),
}

_MULTI_RE = re.compile(
    r"frit valg|udvalgte|forskellige|vælg mellem|valgfri|mix\s*(?:&|and|og)\s*match|3-in-1",
    re.IGNORECASE,
)

_NUM = r"(\d{1,3}(?:\.\d{3})+|\d+(?:[.,]\d+)?)"
_UNIT = r"(kg|ltr|liter|gr|g|l|dl|cl|ml|stk)"
_END = r"(?![a-zæøåA-ZÆØÅ0-9])"
_FACTORS = {
    "kg": ("kg", 1.0),
    "g": ("kg", 0.001),
    "gr": ("kg", 0.001),
    "l": ("l", 1.0),
    "ltr": ("l", 1.0),
    "liter": ("l", 1.0),
    "dl": ("l", 0.1),
    "cl": ("l", 0.01),
    "ml": ("l", 0.001),
    "stk": ("stk", 1.0),
}

_MULTIPACK_RE = re.compile(
    rf"(?<![\w.,])(\d+)\s*(?:x|×|stk\.?\s*à|à)\s*{_NUM}\s*{_UNIT}{_END}", re.IGNORECASE
)
_RANGE_RE = re.compile(rf"(?<![\w.,]){_NUM}\s*[-–]\s*{_NUM}\s*{_UNIT}{_END}", re.IGNORECASE)
_SINGLE_RE = re.compile(rf"(?<![\w.,]){_NUM}\s*{_UNIT}{_END}", re.IGNORECASE)
_FRACTION_RE = re.compile(r"(?:\b(\d)\s*)?(½|¼|¾|\b1/2|\b1/4)\s*(kg|l)\b", re.IGNORECASE)
_PR_BEFORE_RE = re.compile(r"(?:\bpr\.?|\bper|/)\s*$", re.IGNORECASE)
_LIMIT_BEFORE_RE = re.compile(
    r"(?:\bmax\.?|\bmaks\.?|\bmin\.?|\bend|\bhøjst|\bop til|\bkøb af|\bved køb)\s*$",
    re.IGNORECASE,
)
_PER_AFTER_RE = re.compile(r"\.?\s*(?:pr\.?|per)\s", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class Quantity:
    """En pakkestørrelse i kg, l eller stk."""

    amount: float  # for intervaller: den mindste værdi
    unit: str  # "kg" | "l" | "stk"
    is_range: bool = False


def _to_float(raw: str) -> float:
    if re.fullmatch(r"[1-9]\d{0,2}(?:\.\d{3})+", raw):  # "1.000", men ikke "0.750"
        return float(raw.replace(".", ""))
    return float(raw.replace(",", "."))


def _convert(amount: float, unit: str) -> tuple[float, str]:
    family, factor = _FACTORS[unit.lower()]
    return amount * factor, family


def parse_package(text: str) -> Quantity | None:
    """Find pakkestørrelsen i en tekst, eller None hvis der ikke er nogen.

    Mængder efter "pr." er sammenligningsenheder ("Pr. 100 g 12,00") og
    ignoreres. Den eneste undtagelse er "pr. ½ kg", som er en almindelig
    måde at sælge kød på.
    """
    if not text:
        return None

    # Brøker først: "½ kg", "pr. 1/2 kg".
    fractions = {"½": 0.5, "1/2": 0.5, "¼": 0.25, "1/4": 0.25, "¾": 0.75}
    half = _FRACTION_RE.search(text)

    for match in _MULTIPACK_RE.finditer(text):
        count = int(match.group(1))
        amount, family = _convert(_to_float(match.group(2)), match.group(3))
        if count > 0 and amount > 0:
            return Quantity(count * amount, family)

    for match in _RANGE_RE.finditer(text):
        if _PR_BEFORE_RE.search(text[: match.start()]):
            continue
        low = _to_float(match.group(1))
        high = _to_float(match.group(2))
        if low <= 0 or high < low:
            continue
        amount, family = _convert(low, match.group(3))
        return Quantity(amount, family, is_range=True)

    pieces: Quantity | None = None
    for match in _SINGLE_RE.finditer(text):
        before = text[: match.start()]
        if _PR_BEFORE_RE.search(before):
            continue
        value = _to_float(match.group(1))
        if value <= 0:
            continue
        amount, family = _convert(value, match.group(2))
        if family == "stk":
            # "Ved køb af flere end 2 stk. pr. dag" er en købsgrænse, ikke en pakke.
            if _LIMIT_BEFORE_RE.search(before) or _PER_AFTER_RE.match(text[match.end() :]):
                continue
            if pieces is None:
                pieces = Quantity(amount, family)
            continue
        return Quantity(amount, family)

    if half is not None:
        value = int(half.group(1) or 0) + fractions[half.group(2).lower()]
        amount, family = _convert(value, half.group(3))
        return Quantity(amount, family)

    return pieces


def local_date(value: str | None) -> date | None:
    """Gør et tidsstempel fra kilden (UTC) til en dansk kalenderdato."""
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.date()
    return parsed.astimezone(LOCAL_TZ).date()


def _source_unit(base_unit: str | None) -> str | None:
    return {"kilogram": "kg", "liter": "l", "piece": "stk"}.get((base_unit or "").lower())


def price_offer(
    offer: Offer,
    *,
    use_app_price: bool = True,
    department: str | None = None,
) -> PricedOffer:
    """Regn en enhedspris ud for en avisvare og kontrollér den."""
    warnings: list[str] = []

    price = offer.price
    uses_app = False
    if use_app_price and offer.app_price is not None and (price is None or offer.app_price < price):
        price = offer.app_price
        uses_app = True
    if price is None or price <= 0:
        return PricedOffer(
            offer=offer,
            price=None,
            unit_price=None,
            unit=None,
            basis="ukendt",
            package_amount=None,
            multi=False,
            suspicious=True,
            warnings=("Ingen brugbar pris",),
        )

    haystack = f"{offer.name}\n{offer.description}"
    multi = bool(_MULTI_RE.search(haystack))
    if multi:
        warnings.append("Dækker flere forskellige varer")
    if re.search(r"\beller\b", offer.name, re.IGNORECASE):
        warnings.append("Prisen gælder flere alternativer")

    quantity = parse_package(offer.description) or parse_package(offer.name)
    source_unit = _source_unit(offer.base_unit)
    source_up = offer.unit_price

    unit: str | None = None
    unit_price: float | None = None
    package: float | None = None
    basis = "ukendt"

    if quantity is not None and quantity.amount > 0:
        unit = quantity.unit
        package = quantity.amount
        unit_price = price / quantity.amount
        basis = "tekst"
        if quantity.is_range:
            warnings.append("Pakken har varierende størrelse; højeste kilopris bruges")
        if source_up is not None and source_unit == unit and not uses_app:
            if abs(source_up - unit_price) / unit_price > 0.08:
                warnings.append(
                    f"Kildens enhedspris ({source_up:.2f}) afviger fra beregnet ({unit_price:.2f})"
                )
        elif source_unit is not None and source_unit != unit:
            warnings.append("Kildens enhed passer ikke med pakkestørrelsen i teksten")
    elif source_unit is not None and source_up is not None:
        unit = source_unit
        unit_price = source_up
        basis = "kilde"
        if source_unit in ("kg", "l") and source_up > 0:
            package = price / source_up
    else:
        warnings.append("Pakkestørrelse mangler")

    if offer.loose and unit in ("kg", "l"):
        package = None  # man tager selv den mængde, der skal bruges

    suspicious = False
    if unit_price is None or unit is None:
        suspicious = True
    else:
        low, high = PLAUSIBLE[unit]
        if not low <= unit_price <= high:
            suspicious = True
            warnings.append("Enhedsprisen virker urealistisk")
        if unit == "stk" and basis == "kilde" and department in WEIGHT_DEPARTMENTS:
            suspicious = True
            warnings.append("Stykpris på en vare, der normalt sælges efter vægt")

    return PricedOffer(
        offer=offer,
        price=price,
        unit_price=round(unit_price, 4) if unit_price is not None else None,
        unit=unit,
        basis=basis,
        package_amount=round(package, 4) if package is not None else None,
        multi=multi,
        suspicious=suspicious,
        uses_app_price=uses_app,
        warnings=tuple(warnings),
    )


def is_usable_on(offer: Offer, day: date, *, lookahead_days: int = 2) -> bool:
    """Gælder tilbuddet, når der handles? Tilbud, der starter inden for
    ``lookahead_days`` dage, tæller også med."""
    if offer.valid_until is not None and offer.valid_until < day:
        return False
    if offer.valid_from is not None:
        return (offer.valid_from - day).days <= lookahead_days
    return True
