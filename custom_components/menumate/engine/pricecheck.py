"""Kontrol af priserne. Alt regnes i kode; AI'en bruges ikke til tal.

1. **Samme vare to steder:** passer avisens pris med butikkens egen? Gør den ikke, gælder
   butikkens, og det står på varen.
2. **Falske tilbud:** er noget tilsvarende billigere pr. kg uden at være på tilbud?
3. **Hvor sikker prisen er:** "both" (to steder), "leaflet" (kun eTilbudsavis), "store" (kun
   butikken selv) eller "estimate" (skøn)."""

from __future__ import annotations

import re
from collections.abc import Collection
from dataclasses import replace
from datetime import date

from .matcher import _root
from .models import PricedOffer

SAME_PRICE = 0.02  # så stor forskel er afrunding
SAME_SIZE = 0.02
CHEAPER_REGULAR = 0.97  # så meget billigere pr. kg skal en normalpris være, før det nævnes
CHEAPER_ELSEWHERE = 5.0  # kr. sparet i en anden butik, før det nævnes

_FAT = re.compile(r"(?:(\d{1,2})\s*[-–]\s*)?(\d{1,2})(?:[.,]\d+)?\s*%")


def _fat(offer: PricedOffer) -> int | None:
    match = _FAT.search(f"{offer.offer.name} {offer.offer.description}")
    return int(match.group(2)) if match else None


def _words(name: str) -> frozenset[str]:
    from .rema import _NEUTRAL, _WORD, _rewrite  # undgå ring-import

    return frozenset(_root(w) for w in _WORD.findall(_rewrite(name)) if w not in _NEUTRAL)


def same_product(a: PricedOffer, b: PricedOffer) -> bool:
    """Er det den samme vare i samme størrelse? Forsigtig: hellere nej end et forkert ja."""
    if not a.package_amount or not b.package_amount or a.unit != b.unit:
        return False
    if abs(a.package_amount - b.package_amount) > SAME_SIZE * a.package_amount:
        return False
    fat_a, fat_b = _fat(a), _fat(b)
    if fat_a is not None and fat_b is not None and fat_a != fat_b:
        return False
    words = _words(a.offer.name)
    return bool(words) and words == _words(b.offer.name)


def cross_check(
    offers: list[PricedOffer], own: Collection[str], live: Collection[str], today: date
) -> list[PricedOffer]:
    """Sammenlign avisens tilbud med butikkens egne priser.

    ``own`` er id'erne på varer fra butikkernes egne systemer. ``live`` er de kæder, hvis egne
    priser er hentet i dag og også har ugens kampagner, så en forskel betyder, at avisen er
    forkert. En ældre gemt normalpris siger ikke noget om et tilbud."""
    result = list(offers)
    for leaflet in offers:
        if leaflet.offer.source != "publication" or leaflet.offer.id in own:
            continue
        twins = [
            o
            for o in offers
            if o.offer.id in own
            and o.offer.business_id == leaflet.offer.business_id
            and o.price is not None
            and same_product(leaflet, o)
        ]
        if not twins or not leaflet.price:
            continue
        price = leaflet.price
        if any(abs((o.price or 0) - price) <= SAME_PRICE * price for o in twins):
            result = [replace(o, check="both") if o is leaflet else o for o in result]
            continue
        starts_later = leaflet.offer.valid_from is not None and leaflet.offer.valid_from > today
        cheapest = min(twins, key=lambda o: o.price or 0)
        if (
            leaflet.offer.business_id in live
            and not leaflet.uses_app_price
            and not starts_later
            and (cheapest.price or 0) > price
        ):
            result = [
                replace(o, check="conflict", leaflet_price=price) if o is cheapest else o
                for o in result
                if o is not leaflet
            ]
    return result


def confidence(chosen: PricedOffer, own_prefixes: tuple[str, ...]) -> str:
    if chosen.check in ("both", "conflict"):
        return chosen.check
    return "store" if chosen.offer.id.startswith(own_prefixes) else "leaflet"


def cheaper_regular(chosen: PricedOffer, candidates: list[PricedOffer]) -> PricedOffer | None:
    """En vare til normalpris, der er billigere pr. kg end det valgte tilbud."""
    if chosen.offer.source != "publication" or chosen.unit_price is None:
        return None
    found = [
        c
        for c in candidates
        if c.offer.source != "publication"
        and c.rankable
        and c.unit == chosen.unit
        and (c.unit_price or 0) < chosen.unit_price * CHEAPER_REGULAR
    ]
    return min(found, key=lambda c: c.unit_price or 0) if found else None
