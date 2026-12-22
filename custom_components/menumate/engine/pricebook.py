"""Skøn over normalpriser for varer, der ikke blev fundet i aviserne eller butikkens sortiment.

Rækkefølgen er:

1. **Prishukommelsen:** den pris, MenuMate senest har set for varen hos en butik, helst som fast
   pris i butikken (``business_product``). En avispris er lavere end normalprisen, så den
   lægges der lidt til (``OFFER_MARKUP``).
2. **Referencepriser:** en lille tabel med almindelige danske normalpriser pr. kg, l eller stk.
3. **Afdelingen:** en kilopris pr. afdeling (kød, grønt …) gange mængden.
4. Uden mængde: et fast beløb pr. afdeling (det gamle skøn).

Alle skøn er tommelfingerregler. De skal kun gøre ugens pris troværdig, så en ret med 2 kg kød
uden tilbud ikke ser lige så billig ud som en ret med 300 g.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from .aisles import classify
from .ingredients import normalise_name, to_base
from .models import PricedOffer

# Avispriser er typisk en del under normalprisen.
OFFER_MARKUP = 1.3
# Så gamle priser i hukommelsen bruges ikke længere.
NORMAL_LOW, NORMAL_HIGH = 0.7, 2.0  # uden for det er en betalt pris ikke en normalpris
MEMORY_DAYS = 180
# Så mange varer huskes højst (de ældste glemmes først).
MEMORY_LIMIT = 600
# Mindste pris for en vare, der skal købes: man kan sjældent købe noget for under 5 kr.
MIN_PRICE = 5.0

# Fast beløb pr. vare efter afdeling, når mængden er ukendt (fx "1 bundt persille").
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

# Kilo- eller literpris pr. afdeling, når varen ikke står i tabellen nedenfor.
AISLE_RATE: dict[str, float] = {
    "produce": 25.0,
    "bakery": 40.0,
    "pantry": 30.0,
    "drinks": 15.0,
    "household": 50.0,
    "meat_fish": 100.0,
    "dairy": 30.0,
    "frozen": 35.0,
}
AISLE_RATE_OTHER = 40.0
# Pris pr. stk pr. afdeling (fx "2 peberfrugter" uden kendt vægt).
AISLE_PIECE: dict[str, float] = {
    "produce": 8.0,
    "bakery": 20.0,
    "meat_fish": 40.0,
    "dairy": 15.0,
}
AISLE_PIECE_OTHER = 15.0

# Almindelige normalpriser (ikke tilbud) i danske supermarkeder, ca. 2026: (kr., enhed).
REFERENCE_PRICES: dict[str, tuple[float, str]] = {
    # kød og fisk
    "hakket oksekød": (95.0, "kg"),
    "oksekød": (130.0, "kg"),
    "hakket svinekød": (60.0, "kg"),
    "hakket kalv og flæsk": (65.0, "kg"),
    "hakket kyllingekød": (80.0, "kg"),
    "kyllingefars": (80.0, "kg"),
    "kyllingebryst": (110.0, "kg"),
    "kyllingebrystfilet": (110.0, "kg"),
    "kyllingeinderfilet": (120.0, "kg"),
    "kyllingelår": (45.0, "kg"),
    "kyllingeoverlår": (70.0, "kg"),
    "hel kylling": (45.0, "kg"),
    "kylling": (60.0, "kg"),
    "svinemørbrad": (120.0, "kg"),
    "mørbrad": (120.0, "kg"),
    "svinekoteletter": (75.0, "kg"),
    "koteletter": (75.0, "kg"),
    "flæsk": (70.0, "kg"),
    "flæskesteg": (70.0, "kg"),
    "nakkekoteletter": (70.0, "kg"),
    "bacon": (120.0, "kg"),
    "pølser": (70.0, "kg"),
    "medister": (70.0, "kg"),
    "skinke": (150.0, "kg"),
    "laks": (200.0, "kg"),
    "laksefilet": (200.0, "kg"),
    "torsk": (180.0, "kg"),
    "torskefilet": (180.0, "kg"),
    "rejer": (160.0, "kg"),
    "tun": (110.0, "kg"),
    # frugt og grønt
    "kartofler": (15.0, "kg"),
    "kartoffel": (15.0, "kg"),
    "søde kartofler": (30.0, "kg"),
    "sød kartoffel": (30.0, "kg"),
    "løg": (12.0, "kg"),
    "rødløg": (20.0, "kg"),
    "forårsløg": (8.0, "stk"),
    "hvidløg": (4.0, "stk"),
    "gulerødder": (12.0, "kg"),
    "gulerod": (12.0, "kg"),
    "tomater": (35.0, "kg"),
    "tomat": (35.0, "kg"),
    "cherrytomater": (60.0, "kg"),
    "agurk": (10.0, "stk"),
    "peberfrugt": (10.0, "stk"),
    "peberfrugter": (10.0, "stk"),
    "broccoli": (15.0, "stk"),
    "blomkål": (20.0, "stk"),
    "squash": (30.0, "kg"),
    "aubergine": (12.0, "stk"),
    "porre": (25.0, "kg"),
    "porrer": (25.0, "kg"),
    "champignon": (50.0, "kg"),
    "champignoner": (50.0, "kg"),
    "svampe": (60.0, "kg"),
    "spinat": (70.0, "kg"),
    "babyspinat": (100.0, "kg"),
    "salat": (15.0, "stk"),
    "icebergsalat": (15.0, "stk"),
    "hvidkål": (12.0, "kg"),
    "spidskål": (20.0, "kg"),
    "rødkål": (15.0, "kg"),
    "æbler": (25.0, "kg"),
    "æble": (25.0, "kg"),
    "bananer": (20.0, "kg"),
    "citron": (4.0, "stk"),
    "citroner": (4.0, "stk"),
    "lime": (4.0, "stk"),
    "ingefær": (60.0, "kg"),
    "avocado": (8.0, "stk"),
    "persille": (15.0, "stk"),
    "koriander": (15.0, "stk"),
    "basilikum": (20.0, "stk"),
    "pastinak": (25.0, "kg"),
    "rødbeder": (15.0, "kg"),
    "majs": (30.0, "kg"),
    "ærter": (25.0, "kg"),
    # kolonial
    "pasta": (18.0, "kg"),
    "spaghetti": (18.0, "kg"),
    "penne": (18.0, "kg"),
    "lasagneplader": (30.0, "kg"),
    "ris": (22.0, "kg"),
    "jasminris": (25.0, "kg"),
    "basmatiris": (30.0, "kg"),
    "nudler": (50.0, "kg"),
    "couscous": (30.0, "kg"),
    "bulgur": (30.0, "kg"),
    "hvedemel": (8.0, "kg"),
    "mel": (8.0, "kg"),
    "sukker": (12.0, "kg"),
    "havregryn": (15.0, "kg"),
    "linser": (35.0, "kg"),
    "røde linser": (35.0, "kg"),
    "kikærter": (25.0, "kg"),
    "kidneybønner": (25.0, "kg"),
    "bønner": (25.0, "kg"),
    "hakkede tomater": (20.0, "kg"),
    "flåede tomater": (20.0, "kg"),
    "tomatpuré": (60.0, "kg"),
    "tomatpure": (60.0, "kg"),
    "passata": (25.0, "kg"),
    "kokosmælk": (30.0, "l"),
    "taco krydderi": (150.0, "kg"),
    "tortillas": (3.0, "stk"),
    "tortilla": (3.0, "stk"),
    "pitabrød": (3.0, "stk"),
    "burgerboller": (4.0, "stk"),
    "rugbrød": (25.0, "stk"),
    "brød": (25.0, "stk"),
    # mejeri
    "mælk": (12.0, "l"),
    "letmælk": (12.0, "l"),
    "minimælk": (12.0, "l"),
    "skummetmælk": (11.0, "l"),
    "skummælk": (11.0, "l"),
    "sødmælk": (14.0, "l"),
    "fløde": (40.0, "l"),
    "madlavningsfløde": (35.0, "l"),
    "piskefløde": (50.0, "l"),
    "creme fraiche": (45.0, "l"),
    "cremefraiche": (45.0, "l"),
    "smør": (90.0, "kg"),
    "ost": (90.0, "kg"),
    "revet ost": (90.0, "kg"),
    "mozzarella": (80.0, "kg"),
    "parmesan": (250.0, "kg"),
    "feta": (90.0, "kg"),
    "yoghurt": (25.0, "l"),
    "skyr": (30.0, "kg"),
    "æg": (2.5, "stk"),
}

# Flertal og stavemåder, der hører til samme vare i tabellen.
_ALIASES: dict[str, str] = {
    "løgene": "løg",
    "gule løg": "løg",
    "røde løg": "rødløg",
    "kartoflerne": "kartofler",
    "nye kartofler": "kartofler",
    "bagekartofler": "kartofler",
    "agurker": "agurk",
    "avocadoer": "avocado",
    "auberginer": "aubergine",
    "squasher": "squash",
}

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
    "appelsin": 0.2,
    "pære": 0.17,
    "clementin": 0.08,
    "mandarin": 0.08,
    "nektarin": 0.13,
    "fersken": 0.15,
    "grapefrugt": 0.35,
    "kiwi": 0.08,
    "ananas": 1.2,
    "granatæble": 0.3,
}


def piece_weight(name: str) -> float | None:
    """Ca. vægt i kg for ét stk af en vare, fx et løg. Kigger også efter sidste ord ("røde løg")."""
    key = normalise_name(name)
    if key in AVG_PIECE_KG:
        return AVG_PIECE_KG[key]
    for word in reversed(key.split()):
        # også i flertal: "porrer", "avocadoer", "auberginer"
        for form in (word, word.removesuffix("r"), word.removesuffix("er")):
            if form in AVG_PIECE_KG:
                return AVG_PIECE_KG[form]
    return None


def typical_for_aisle(aisle: str | None) -> float:
    """Fast beløb for en vare uden mængde, ud fra afdelingen."""
    return TYPICAL_PRICE.get(aisle or "", TYPICAL_OTHER)


def _convert(name: str, amount: float, unit: str, wanted: str) -> float | None:
    """``amount`` i ``unit`` regnet om til ``wanted`` (kg, l eller stk). None, hvis det ikke går."""
    if unit == wanted:
        return amount
    if {unit, wanted} == {"kg", "l"}:
        return amount  # mælk, fløde, yoghurt: 1 l vejer ca. 1 kg
    weight = piece_weight(name)
    if weight:
        if unit == "stk" and wanted in ("kg", "l"):
            return amount * weight
        if unit in ("kg", "l") and wanted == "stk":
            return amount / weight
    return None


def convert_amount(name: str, amount: float, unit: str, wanted: str) -> float | None:
    """Offentlig udgave af ``_convert``: en mængde regnet om til en anden enhed."""
    return _convert(name, amount, unit, wanted)


def reference_price(name: str) -> tuple[float, str] | None:
    """Normalprisen fra tabellen: (kr., enhed). Prøver hele navnet, så de sidste ord."""
    key = normalise_name(name)
    key = _ALIASES.get(key, key)
    if key in REFERENCE_PRICES:
        return REFERENCE_PRICES[key]
    words = key.split()
    # "friske røde peberfrugter" -> "røde peberfrugter" -> "peberfrugter"
    for start in range(1, len(words)):
        tail = " ".join(words[start:])
        tail = _ALIASES.get(tail, tail)
        if tail in REFERENCE_PRICES:
            return REFERENCE_PRICES[tail]
    return None


@dataclass(slots=True)
class SeenPrice:
    """Den pris, MenuMate senest har set for en vare."""

    unit: str  # "kg" | "l" | "stk"
    regular: float | None = None  # fast pris i butikken (kr. pr. enhed)
    regular_seen: date | None = None
    offer: float | None = None  # laveste avispris (kr. pr. enhed)
    offer_seen: date | None = None
    store: str = ""
    paid: float | None = None  # det, I selv har betalt (kr. pr. enhed); vejer tungest
    paid_seen: date | None = None

    @property
    def last_seen(self) -> date:
        dates = [d for d in (self.regular_seen, self.offer_seen, self.paid_seen) if d is not None]
        return max(dates) if dates else date.min

    def to_dict(self) -> dict[str, Any]:
        return {
            "unit": self.unit,
            "regular": self.regular,
            "regular_seen": self.regular_seen.isoformat() if self.regular_seen else None,
            "offer": self.offer,
            "offer_seen": self.offer_seen.isoformat() if self.offer_seen else None,
            "store": self.store,
            "paid": self.paid,
            "paid_seen": self.paid_seen.isoformat() if self.paid_seen else None,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> SeenPrice:
        def _date(value: Any) -> date | None:
            try:
                return date.fromisoformat(value) if value else None
            except (TypeError, ValueError):
                return None

        def _num(value: Any) -> float | None:
            try:
                return float(value) if value is not None else None
            except (TypeError, ValueError):
                return None

        return cls(
            unit=str(data.get("unit") or "kg"),
            regular=_num(data.get("regular")),
            regular_seen=_date(data.get("regular_seen")),
            offer=_num(data.get("offer")),
            offer_seen=_date(data.get("offer_seen")),
            store=str(data.get("store") or ""),
            paid=_num(data.get("paid")),
            paid_seen=_date(data.get("paid_seen")),
        )


@dataclass(frozen=True, slots=True)
class Estimate:
    price: float
    source: str  # "memory" | "reference" | "aisle" | "typical"


@dataclass(slots=True)
class PriceBook:
    """Prishukommelse og skøn for varer uden pris."""

    seen: dict[str, SeenPrice] = field(default_factory=dict)
    today: date | None = None  # bruges til at se bort fra gamle priser; None = intet loft

    # --- hukommelsen ---------------------------------------------------------

    def observe(self, offers: Mapping[str, Iterable[PricedOffer]], today: date) -> int:
        """Husk de priser, der er set i et opslag (nøglet på normaliseret varenavn).

        For hver vare huskes den billigste faste pris og den billigste avispris pr. kg, l eller
        stk. Returnerer, hvor mange varer der blev opdateret."""
        changed = 0
        for key, candidates in offers.items():
            regular: PricedOffer | None = None
            offer: PricedOffer | None = None
            for priced in candidates:
                if not priced.rankable or priced.unit is None or priced.unit_price is None:
                    continue
                if priced.unit_price <= 0:
                    continue
                if priced.offer.source == "publication":
                    if offer is None or priced.unit_price < (offer.unit_price or 0):
                        offer = priced
                elif regular is None or priced.unit_price < (regular.unit_price or 0):
                    regular = priced
            if regular is None and offer is None:
                continue
            unit = (regular or offer).unit  # type: ignore[union-attr]
            entry = self.seen.get(key)
            if entry is None or entry.unit != unit:
                entry = SeenPrice(unit=str(unit))
                self.seen[key] = entry
            if regular is not None and regular.unit == unit:
                entry.regular = round(regular.unit_price or 0.0, 2)
                entry.regular_seen = today
                entry.store = regular.offer.business_name
            if offer is not None and offer.unit == unit:
                entry.offer = round(offer.unit_price or 0.0, 2)
                entry.offer_seen = today
                if regular is None:
                    entry.store = offer.offer.business_name
            changed += 1
        self.prune(today)
        return changed

    def learn_paid(
        self, name: str, amount: float | None, unit: str | None, total: float, today: date
    ) -> bool:
        """Husk, hvad I betalte for ``amount`` ``unit`` af en vare. Bruges før butikkens priser,
        når varen skal skønnes næste gang. Returnerer False, hvis mængden ikke kan regnes om."""
        if total <= 0 or amount is None or not unit or amount <= 0:
            return False
        if unit not in ("kg", "l", "stk"):
            base = to_base(amount, unit)
            if base is None:
                return False
            amount, unit = base.value, base.unit
        key = normalise_name(name)
        entry = self.seen.get(key)
        wanted = entry.unit if entry is not None else unit
        qty = _convert(name, amount, unit, wanted)
        if qty is None or qty <= 0:
            # Enheden passer ikke med det, der er set før: start forfra i varens egen enhed.
            entry, wanted, qty = None, unit, amount
        if entry is None:
            entry = SeenPrice(unit=wanted)
            self.seen[key] = entry
        entry.paid = round(total / qty, 2)
        entry.paid_seen = today
        self.prune(today)
        return True

    def forget_paid(self, name: str, amount: float | None, total: float) -> None:
        """Linjen var en anden vare: glem den pris, den lærte os."""
        entry = self.seen.get(normalise_name(name)) if name else None
        if entry is None or entry.paid is None or not amount:
            return
        if abs(entry.paid - round(total / amount, 2)) < 0.02:
            entry.paid = entry.paid_seen = None
            if entry.regular is None and entry.offer is None:
                del self.seen[normalise_name(name)]

    def learn_receipt(
        self, name: str, amount: float, unit: str, total: float, day: date, *, sized: bool
    ) -> bool:
        """Lær prisen af en linje på en kvittering, som ikke passede til en vare på listen.

        Kun det sikre: står vægten på bonen, huskes kiloprisen. Ellers huskes prisen pr. pakke,
        men kun for varer, vi ellers intet ved om. En pris langt fra normalprisen er et tilbud
        eller læst forkert og ændrer ikke skønnet."""
        key = normalise_name(name)
        entry = self.seen.get(key)
        if entry is not None and entry.paid_seen and entry.paid_seen > day:
            return False  # en nyere kvittering ved bedre
        known = (
            (entry.regular, entry.unit)
            if entry is not None and entry.regular is not None
            else reference_price(name)
        )
        if not sized:
            only_packs = entry is None or (entry.unit == "stk" and entry.regular is None)
            if unit != "stk" or known is not None or not only_packs or piece_weight(name):
                return False
        elif entry is not None and _convert(name, amount, unit, entry.unit) is None:
            return False  # ellers ville butikkens egen pris blive glemt
        if known is not None:
            qty = _convert(name, amount, unit, known[1])
            if not qty or not NORMAL_LOW <= total / qty / known[0] <= NORMAL_HIGH:
                return False
        return self.learn_paid(name, amount, unit, total, day)

    def prune(self, today: date) -> None:
        oldest = today - timedelta(days=MEMORY_DAYS)
        self.seen = {k: v for k, v in self.seen.items() if v.last_seen >= oldest}
        if len(self.seen) > MEMORY_LIMIT:
            newest = sorted(self.seen.items(), key=lambda kv: kv[1].last_seen, reverse=True)
            self.seen = dict(newest[:MEMORY_LIMIT])

    def remembered(self, name: str) -> tuple[float, str] | None:
        """Kendt normalpris fra hukommelsen: (kr. pr. enhed, enhed)."""
        entry = self.seen.get(normalise_name(name))
        if entry is None:
            return None
        oldest = self.today - timedelta(days=MEMORY_DAYS) if self.today else None
        if entry.paid is not None and (
            oldest is None or (entry.paid_seen and entry.paid_seen >= oldest)
        ):
            return entry.paid, entry.unit
        if entry.regular is not None and (
            oldest is None or (entry.regular_seen and entry.regular_seen >= oldest)
        ):
            return entry.regular, entry.unit
        if entry.offer is not None and (
            oldest is None or (entry.offer_seen and entry.offer_seen >= oldest)
        ):
            return round(entry.offer * OFFER_MARKUP, 2), entry.unit
        return None

    # --- skøn ------------------------------------------------------------------

    def estimate(
        self, name: str, amount: float | None, unit: str | None, aisle: str | None = None
    ) -> Estimate:
        """Skønnet normalpris for ``amount`` ``unit`` af en vare."""
        aisle = aisle or classify(name)
        if amount is None or unit is None or amount <= 0:
            return Estimate(typical_for_aisle(aisle), "typical")
        for source, found in (
            ("memory", self.remembered(name)),
            ("reference", reference_price(name)),
        ):
            if found is None:
                continue
            rate, rate_unit = found
            qty = _convert(name, amount, unit, rate_unit)
            if qty is not None:
                return Estimate(round(max(MIN_PRICE, qty * rate), 2), source)
        # Ukendt vare: en kilopris for afdelingen, men mindst det, en pakke plejer at koste.
        floor = typical_for_aisle(aisle)
        if unit == "stk":
            weight = piece_weight(name)
            if weight:
                rate = AISLE_RATE.get(aisle, AISLE_RATE_OTHER)
                return Estimate(round(max(floor, amount * weight * rate), 2), "aisle")
            each = AISLE_PIECE.get(aisle, AISLE_PIECE_OTHER)
            return Estimate(round(max(floor, amount * each), 2), "aisle")
        rate = AISLE_RATE.get(aisle, AISLE_RATE_OTHER)
        return Estimate(round(max(floor, amount * rate), 2), "aisle")

    def unit_cost(self, name: str, unit: str) -> float | None:
        """Kr. pr. enhed for en vare fra hukommelsen eller tabellen. None, hvis den er ukendt."""
        for found in (self.remembered(name), reference_price(name)):
            if found is None:
                continue
            rate, rate_unit = found
            one = _convert(name, 1.0, unit, rate_unit)
            if one is not None:
                return rate * one
        return None

    def rate(self, name: str, unit: str, aisle: str | None = None) -> tuple[float, str]:
        """Kr. pr. enhed (kg, l eller stk) og hvor tallet kommer fra. Altid et tal: kender vi ikke
        varen, bruges afdelingens kilopris. Uden mindstepris, så den passer til små mængder, fx
        det, én ret bruger af en pakke."""
        for source, found in (
            ("memory", self.remembered(name)),
            ("reference", reference_price(name)),
        ):
            if found is None:
                continue
            rate, rate_unit = found
            one = _convert(name, 1.0, unit, rate_unit)
            if one is not None:
                return rate * one, source
        aisle = aisle or classify(name)
        if unit == "stk":
            weight = piece_weight(name)
            if weight:
                return AISLE_RATE.get(aisle, AISLE_RATE_OTHER) * weight, "aisle"
            return AISLE_PIECE.get(aisle, AISLE_PIECE_OTHER), "aisle"
        return AISLE_RATE.get(aisle, AISLE_RATE_OTHER), "aisle"

    # --- gem -------------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        return {k: v.to_dict() for k, v in sorted(self.seen.items())}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | None) -> PriceBook:
        book = cls()
        for key, value in (data or {}).items():
            if isinstance(value, Mapping):
                book.seen[str(key)] = SeenPrice.from_dict(value)
        return book


DEFAULT_BOOK = PriceBook()
