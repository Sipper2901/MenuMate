"""Netto, føtex og Bilka: rigtige priser og madspild fra Salling Groups API.

Kræver brugerens egen gratis nøgle fra developer.sallinggroup.dev. Nøglen ligger kun i Home
Assistants indstillinger; den kommer aldrig med i attributter, log eller fejltekster.

Salling tillader kun 100 prisopslag om dagen pr. nøgle og blokerer hurtige serier. Derfor:

* kædens mest købte varer hentes som én fil og gemmes i en uge,
* en pris slås kun op for varer, menuen skal bruge, og gemmes,
* opslagene ligger i en kø, som tømmes stille i baggrunden med pauser og et dagligt loft.

Indtil en pris er hentet, skønnes den som før.
"""

from __future__ import annotations

import asyncio
import logging
import math
import re
import time
from collections.abc import Awaitable, Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import date, timedelta
from typing import Any
from urllib.parse import quote

from .i18n import msg
from .models import Offer, Store
from .providers.base import ProviderError
from .rema import MAX_SCORE, Catalog, ShelfItem, ShelfPrice, is_dinner, match_score
from .stores import same_store
from .units import parse_package

_LOGGER = logging.getLogger(__name__)

SALLING_URL = "https://api.sallinggroup.com"
ID_PREFIX = "salling-"

# Kædens navn -> (navn i Stores-API'et, navn på filen med mest købte varer)
BRANDS: dict[str, tuple[str, str]] = {
    "Netto": ("netto", "nettoplus"),
    "føtex": ("foetex", "foetexplus"),
    "Bilka": ("bilka", "bilkatogo"),
}

DAILY_CALLS = 85  # Salling tillader 100 prisopslag om dagen; resten er til tjek i hånden
MANUAL_CALLS = 95
CALL_SPACING = 5.0  # sekunder mellem prisopslag
WASTE_SPACING = 2.0
FEED_DAYS = 7
PRICE_FRESH_DAYS = 10  # så længe slås prisen ikke op igen
PRICE_MAX_DAYS = 45  # så gamle priser bruges ikke
UNKNOWN_DAYS = 30  # varer, butikken ikke fører, prøves igen efter så længe
CANDIDATES = 2  # så mange varer pr. ingrediens får slået prisen op
MINCED_CANDIDATES = 4  # hakket kød findes med flere fedtprocenter
WASTE_MINUTES = 25  # så længe bruges svaret om madspild
STORE_RADIUS = 10
MAX_WASTE_HINTS = 8  # så mange madspild-varer nævnes for AI'en
MAX_FAILURES = 3  # efter så mange fejl i træk stopper køen til næste gang


# Så hedder de på Sallings udviklerside
API_NAMES = {
    "stores": "Stores",
    "recommendations": "Recommendations",
    "products": "Products EAN",
    "food-waste": "Food Waste",
}


class SallingError(ProviderError):
    """Fejl fra Salling. ``status`` er HTTP-koden, hvis der var en."""

    def __init__(self, text: str, status: int | None = None, retry_after: float = 0) -> None:
        super().__init__(text)
        self.status = status
        self.retry_after = retry_after


def brand_of(name: str) -> str | None:
    return next((b for b in BRANDS if same_store(b, name)), None)


@dataclass(frozen=True, slots=True)
class Waste:
    """En vare, der er sat ned på grund af kort dato."""

    ean: str
    name: str
    price: float
    before: float | None
    stock: float | None  # None for løsvægt, hvor Sallings tal ikke kan bruges
    per_kg: bool
    ends: date | None
    store_id: str
    store: str  # butikkens navn, fx "Netto Storegade"
    brand: str

    @property
    def percent(self) -> int:
        if not self.before or self.before <= self.price:
            return 0
        return round((1 - self.price / self.before) * 100)

    def text(self, language: str = "da") -> str:
        def money(value: float) -> str:
            text = f"{value:.2f}"
            return text.replace(".", ",") if language == "da" else text

        parts = [f"{self.name} {money(self.price)} kr." + ("/kg" if self.per_kg else "")]
        if self.before:
            parts.append(msg(language, "waste_before", price=money(self.before)))
        if self.stock is not None:
            parts.append(msg(language, "waste_stock", n=f"{self.stock:g}"))
        if self.ends:
            parts.append(msg(language, "waste_ends", date=f"{self.ends:%d.%m}"))
        return " · ".join(parts)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.ean,
            "name": self.name,
            "price": self.price,
            "before": self.before,
            "percent": self.percent,
            "stock": self.stock,
            "per_kg": self.per_kg,
            "ends": self.ends.isoformat() if self.ends else None,
        }


