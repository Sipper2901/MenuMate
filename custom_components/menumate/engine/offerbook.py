"""Find og vurdér tilbud for ingredienser: kun nære kæder, kun gyldige, kun sammenlignelige."""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date

from .aisles import classify
from .geo import Location
from .ingredients import normalise_name
from .matcher import asks_organic, guess_department, is_organic, name_matches, sold_as_drink
from .models import Offer, PricedOffer, Store
from .pricecheck import cross_check
from .providers.base import OfferProvider, Shelf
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

ORGANIC_WORD = "økologisk"

_UNIT_LABEL = {"kg": "kg", "l": "l", "stk": "stk"}


_FAT = re.compile(r"(?:(\d{1,2})\s*[-–]\s*)?(\d{1,2})(?:[.,]\d+)?\s*%")
_MINCED = re.compile(r"\bhakket\b.*(?:kød|kalv|flæsk|kylling|kalkun|gris|okse)", re.IGNORECASE)


def fat_percent(offer: Offer) -> int | None:
    """Højeste fedtprocent for varen: "Hk. oksekød 8-12%" er 12."""
    match = _FAT.search(f"{offer.name} {offer.description}")
    return int(match.group(2)) if match else None


def leanest(query: str, offers: list[PricedOffer]) -> list[PricedOffer]:
    """Hakket kød, når maden skal være fedtfattig: butikkernes magreste til normalpris.

    Alt, der er på tilbud, bliver stående, så et godt tilbud på noget andet stadig kan vælges.
    Står der selv en fedtprocent i opskriften, røres der ikke ved den."""
    if not _MINCED.search(query) or "%" in query:
        return offers
    lowest: dict[str, int] = {}
    for priced in offers:
        fat = fat_percent(priced.offer)
        if priced.offer.source != "publication" and fat is not None:
            store = priced.offer.business_id
            lowest[store] = min(fat, lowest.get(store, fat))
    return [
        p
        for p in offers
        if p.offer.source == "publication"
        or p.offer.business_id not in lowest
        or fat_percent(p.offer) == lowest[p.offer.business_id]
    ]


@dataclass(frozen=True, slots=True)
class FeaturedOffer:
    query: str
    priced: PricedOffer

    @property
    def on_offer(self) -> bool:
        """Fra ugens avis. Resten er butikkens faste sortiment til normalpris."""
        return self.priced.offer.source == "publication"

    def line(self) -> str:
        unit = _UNIT_LABEL.get(self.priced.unit or "", "")
        price = f"{self.priced.unit_price:.2f}".replace(".", ",")
        return f"{self.priced.offer.name} {price} kr/{unit} ({self.priced.offer.business_name})"


# En vare, der er så meget dyrere end den billigste af samme slags, er ikke et råd om at spare.
TOO_DEAR = 1.25


