"""Priser på det, I selv skriver på indkøbslisten. Uden AI: ugens tilbud, butikkens egne priser,
og ellers et skøn fra prishukommelsen eller tabellen over normalpriser.

Kan varen ikke kendes, står der ingen pris. Hellere det end et tal, der er grebet ud af luften.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from datetime import date
from typing import TYPE_CHECKING, Any

from .ai_output import Dish, Ingredient
from .i18n import msg
from .ingredients import normalise_name, package_size
from .models import PricedOffer
from .pantry import Pantry, parse_pantry_text
from .pricebook import PriceBook
from .providers.base import OfferProvider, ProviderError, Shelf
from .shopping import ShoppingItem, _money, build_shopping_list, offer_end_text
from .stores import same_store

if TYPE_CHECKING:
    from .geo import Location
    from .service import PlanSettings

_PACKS = re.compile(
    r"^(\d+)\s*(?:x|×|pk|pakker?|poser?|dåser?|glas|bakker?|flasker?|ruller?|bdt|bundter?)\.?\s+(.+)$",
    re.IGNORECASE,
)
_KNOWN = ("memory", "reference")  # skøn, der bygger på netop den vare
CHEAPER_ELSEWHERE = 0.9


@dataclass(frozen=True, slots=True)
class Wanted:
    """En vare, som den er skrevet: "2 pk kaffe" er to pakker, "500 g løg" er en mængde."""

    name: str
    amount: float | None = None
    unit: str | None = None
    packs: int = 1


def read(text: str) -> Wanted | None:
    packs = _PACKS.match(" ".join(text.split()))
    if packs:
        inner = read(packs.group(2))
        if inner is None:
            return None
        return Wanted(inner.name, packs=max(1, min(int(packs.group(1)), 50)))
    try:
        item = parse_pantry_text(text)
    except ValueError:
        return None
    return Wanted(item.name, item.amount, item.unit if item.amount else None)


def _of_store(offers: list[PricedOffer], store: str) -> list[PricedOffer]:
    return [o for o in offers if not store or same_store(o.offer.business_name, store)]


def _for_amount(
    want: Wanted, offers: list[PricedOffer], settings: PlanSettings, prices: PriceBook
) -> ShoppingItem | None:
    """Regn som for menuens varer: hele pakker, bakker med kød og så videre."""
    dish = Dish(
        want.name,
        1,
        "",
        (Ingredient(want.name, want.amount or 1, want.unit or "stk"),),
        (),
        base_servings=1,
    )
    found = build_shopping_list(
        [dish],
        1.0,
        Pantry(),
        {normalise_name(want.name): offers},
        staples=(),
        language=settings.language,
        prices=prices,
        packs=settings.meat_packs,
    )
    return found.items[0] if found.items else None


def _elsewhere(
    offers: list[PricedOffer], store: str, mine: float | None, unit: str | None, language: str
) -> str:
    """ "På tilbud i Netto: 10,00 kr.", når en anden butik i nærheden har den billigere."""
    if not store:
        return ""
    others = [
        o
        for o in offers
        if o.offer.source == "publication"
        and o.price is not None
        and o.unit_price is not None
        and not same_store(o.offer.business_name, store)
    ]
    best = min(others, key=lambda o: o.unit_price or 0, default=None)
    if best is None:
        return ""
    if mine is not None and (
        best.unit != unit or (best.unit_price or 0) > mine * CHEAPER_ELSEWHERE
    ):
        return ""
    return msg(
        language,
        "own_elsewhere",
        store=best.offer.business_name,
        price=_money(best.price or 0, language),
    )


def price_one(
    text: str,
    store: str,
    offers: list[PricedOffer],
    settings: PlanSettings,
    prices: PriceBook,
    today: date,
) -> dict[str, Any]:
    """Pris eller skøn for én vare. Tomt, når varen ikke kan kendes."""
    lang = settings.language
    want = read(text)
    if want is None:
        return {}
    usable = [o for o in offers if o.rankable]
    mine = _of_store(usable, store)
    unit_price: float | None = None
    unit: str | None = None
    result: dict[str, Any] = {}
    if want.amount is not None:
        item = _for_amount(want, mine, settings, prices)
        if item is not None and item.price is not None:
            unit_price, unit = item.unit_price, item.price_unit
            result = {
                "price": item.price,
                "price_text": item.price_text(lang),
                "on_offer": item.on_offer,
                "ends": offer_end_text(item.offer_ends, today, lang),
            }
        elif item is not None and item.guess is not None and item.guess_source in _KNOWN:
            result = {"guess": item.guess}
    else:
        best = min(
            (o for o in mine if o.price is not None and not o.offer.loose),
            key=lambda o: o.unit_price or 0,
            default=None,
        )
        if best is not None and best.price is not None:
            unit_price, unit = best.unit_price, best.unit
            on_offer = best.offer.source == "publication"
            result = {
                "price": round(best.price * want.packs, 2),
                "price_text": f"{best.offer.name} · {_money(best.price, lang)} kr.",
                "on_offer": on_offer,
                "ends": offer_end_text(best.offer.valid_until if on_offer else None, today, lang),
            }
        else:
            size = package_size(want.name) or (1.0, "stk")
            estimate = prices.estimate(want.name, *size)
            if estimate.source in _KNOWN:
                result = {"guess": round(estimate.price * want.packs, 2)}
    note = _elsewhere(usable, store, unit_price, unit, lang)
    if note:
        result["elsewhere"] = note
    return result


async def price_own(
    items: list[tuple[str, str, str]],
    *,
    provider: OfferProvider,
    location: Location,
    settings: PlanSettings,
    today: date,
    prices: PriceBook,
    shelves: tuple[Shelf, ...] = (),
) -> tuple[dict[str, dict[str, Any]], bool]:
    """Slå varerne op: (nøgle, tekst, butik). Svarer med priserne, og om tilbuddene kunne hentes."""
    from .service import _fill_gaps, _open_market  # undgå ring-import

    names = {key: want.name for key, text, _ in items if (want := read(text)) is not None}
    offers: dict[str, list[PricedOffer]] = {}
    # Her ved vi, hvilken butik varen købes i, så grænsen for antal butikker er ligegyldig.
    market = await _open_market(
        provider, location, replace(settings, max_stores=0), today, [], light=True, shelves=shelves
    )
    ok = bool(market.chains)
    if ok and names:
        wanted = list(dict.fromkeys(names.values()))
        try:
            offers = await market.book.lookup(wanted)
        except ProviderError:
            ok = False
        else:
            await _fill_gaps(market, wanted, offers)
    found = {}
    for key, text, store in items:
        mine = offers.get(normalise_name(names.get(key, "")), [])
        found[key] = price_one(text, store, mine, settings, prices, today)
    return found, ok
