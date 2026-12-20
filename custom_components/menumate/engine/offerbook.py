"""Find og vurdér tilbud for ingredienser: kun nære kæder, kun gyldige, kun sammenlignelige."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date

from .geo import Location
from .ingredients import normalise_name
from .matcher import guess_department, name_matches
from .models import Offer, PricedOffer
from .providers.base import OfferProvider
from .units import is_usable_on, price_offer

_LOGGER = logging.getLogger(__name__)

# Søgeord, der bruges til at finde "hvad er billigt denne uge" til AI'ens inspiration.
FEATURED_QUERIES: tuple[tuple[str, str], ...] = (
    ("hakket oksekød", "meat-and-fish"),
    ("kyllingebryst", "meat-and-fish"),
    ("svinekød", "meat-and-fish"),
    ("laks", "meat-and-fish"),
    ("kartofler", "fruits-and-vegetables"),
    ("gulerødder", "fruits-and-vegetables"),
    ("løg", "fruits-and-vegetables"),
    ("broccoli", "fruits-and-vegetables"),
    ("tomater", "fruits-and-vegetables"),
    ("pasta", "colonial"),
    ("ris", "colonial"),
    ("æg", "dairy-and-cold"),
)

_UNIT_LABEL = {"kg": "kg", "l": "l", "stk": "stk"}


@dataclass(frozen=True, slots=True)
class FeaturedOffer:
    query: str
    priced: PricedOffer

    def line(self) -> str:
        unit = _UNIT_LABEL.get(self.priced.unit or "", "")
        price = f"{self.priced.unit_price:.2f}".replace(".", ",")
        return f"{self.priced.offer.name} {price} kr/{unit} ({self.priced.offer.business_name})"


class OfferBook:
    """Slår tilbud op hos de kæder, der ligger inden for radius."""

    def __init__(
        self,
        provider: OfferProvider,
        location: Location,
        business_ids: list[str],
        today: date,
        *,
        use_app_price: bool = True,
        lookahead_days: int = 2,
        per_query_limit: int = 24,
        keep: int = 8,
        favorite_ids: tuple[str, ...] = (),
    ) -> None:
        self._provider = provider
        self._location = location
        self._business_ids = business_ids
        self._today = today
        self._use_app_price = use_app_price
        self._lookahead = lookahead_days
        self._limit = per_query_limit
        self._keep = keep
        self._favorites = favorite_ids
        self._featured_all: list[FeaturedOffer] | None = None

    def restricted(self, business_ids: list[str], favorite_ids: tuple[str, ...] = ()) -> OfferBook:
        """En bog, der kun kigger i nogle af kæderne. Ugens billige varer genbruges."""
        book = OfferBook(
            self._provider,
            self._location,
            list(business_ids),
            self._today,
            use_app_price=self._use_app_price,
            lookahead_days=self._lookahead,
            per_query_limit=self._limit,
            keep=self._keep,
            favorite_ids=favorite_ids,
        )
        if self._featured_all is not None:
            allowed = set(business_ids)
            book._featured_all = [
                f for f in self._featured_all if f.priced.offer.business_id in allowed
            ]
        return book

    def _evaluate(
        self,
        query: str,
        offers: list[Offer],
        department: str | None,
        *,
        keep: int | None = None,
    ) -> list[PricedOffer]:
        good: list[PricedOffer] = []
        seen: set[str] = set()
        for offer in offers:
            if offer.id in seen or offer.business_id not in self._business_ids:
                continue
            seen.add(offer.id)
            if not is_usable_on(offer, self._today, lookahead_days=self._lookahead):
                continue
            if not name_matches(query, offer.name):
                continue
            priced = price_offer(offer, use_app_price=self._use_app_price, department=department)
            if priced.rankable:
                good.append(priced)
        good.sort(key=lambda p: (p.unit_price or 0.0, p.offer.name))
        kept = good[: keep or self._keep]
        # De faste butikkers bedste tilbud skal med, også selvom andre butikker er billigere.
        for business_id in self._favorites:
            if not any(p.offer.business_id == business_id for p in kept):
                best = next((p for p in good if p.offer.business_id == business_id), None)
                if best is not None:
                    kept.append(best)
        return kept

    async def lookup(self, ingredients: list[str]) -> dict[str, list[PricedOffer]]:
        """Tilbud for hver ingrediens, billigste enhedspris først. Nøgle: normaliseret navn."""
        if not self._business_ids:
            return {}
        by_department: dict[str | None, list[str]] = {}
        for name in ingredients:
            by_department.setdefault(guess_department(name), []).append(name)

        result: dict[str, list[PricedOffer]] = {}
        for department, names in by_department.items():
            unique = list(dict.fromkeys(names))
            found = await self._provider.search_offers(
                self._location, self._business_ids, unique, department, self._limit
            )
            for name in unique:
                result[normalise_name(name)] = self._evaluate(name, found.get(name, []), department)
        return result

    async def featured_all(self) -> list[FeaturedOffer]:
        """Billigste vare for hvert søgeord i hver kæde. Hentes én gang pr. bog."""
        if self._featured_all is not None:
            return self._featured_all
        featured: list[FeaturedOffer] = []
        if self._business_ids:
            by_department: dict[str, list[str]] = {}
            for query, department in FEATURED_QUERIES:
                by_department.setdefault(department, []).append(query)
            order = {query: i for i, (query, _) in enumerate(FEATURED_QUERIES)}
            for department, queries in by_department.items():
                found = await self._provider.search_offers(
                    self._location, self._business_ids, queries, department, self._limit
                )
                for query in queries:
                    best_per_chain: dict[str, PricedOffer] = {}
                    for priced in self._evaluate(
                        query, found.get(query, []), department, keep=self._limit
                    ):
                        best_per_chain.setdefault(priced.offer.business_id, priced)
                    featured.extend(FeaturedOffer(query, p) for p in best_per_chain.values())
            featured.sort(key=lambda f: (order[f.query], f.priced.unit_price or 0.0))
        self._featured_all = featured
        return featured

    async def featured(self) -> list[FeaturedOffer]:
        """Billigste vare for hvert af nogle almindelige søgeord, til AI'ens inspiration."""
        best: dict[str, FeaturedOffer] = {}
        for item in await self.featured_all():
            current = best.get(item.query)
            if current is None or (item.priced.unit_price or 0.0, item.priced.offer.name) < (
                current.priced.unit_price or 0.0,
                current.priced.offer.name,
            ):
                best[item.query] = item
        order = {query: i for i, (query, _) in enumerate(FEATURED_QUERIES)}
        return sorted(best.values(), key=lambda f: order[f.query])

    async def featured_for(self, business_id: str, limit: int) -> list[FeaturedOffer]:
        """Én kædes billige varer i samme rækkefølge som søgeordene (kød først)."""
        mine = [f for f in await self.featured_all() if f.priced.offer.business_id == business_id]
        return mine[:limit]