def worth_mentioning(
    featured: list[FeaturedOffer], at_home: tuple[str, ...] = ()
) -> list[FeaturedOffer]:
    """De varer, AI'en skal høre om: uden det, der er hjemme, og uden dyre dubletter.

    Kartofler til 17 kr/kg er ikke et råd, når der også er kartofler til 3,50 kr/kg. Har to
    butikker næsten samme pris, er begge med, så de faste butikker stadig kan bruges."""
    cheapest: dict[tuple[str, str | None], float] = {}
    for f in featured:
        key, price = (f.query, f.priced.unit), f.priced.unit_price or 0.0
        cheapest[key] = min(price, cheapest.get(key, price))
    return [
        f
        for f in featured
        if (f.priced.unit_price or 0.0) <= cheapest[f.query, f.priced.unit] * TOO_DEAR
        and not any(name_matches(f.query, item) for item in at_home)
    ]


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
        organic: str = "off",
        shelves: Mapping[str, tuple[Shelf, str, Store | None]] | None = None,
        lean: bool = False,
        blocked: Mapping[str, tuple[str, ...]] | None = None,
        search_as: Mapping[str, str] | None = None,
    ) -> None:
        self._blocked = dict(blocked or {})  # ingrediens -> varer, der ikke er den rigtige
        self._search_as = dict(search_as or {})  # ingrediens -> navnet, den findes under
        self._lean = lean  # maden skal være fedtfattig: vælg magert hakket kød
        # Kædernes egne priser: kædens id -> (priserne, kædens navn, den nærmeste butik)
        self._shelves = dict(shelves or {})
        self._organic = organic if organic in ("prefer", "only") else "off"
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
            organic=self._organic,
            shelves=self._shelves,
            lean=self._lean,
            blocked=self._blocked,
            search_as=self._search_as,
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
        blocked: tuple[str, ...] = (),
        own: frozenset[str] = frozenset(),
    ) -> list[PricedOffer]:
        good: list[PricedOffer] = []
        seen: set[str] = set()
        aisle = classify(query)
        for offer in offers:
            if offer.id in seen or offer.id in blocked:
                continue
            if offer.business_id not in self._business_ids:
                continue
            seen.add(offer.id)
            if not is_usable_on(offer, self._today, lookahead_days=self._lookahead):
                continue
            if not offer.matched and not name_matches(query, offer.name):
                continue
            priced = price_offer(offer, use_app_price=self._use_app_price, department=department)
            if priced.rankable and not sold_as_drink(query, aisle, priced.unit):
                good.append(priced)
        if own:
            live = {i for i, (shelf, _, _) in self.shelves.items() if shelf.live_on(self._today)}
            good = cross_check(good, own, live, self._today)
        if self._organic != "off" or asks_organic(query):
            # "Helst": økologiske tilbud, hvis der er nogen. "Kun": ingen andre end økologiske.
            organic = [p for p in good if is_organic(p.offer)]
            if self._organic == "only" or organic:
                good = organic
        if self._lean:
            good = leanest(query, good)
        good.sort(key=lambda p: (p.unit_price or 0.0, p.offer.name))
        kept = good[: keep or self._keep]
        # De faste butikkers bedste tilbud skal med, også selvom andre butikker er billigere.
        for business_id in self._favorites:
            if not any(p.offer.business_id == business_id for p in kept):
                best = next((p for p in good if p.offer.business_id == business_id), None)
                if best is not None:
                    kept.append(best)
        return kept

    async def leaflets(self, queries: list[str], department: str | None) -> list[Offer]:
        """Ugens avisvarer, som de står i avisen, også "gin, rom eller vodka" til samme pris.

        ``lookup`` springer dem over, fordi man ikke kan regne en enhedspris på dem."""
        if not self._business_ids:
            return []
        found = await self._provider.search_offers(
            self._location, self._business_ids, queries, department, self._limit
        )
        unique = {offer.id: offer for offers in found.values() for offer in offers}
        return [
            offer
            for offer in unique.values()
            if offer.source == "publication"
            and offer.price
            and offer.business_id in self._business_ids
            and is_usable_on(offer, self._today, lookahead_days=self._lookahead)
        ]

    def _variants(self, names: list[str]) -> list[str]:
        """Søgeord. Med økologi søges der også på "økologisk <vare>", så de økologiske tilbud ikke
        drukner i alle de almindelige."""
        if self._organic == "off":
            return list(names)
        return [*names, *(f"{ORGANIC_WORD} {n}" for n in names)]

    @property
    def organic(self) -> str:
        return self._organic

    async def lookup(
        self,
        ingredients: list[str],
        *,
        cheapest_first: bool = False,
        keep: int | None = None,
    ) -> dict[str, list[PricedOffer]]:
        """Tilbud for hver ingrediens, billigste enhedspris først. Nøgle: normaliseret navn.

        Med ``cheapest_first`` beder kilden selv om de billigste enhedspriser først i stedet for
        dem, der passer bedst. Det finder butikkernes faste priser, som ellers drukner i aviserne.
        """
        if not self._business_ids:
            return {}
        # Nogle varer findes bedre under et andet navn. Svaret hører stadig til ingrediensen.
        original: dict[str, list[str]] = {}
        for name in ingredients:
            query = self._search_as.get(normalise_name(name), name)
            original.setdefault(query, []).append(name)
        ingredients = list(original)
        by_department: dict[str | None, list[str]] = {}
        for name in ingredients:
            by_department.setdefault(guess_department(name), []).append(name)

        result: dict[str, list[PricedOffer]] = {}
        shelf = await self._shelf_offers(ingredients)
        for department, names in by_department.items():
            unique = list(dict.fromkeys(names))
            if cheapest_first:
                found = await self._provider.search_offers(
                    self._location,
                    self._business_ids,
                    self._variants(unique),
                    department,
                    self._limit,
                    sort="unit_price_asc",
                )
            else:
                found = await self._provider.search_offers(
                    self._location,
                    self._business_ids,
                    self._variants(unique),
                    department,
                    self._limit,
                )
            for name in unique:
                offers = found.get(name, []) + found.get(f"{ORGANIC_WORD} {name}", [])
                for business_id, own in shelf.items():
                    if own.get(name):
                        # Butikkens egne priser gælder frem for kildens kopi af det faste sortiment.
                        offers = [
                            o
                            for o in offers
                            if o.business_id != business_id or o.source == "publication"
                        ] + own[name]
                own_ids = frozenset(o.id for own in shelf.values() for o in own.get(name) or ())
                for ingredient in dict.fromkeys(original[name]):
                    key = normalise_name(ingredient)
                    result[key] = self._evaluate(
                        name,
                        offers,
                        department,
                        keep=keep,
                        blocked=tuple(self._blocked.get(key, ())),
                        own=own_ids,
                    )
        return result

    @property
    def shelves(self) -> dict[str, tuple[Shelf, str, Store | None]]:
        """De kæder, hvis egne priser bruges. Er der valgt faste butikker, er det kun dem: ellers
        ville alle de almindelige varer pludselig skulle købes i en butik, I ikke handler i."""
        return {
            business_id: value
            for business_id, value in self._shelves.items()
            if business_id in self._business_ids
            and (not self._favorites or business_id in self._favorites)
        }

    async def _shelf_offers(self, names: list[str]) -> dict[str, dict[str, list[Offer]]]:
        unique = list(dict.fromkeys(names))
        return {
            business_id: await shelf.offers(unique, self._today, business_id, name, near)
            for business_id, (shelf, name, near) in self.shelves.items()
        }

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
                    self._location,
                    self._business_ids,
                    self._variants(queries),
                    department,
                    self._limit,
                )
                for query in queries:
                    best_per_chain: dict[str, PricedOffer] = {}
                    offers = found.get(query, []) + found.get(f"{ORGANIC_WORD} {query}", [])
                    for priced in self._evaluate(query, offers, department, keep=self._limit):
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