# --- læs svarene ------------------------------------------------------------------------------


def _num(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _nice(name: str) -> str:
    text = " ".join(name.split())
    return text.capitalize() if text.isupper() else text


def _size(record: Mapping[str, Any]) -> str:
    amount, unit = _num(record.get("contents")), str(record.get("contentsUnit") or "").strip(" .")
    if not amount or not unit:
        return ""
    size = f"{amount:g} {unit.lower()}"
    return size if parse_package(size) else ""


def parse_feed(data: Any) -> list[ShelfItem]:
    if isinstance(data, Mapping):
        data = data.get("data") or data.get("products")
    if not isinstance(data, list):
        raise SallingError("Salling: uventet svar / unexpected answer (products)")
    items: dict[str, ShelfItem] = {}
    for raw in data:
        if not isinstance(raw, Mapping):
            continue
        eans = raw.get("gtins")
        ean = eans[0] if isinstance(eans, list) and eans else None
        name = str(raw.get("description") or raw.get("name") or "").strip()
        if ean and name:
            items.setdefault(str(ean), ShelfItem(str(ean), _nice(name), _size(raw), ()))
    return list(items.values())


def parse_price(data: Any) -> tuple[float | None, str]:
    """(pris i butikken, pakkens størrelse). None = butikken fører ikke varen."""
    record = data.get("instore") if isinstance(data, Mapping) else None
    if not isinstance(record, Mapping):
        return None, ""
    price = _num(record.get("price"))
    return (price if price and price > 0 else None), _size(record)


def parse_stores(data: Any) -> list[dict[str, Any]]:
    if not isinstance(data, list):
        raise SallingError("Salling: uventet svar / unexpected answer (stores)")
    stores = []
    for raw in data:
        if isinstance(raw, Mapping) and raw.get("id"):
            address = raw.get("address") if isinstance(raw.get("address"), Mapping) else {}
            stores.append(
                {
                    "id": str(raw["id"]),
                    "name": str(raw.get("name") or ""),
                    "address": str(address.get("street") or ""),
                    "km": _num(raw.get("distance_km")),
                }
            )
    return sorted(stores, key=lambda s: (s["km"] is None, s["km"] or 0))


def parse_waste(data: Any, store_id: str, store: str, brand: str) -> list[Waste]:
    if not isinstance(data, Mapping) or not isinstance(data.get("clearances"), list):
        raise SallingError("Salling: uventet svar / unexpected answer (food waste)")
    found = []
    for raw in data["clearances"]:
        if not isinstance(raw, Mapping):
            continue
        offer, product = raw.get("offer") or {}, raw.get("product") or {}
        if not isinstance(offer, Mapping) or not isinstance(product, Mapping):
            continue
        name, price = str(product.get("description") or "").strip(), _num(offer.get("newPrice"))
        stock = _num(offer.get("stock"))
        if not name or not price or (stock is not None and stock <= 0):
            continue
        per_kg = str(offer.get("stockUnit") or "").casefold() == "kg"
        try:
            ends = date.fromisoformat(str(offer.get("endTime") or "")[:10])
        except ValueError:
            ends = None
        found.append(
            Waste(
                ean=str(offer.get("ean") or product.get("ean") or name),
                name=_nice(name),
                price=price,
                before=_num(offer.get("originalPrice")),
                stock=None if per_kg else stock,
                per_kg=per_kg,
                ends=ends,
                store_id=store_id,
                store=store,
                brand=brand,
            )
        )
    return found


# --- klienten ---------------------------------------------------------------------------------

Fetch = Callable[[str], Awaitable[Any]]


class Salling:
    """Priser og madspild for de Salling-butikker, der er i nærheden."""

    def __init__(
        self,
        fetch: Fetch,
        *,
        load: Callable[[], Awaitable[Any]] | None = None,
        save: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        clock: Callable[[], float] = time.monotonic,
        chosen: Iterable[str] = (),
    ) -> None:
        self._fetch = fetch
        self._load = load
        self._save = save
        self._sleep = sleep
        self._clock = clock
        self._chosen = set(chosen)  # id'er på de butikker, brugeren selv har valgt
        self._lock = asyncio.Lock()
        self._loaded = False
        self._quiet_until = 0.0
        self.errors: dict[str, str] = {}  # API -> "key" (ingen adgang) eller "down"
        self.stores: dict[str, dict[str, Any]] = {}  # kæde -> den butik, der bruges
        self.nearby: dict[str, list[dict[str, Any]]] = {}  # kæde -> butikker at vælge imellem
        self._feeds: dict[str, Catalog] = {}
        self._prices: dict[str, tuple[float | None, str, date]] = {}  # "ean|butik"
        self._calls: tuple[date | None, int] = (None, 0)
        self.queue: dict[str, None] = {}  # "ean|butik", i den rækkefølge de skal hentes
        self.waste: list[Waste] = []
        self._waste_hits: dict[str, Waste | None] = {}  # svar fra ``waste_for``
        self._waste_at: float | None = None

    # --- gem og hent ---------------------------------------------------------------

    async def load(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        data = await self._load() if self._load else None
        if not isinstance(data, Mapping):
            return
        try:
            self.nearby = {k: list(v) for k, v in data["nearby"].items() if k in BRANDS}
            self.stores = {k: dict(v) for k, v in data["stores"].items() if k in BRANDS}
            self._feeds = {
                k: c for k, v in data["feeds"].items() if (c := Catalog.from_dict(v)) is not None
            }
            self._prices = {
                str(k): (_num(p), str(size), date.fromisoformat(day))
                for k, (p, size, day) in data["prices"].items()
            }
            day, count = data["calls"]
            self._calls = (date.fromisoformat(day) if day else None, int(count))
        except (AttributeError, KeyError, TypeError, ValueError):
            _LOGGER.debug("De gemte Salling-priser kunne ikke læses og hentes igen")
            self.nearby, self.stores, self._feeds, self._prices = {}, {}, {}, {}

    async def save(self, today: date) -> None:
        if self._save is None:
            return
        oldest = today - timedelta(days=PRICE_MAX_DAYS)
        self._prices = {k: v for k, v in self._prices.items() if v[2] >= oldest}
        await self._save(
            {
                "nearby": self.nearby,
                "stores": self.stores,
                "feeds": {k: c.to_dict() for k, c in self._feeds.items()},
                "prices": {k: [p, s, d.isoformat()] for k, (p, s, d) in self._prices.items()},
                "calls": [self._calls[0].isoformat() if self._calls[0] else None, self._calls[1]],
            }
        )

    async def _get(self, path: str) -> Any:
        if self._clock() < self._quiet_until:
            raise SallingError("Salling: HTTP 429", 429)
        api = path.split("?")[0].split("/")[2]
        try:
            data = await self._fetch(path)
        except SallingError as err:
            if err.status in (401, 403):
                self.errors[api] = "key"
            elif err.status == 429:
                self._quiet_until = self._clock() + max(60.0, min(err.retry_after, 86400.0))
            elif err.status != 404:
                self.errors[api] = "down"
            raise
        self.errors.pop(api, None)
        return data

    # --- butik og sortiment --------------------------------------------------------

    def covers(self, name: str) -> bool:
        return brand_of(name) is not None

    async def prepare(self, chains: Iterable[tuple[str, Store | None]], today: date) -> None:
        """Find den Salling-butik, der hører til hver kæde i nærheden (fra eTilbudsavis)."""
        await self.load()
        changed = False
        for name, near in chains:
            brand = brand_of(name)
            if brand is None or near is None or near.latitude is None or near.longitude is None:
                continue
            place = f"{near.latitude:.4f},{near.longitude:.4f}"
            current = self.stores.get(brand)
            if current is None or current.get("near") != place:
                try:
                    found = parse_stores(
                        await self._get(
                            f"/v2/stores?brand={BRANDS[brand][0]}&geo={place}"
                            f"&radius={STORE_RADIUS}&per_page=20"
                            "&fields=id,name,address,distance_km"
                        )
                    )
                except ProviderError as err:
                    _LOGGER.debug("Salling-butikker for %s kunne ikke hentes: %s", brand, err)
                    continue
                if not found:
                    continue
                self.nearby[brand] = found
                current = {**found[0], "near": place}
                changed = True
            wanted = next((s for s in self.nearby.get(brand, []) if s["id"] in self._chosen), None)
            if wanted is None and self.nearby.get(brand):
                wanted = self.nearby[brand][0]
            chosen = {**(wanted or current), "near": place}
            if chosen != self.stores.get(brand):
                self.stores[brand] = chosen
                changed = True
        if changed:
            await self.save(today)

    async def _catalog(self, brand: str, today: date) -> Catalog | None:
        old = self._feeds.get(brand)
        if old is not None and (today - old.fetched).days < FEED_DAYS:
            return old
        try:
            items = parse_feed(
                await self._get(f"/v1/recommendations/most-bought/{BRANDS[brand][1]}/feed")
            )
        except ProviderError as err:
            _LOGGER.debug("Sortimentet for %s kunne ikke hentes: %s", brand, err)
            return old
        if not items:
            return old
        self._feeds[brand] = Catalog(items, today)
        await self.save(today)
        return self._feeds[brand]

    # --- priser --------------------------------------------------------------------

    def calls_today(self, today: date) -> int:
        return self._calls[1] if self._calls[0] == today else 0

    def _known(self, key: str, today: date) -> tuple[float | None, str, bool] | None:
        """(pris, størrelse, skal den slås op igen) for en gemt pris, der stadig kan bruges."""
        found = self._prices.get(key)
        if found is None:
            return None
        price, size, day = found
        age = (today - day).days
        if price is None:
            return (None, "", False) if age <= UNKNOWN_DAYS else None
        return (price, size, age > PRICE_FRESH_DAYS) if age <= PRICE_MAX_DAYS else None

    async def offers(
        self,
        names: list[str],
        today: date,
        business_id: str,
        business_name: str,
        near: Store | None = None,
        *,
        queue: dict[str, None] | None = None,
    ) -> dict[str, list[Offer]]:
        """De priser, der allerede er hentet. Resten lægges i køen (se ``fill``)."""
        queue = self.queue if queue is None else queue
        brand = brand_of(business_name)
        if brand is None:
            return {}
        async with self._lock:
            await self.prepare([(business_name, near)], today)
            store = self.stores.get(brand)
            catalog = await self._catalog(brand, today) if store else None
        if store is None or catalog is None:
            return {}
        result: dict[str, list[Offer]] = {}
        waves: list[list[str]] = [[] for _ in range(MINCED_CANDIDATES)]
        stale: list[str] = []
        for name in names:
            offers: list[Offer] = []
            limit = MINCED_CANDIDATES if name.casefold().startswith("hakket ") else CANDIDATES
            picked = 0
            for item in catalog.find(name, today, priced=False):
                if picked >= limit:
                    break
                key = f"{item.id}|{store['id']}"
                known = self._known(key, today)
                if known is not None and known[0] is None:
                    continue  # butikken fører den ikke: prøv den næste
                if known is None:
                    waves[picked].append(key)
                else:
                    price, size, old = known
                    if old:
                        stale.append(key)
                    offer = replace(
                        item,
                        detail=size or item.detail,
                        prices=(ShelfPrice(float(price or 0), None, None),),
                    ).offer_on(today, business_id, business_name)
                    if offer is not None:
                        offers.append(replace(offer, id=f"{ID_PREFIX}{item.id}"))
                picked += 1
            result[name] = offers
        # Først én pris til alle ingredienser, så den næstbedste vare, til sidst de gamle priser.
        for key in [k for wave in waves for k in wave] + stale:
            queue.setdefault(key)
        return result

    async def lookup(self, key: str, today: date, limit: int = DAILY_CALLS) -> bool:
        """Slå én pris op. False, hvis dagens opslag er brugt."""
        count = self.calls_today(today)
        if count >= limit:
            return False
        self._calls = (today, count + 1)
        ean, store_id = key.split("|", 1)
        try:
            data = await self._get(f"/v2/products/{quote(ean)}?storeId={quote(store_id)}")
        except SallingError as err:
            if err.status != 404:
                raise
            data = None
        price, size = parse_price(data)
        self._prices[key] = (price, size, today)
        return True

    async def price_now(self, name: str, brand: str, today: date) -> list[Offer]:
        """Til tjekket: slå den bedste vare op med det samme, uden at røre køen."""
        own: dict[str, None] = {}  # køen bruges måske af ``fill`` imens
        try:
            await self.offers([name], today, brand, brand, queue=own)
            key = next(iter(own), None)
            if key is not None:
                await self.lookup(key, today, MANUAL_CALLS)
            return (await self.offers([name], today, brand, brand, queue=own)).get(name) or []
        except ProviderError as err:
            _LOGGER.debug("Prisen på %s kunne ikke hentes: %s", name, err)
            return []

    async def fill(self, today: Callable[[], date]) -> int:
        """Tøm køen stille og roligt. Returnerer, hvor mange priser der blev hentet."""
        await self.load()
        done = failures = 0
        while self.queue and failures < MAX_FAILURES:
            key = next(iter(self.queue))
            try:
                if not await self.lookup(key, today()):
                    break
            except ProviderError as err:
                _LOGGER.debug("En Salling-pris kunne ikke hentes: %s", err)
                failures += 1
                if getattr(err, "status", None) in (401, 403, 429):
                    break
                # Bagest i køen, så én vare, der altid fejler, ikke spærrer for de andre.
                self.queue.pop(key, None)
                self.queue[key] = None
            else:
                failures = 0
                self.queue.pop(key, None)
                done += 1
                if done % 10 == 0:
                    await self.save(today())
            if self.queue:
                await self._sleep(CALL_SPACING)
        if done:
            await self.save(today())
        return done

    def by_ean(self, code: str) -> ShelfItem | None:
        """Varen med stregkoden, hvis den er blandt kædernes mest købte."""
        for catalog in self._feeds.values():
            for item in catalog.items:
                if item.id.zfill(13) == code.zfill(13):
                    return item
        return None

    def live_on(self, today: date) -> bool:
        """Nej: priserne er gemt fra forskellige dage og siger ikke noget om ugens tilbud."""
        return False

    def note(self, today: date, language: str) -> str | None:
        """Priserne kommer efter menuen, så fejl vises løbende (se ``problem``) og ikke her."""
        return None

    def problem(self, language: str) -> str | None:
        """Hvad der er galt lige nu, fx at nøglen mangler adgang til priserne."""
        prices = {k: v for k, v in self.errors.items() if k != "food-waste"}
        if "key" in prices.values():
            apis = ", ".join(API_NAMES.get(k, k) for k, v in prices.items() if v == "key")
            return msg(language, "salling_key", apis=apis)
        return msg(language, "salling_down") if prices else None

    # --- madspild ------------------------------------------------------------------

    async def refresh_waste(self, *, force: bool = False) -> list[Waste]:
        """Hent madspild i butikkerne. Fejler én butik, beholdes de andres."""
        await self.load()
        now = self._clock()
        if not force and self._waste_at is not None and now - self._waste_at < WASTE_MINUTES * 60:
            return self.waste
        found: list[Waste] = []
        good = False
        for brand, store in list(self.stores.items()):
            if good or found:
                await self._sleep(WASTE_SPACING)
            try:
                found += parse_waste(
                    await self._get(f"/v1/food-waste/{quote(store['id'])}"),
                    store["id"],
                    store.get("name") or brand,
                    brand,
                )
                good = True
            except ProviderError as err:
                _LOGGER.debug("Madspild i %s kunne ikke hentes: %s", store.get("name"), err)
        # Gamle tal om, hvad der er tilbage, er værre end ingen.
        self.waste = [w for w in found if is_dinner(w.name)]
        self._waste_hits = {}
        self._waste_at = now if good else None
        return self.waste

    def waste_for(self, name: str) -> Waste | None:
        """Den billigste madspild-vare, der passer til en ting på listen."""
        if name not in self._waste_hits:
            hits = []
            for item in self.waste:
                score = match_score(name, item.name)
                if score is not None and score <= MAX_SCORE:
                    hits.append((score, item.price, item))
            self._waste_hits[name] = min(hits, key=lambda h: h[:2])[2] if hits else None
        return self._waste_hits[name]

    def waste_hints(self, brands: Iterable[str], language: str) -> list[str]:
        """Madspild, der egner sig til aftensmad, til AI'en. De største besparelser først."""
        wanted = {brand_of(b) for b in brands}
        meal = re.compile(
            r"kød|kylling|kalkun|okse|gris|svin|flæsk|bacon|kotelet|mørbrad|laks|torsk|sej|rejer"
            r"|fisk|medister|kartof|gulerød|broccoli|blomkål|kål|porre|champignon|tomat|spinat"
            r"|squash|peberfrugt|fløde|fraiche|mozzarella|frisk pasta",
            re.IGNORECASE,
        )
        good = [w for w in self.waste if w.brand in wanted and meal.search(w.name)]
        good.sort(key=lambda w: -w.percent)
        names = dict.fromkeys(w.name for w in good)
        return list(names)[:MAX_WASTE_HINTS]
