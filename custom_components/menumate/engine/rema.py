"""REMA 1000's egne priser: hele sortimentet fra kædens åbne produkt-API.

eTilbudsavis har ugens tilbud, men langt fra alle de almindelige priser. REMA's hjemmeside henter
sit sortiment fra et åbent API uden login, og her bruges det samme, så en vare, der ikke er på
tilbud, får butikkens rigtige pris i stedet for et skøn.

API'et er ikke dokumenteret og kan ændre sig uden varsel. Derfor:

* sortimentet hentes højst én gang om dagen og gemmes, så de seneste priser stadig kan bruges,
* et svar, der ikke ligner det ventede, forkastes hellere end at give forkerte priser,
* kan det slet ikke hentes, virker MenuMate som før, med skøn.

Søgningen er forsigtig: hellere ingen vare end en forkert vare.
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from typing import Any

from .i18n import msg
from .matcher import _NOT_HEADED, _root, significant_tokens
from .matcher import collapse as _collapse
from .models import Offer, Store
from .providers.base import ProviderError
from .stores import same_store

_LOGGER = logging.getLogger(__name__)

REMA_NAME = "REMA 1000"
REMA_URL = "https://api.digital.rema1000.dk/api/v3/products?per_page=100&page={page}"
ID_PREFIX = "rema-"

MAX_PAGES = 150  # sortimentet er på ca. 80 sider; loftet er kun en sikring
PARALLEL = 4  # så mange sider hentes ad gangen
MIN_ITEMS = 300  # færre varer med pris betyder, at svaret har ændret sig
MAX_AGE_DAYS = 30  # så gamle priser bruges ikke
RETRY_SECONDS = 1800  # efter en fejl prøves der ikke igen med det samme
CAMPAIGN_DAYS = 60  # en kampagnepris, der varer længere, er i praksis den faste pris
MAX_SCORE = 2  # hvor meget et varenavn må afvige fra det, der søges efter
MAX_HITS = 40


# --- varer ------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ShelfPrice:
    price: float
    start: date | None
    end: date | None
    campaign: bool = False
    unit_price: float | None = None
    base_unit: str | None = None  # "kilogram" | "liter" | "piece"

    def valid_on(self, day: date) -> bool:
        return (self.start is None or self.start <= day) and (self.end is None or day <= self.end)


@dataclass(frozen=True, slots=True)
class ShelfItem:
    id: str
    name: str  # som REMA skriver det, fx "HK. OKSEKØD 8-12%"
    detail: str  # fx "400 GR. / DANSK"
    prices: tuple[ShelfPrice, ...]

    @property
    def size(self) -> str:
        """Pakkens størrelse som tekst. Et bundt eller et stykke tæller som 1 stk."""
        size = self.detail.split(" / ")[0].strip()
        if re.fullmatch(r"(?:1\s*)?(?:bdt|bundt|stk|pcs)\.?", size, re.IGNORECASE):
            return "1 stk"
        return re.sub(r"(\d)\s*pcs\b", r"\1 stk", size, flags=re.IGNORECASE)

    @property
    def loose(self) -> bool:
        """Løsvægt. REMA skriver, hvad ét stk ca. vejer, i kg ("0.07 KG."); små pakker, fx
        krydderier, står i gram."""
        if re.search(r"\bløs(?:e|t|vægt)?\b", self.name, re.IGNORECASE):
            return True
        weight = re.match(r"0[.,]\d+\s*kg\b", self.detail, re.IGNORECASE)
        return weight is not None and float(weight.group()[:-2].strip().replace(",", ".")) < 0.25

    def price_on(self, day: date) -> ShelfPrice | None:
        """Prisen i butikken den dag. Er der både en normalpris og en kampagne, er det den lave."""
        valid = [p for p in self.prices if p.valid_on(day)]
        return min(valid, key=lambda p: p.price) if valid else None

    def offer_on(self, day: date, business_id: str, business_name: str) -> Offer | None:
        price = self.price_on(day)
        if price is None:
            return None
        ends_soon = price.end is not None and (price.end - day).days <= CAMPAIGN_DAYS
        return Offer(
            id=f"{ID_PREFIX}{self.id}",
            name=self.name.strip().capitalize(),
            description=self.size,
            business_id=business_id,
            business_name=business_name,
            price=price.price,
            app_price=None,
            unit_price=price.unit_price,
            base_unit=price.base_unit,
            valid_from=None,
            valid_until=price.end if ends_soon else None,
            source="publication" if price.campaign and ends_soon else "business_product",
            matched=True,
            loose=self.loose,
        )


def _number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _day(value: Any) -> date | None:
    try:
        return date.fromisoformat(str(value)[:10]) if value else None
    except ValueError:
        return None


_BASE_UNITS = {"kg": "kilogram", "l": "liter", "ltr": "liter", "stk": "piece"}


def _parse_price(raw: Any) -> ShelfPrice | None:
    if not isinstance(raw, Mapping):
        return None
    price = _number(raw.get("price"))
    if price is None or price <= 0:
        return None
    unit = _BASE_UNITS.get(str(raw.get("compare_unit") or "").strip(" .").casefold())
    unit_price = _number(raw.get("compare_unit_price"))
    return ShelfPrice(
        price=price,
        start=_day(raw.get("starting_at")),
        end=_day(raw.get("ending_at")),
        campaign=bool(raw.get("is_campaign") or raw.get("is_advertised")),
        unit_price=unit_price if unit and unit_price else None,
        base_unit=unit if unit and unit_price else None,
    )


def parse_page(data: Any) -> tuple[list[ShelfItem], int]:
    """Varerne på en side og nummeret på den sidste side."""
    if not isinstance(data, Mapping) or not isinstance(data.get("data"), list):
        raise ProviderError("REMA 1000: uventet svar")
    items: list[ShelfItem] = []
    for raw in data["data"]:
        if not isinstance(raw, Mapping) or raw.get("id") is None or not raw.get("name"):
            continue
        prices = tuple(p for p in map(_parse_price, raw.get("prices") or ()) if p is not None)
        if prices:
            items.append(
                ShelfItem(
                    str(raw["id"]),
                    " ".join(str(raw["name"]).split()),
                    " ".join(str(raw.get("underline") or "").split()),
                    prices,
                )
            )
    meta = data.get("meta")
    pagination = meta.get("pagination") if isinstance(meta, Mapping) else None
    last = _number(pagination.get("last_page")) if isinstance(pagination, Mapping) else None
    if last is None:
        raise ProviderError("REMA 1000: svaret mangler antal sider")
    return items, int(last)


# --- søgning ----------------------------------------------------------------------------------

# REMA forkorter og bruger andre ord end opskrifterne. Bruges kun til at sammenligne; på listen
# står varen, som REMA skriver den, så den kan genkendes på hylden.
_REWRITES: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (re.compile(pattern), text)
    for pattern, text in (
        (r"\bhk\b\.?", "hakket"),
        (r"\bfuldk\b\.?", "fuldkorn"),
        (r"\bøko\b\.?", "økologisk"),
        (r"\bgris(?:ekød)?\s*(?:&|og)\s*kalv\w*", "kalv flæsk"),
        (r"\bkalv(?:ekød)?\s*(?:&|og)\s*gris\w*", "kalv flæsk"),
        (r"\bgrisekød", "svinekød"),
        (r"\b(rød|gul|grøn|orange|røde|gule|grønne)\s+pebere?\b", r"\1 peberfrugt"),
        (r"\bgul/orange\s+pebere?\b", "gul peberfrugt"),
        (r"\bparmigiano(?:\s+reggiano)?\b", "parmesan"),
        (r"\bskummetmælk\b", "skummælk"),
    )
)

# Brede ord fra opskrifterne og det, man så køber.
_ALIASES: dict[str, tuple[str, ...]] = {
    "mælk": ("letmælk", "minimælk", "skummælk", "sødmælk"),
    "skummetmælk": ("skummælk",),
    "pasta": ("pasta", "penne", "fusilli", "pastaskruer"),
    "ris": ("ris", "jasminris", "basmatiris"),
    "laks": ("laksefilet",),
    "torsk": ("torskefilet",),
    "olie": ("rapsolie",),
    "mel": ("hvedemel",),
    "svampe": ("champignon",),
    "salat": ("icebergsalat", "hjertesalat"),
    "kål": ("hvidkål",),
    "ost": ("skiveost", "revet ost"),
    "peberfrugt": ("rød peberfrugt", "gul peberfrugt", "grøn peberfrugt"),
    "peberfrugter": ("rød peberfrugt", "gul peberfrugt", "grøn peberfrugt"),
    "wraps": ("tortilla",),
    "kyllingefilet": ("kyllingebrystfilet",),
    "kalv og flæsk": ("hakket kalv og flæsk",),
}

# Sammensatte ord, der er en anden vare end deres sidste led: hvidløg er ikke løg.
_NOT_A_KIND_OF: dict[str, tuple[str, ...]] = {
    "løg": ("hvidløg", "rødløg", "forårsløg", "purløg", "skalotteløg"),
    "smør": ("jordnøddesmør", "peanutsmør", "mandelsmør", "kakaosmør"),
    "æg": ("påskeæg", "chokoladeæg"),
    "ris": ("grødris",),
    "peber": ("cayennepeber",),
}

# Ord, der ikke gør varen til noget andet.
_NEUTRAL = frozenset(
    [
        "og",
        "økologisk",
        "økologiske",
        "dansk",
        "danske",
        "danmark",
        "spanien",
        "italien",
        "holland",
        "kl",
        "klasse",
        "stor",
        "store",
        "lille",
        "små",
        "mini",
        "hel",
        "hele",
        "frisk",
        "friske",
        "fersk",
        "ferske",
        "løs",
        "løse",
        "vægt",
        "net",
        "bakke",
        "pose",
        "stk",
        "skiver",
        "tern",
        "strimler",
        "stykker",
        "frilands",
        "skrabe",
        "fritgående",
        "rema",
        "classic",
        "klassisk",
        "original",
        "str",
        "s",
        "m",
        "l",
        "xl",
        "cirka",
        "ca",
        "g",
        "gr",
        "kg",
        "ml",
        "cl",
        "dl",
        "ltr",
        "liter",
        "pk",
        "fedt",
    ]
)

# Forarbejdet på en måde, man ville have skrevet i opskriften.
_PROCESSED = frozenset(
    [
        "hakket",
        "hakkede",
        "flåede",
        "flået",
        "soltørrede",
        "tørret",
        "tørrede",
        "røget",
        "røgede",
        "marineret",
        "marinerede",
        "paneret",
        "panerede",
        "stegt",
        "stegte",
        "syltet",
        "syltede",
        "frossen",
        "frosne",
        "frosset",
        "revet",
        "revne",
        "pulver",
        "granulat",
        "stødt",
        "vegansk",
        "vegetarisk",
        "plantebaseret",
        "laktosefri",
        "glutenfri",
    ]
)

# En ret eller et andet produkt med råvaren i. Gælder kun, hvis der ikke blev søgt efter det.
_OTHER_ENDINGS = [
    "salat",
    "suppe",
    "sauce",
    "dressing",
    "pizza",
    "sandwich",
    "tærte",
    "chips",
    "snack",
    "snacks",
    "postej",
    "pålæg",
    "burger",
    "burgere",
    "nuggets",
    "krydderi",
    "bouillon",
    "fond",
    "juice",
    "drik",
    "kage",
    "kiks",
    "grød",
    "mos",
    "mix",
    "blanding",
    "spread",
    "pesto",
    "ketchup",
    "chutney",
    "marmelade",
    "gryde",
    "gratin",
    "carbonara",
    "bolognese",
    "ravioli",
    "tortellini",
    "tortelloni",
    "lasagne",
    "smag",
    "brød",
    "boller",
    "foder",
    "yoghurt",
    "skyr",
    "creme",
    "dip",
    "frikadeller",
    "saft",
    "smoothie",
    "eddike",
]
_NOT_DINNER = re.compile(
    r"hund|\bkat|katte|baby|shampoo|balsam|sæbe|opvask|vaskemid|rengøring|toilet|\bduft|lotion"
    r"|vingummi|slik|lakrids|chokolade|sodavand|danskvand|kildevand|\bbrus|\bøl\b|cider|vodka|\bvin\b"
    r"|likør|\bis\b|flødeis|\bte\b|energidrik|legetøj|\blys\b|servietter|kosttilskud",
    re.IGNORECASE,
)
# Undertitlen kan afsløre en anden slags vare: "CITRON" med "CHEASY, YOGHURT" er ikke en citron.
_OTHER_TYPE = re.compile(
    r"\b(yoghurt|skyr|drik|juice|saft|sauce|dressing|chips|snack|suppe|dessert|kage|smoothie"
    r"|marmelade|pålæg)\b",
    re.IGNORECASE,
)
_ACCESSORY = frozenset({"m", "med", "i", "u", "uden", "til"})
_WORD = re.compile(r"[a-zæøåéü]+")


def _rewrite(text: str) -> str:
    text = text.casefold()
    for pattern, replacement in _REWRITES:
        text = pattern.sub(replacement, text)
    return text


# De samme ord går igen i tusindvis af varenavne, så svarene huskes.
collapse = lru_cache(maxsize=20000)(_collapse)


@lru_cache(maxsize=50000)
def _same(a: str, b: str) -> bool:
    """Samme ord, evt. bøjet: kartoffel/kartofler, gulerod/gulerødder."""
    if collapse(a) == collapse(b):
        return True
    x, y = _root(a), _root(b)
    if x == y:
        return True
    if min(len(x), len(y)) < 6 or abs(len(x) - len(y)) > 1:
        return False
    common = 0
    for p, q in zip(x, y, strict=False):
        if p != q:
            break
        common += 1
    return common >= max(len(x), len(y)) - 1


@lru_cache(maxsize=100000)
def _word_cost(token: str, word: str) -> int | None:
    """0 = samme ord, 1 = en nøjere udskæring, 2 = en slags af varen (piskefløde for fløde)."""
    if _same(token, word):
        return 0
    if any(_same(word, other) for other in _NOT_A_KIND_OF.get(token, ())):
        return None
    flat, target = collapse(token), collapse(word)
    if flat.startswith(collapse("kyllingebryst")) and target.startswith(flat):
        return 1 if _same(target.removeprefix(flat), "filet") else None
    if len(flat) >= 3 and target.endswith(flat) and len(target) >= len(flat) + 3:
        if len(flat) <= 3 and target.endswith(_NOT_HEADED):
            return None
        return 2
    return None


def _score(tokens: list[str], words: list[str]) -> int | None:
    """Hvor godt varenavnet passer: 0 er bedst, None betyder en anden vare."""
    marker = next((i for i, w in enumerate(words) if w in _ACCESSORY), len(words))
    # "Kyllingebryst m. chili" er tilberedt og koster mere at afvige fra end "kyllingebrystfilet"
    extras = next((i for i, w in enumerate(words) if w in ("m", "med")), len(words))
    used: set[int] = set()
    cost = 0
    head = False
    for token in tokens:
        best: tuple[int, tuple[int, ...]] | None = None
        for i, word in enumerate(words):
            found = _word_cost(token, word)
            if found is not None and (best is None or found < best[0]):
                best = (found, (i,))
            # "cherry tomater" er det samme som "cherrytomater"
            if i + 1 < len(words) and collapse(word + words[i + 1]) == collapse(token):
                best = (0, (i, i + 1))
        if best is None:
            return None
        used.update(best[1])
        cost += best[0]
        head = head or best[1][0] < marker
    if not head:
        return None  # kun tilbehøret passer: "tun i olie" er ikke olie
    for i, word in enumerate(words):
        if word in _PROCESSED and i not in used:
            return None
        ending = next((e for e in _OTHER_ENDINGS if word.endswith(e)), None)
        if ending and not any(t.endswith(ending) for t in tokens):
            return None
        if i not in used and word not in _NEUTRAL and word not in _ACCESSORY:
            cost += 2 if i > extras else 1
    return cost


def is_dinner(name: str) -> bool:
    """Ikke slik, sodavand, sæbe og den slags."""
    return not _NOT_DINNER.search(name)


def match_score(query: str, name: str) -> int | None:
    """Hvor godt et varenavn passer til en ingrediens. 0 er bedst, None er en anden vare."""
    plain = " ".join(query.casefold().split())
    words = _WORD.findall(_rewrite(name))
    scores = [
        s
        for alias in _ALIASES.get(plain, (plain,))
        if (t := significant_tokens(_rewrite(alias))) and (s := _score(t, words)) is not None
    ]
    return min(scores) if scores else None


@dataclass(slots=True)
class Catalog:
    """Sortimentet fra én dag."""

    items: list[ShelfItem]
    fetched: date
    _words: list[list[str]] = field(default_factory=list, repr=False)

    def _index(self) -> list[list[str]]:
        if len(self._words) != len(self.items):
            self._words = [
                []
                if _NOT_DINNER.search(f"{i.name} {i.detail}")
                else _WORD.findall(_rewrite(i.name))
                for i in self.items
            ]
        return self._words

    def find(self, query: str, day: date, *, priced: bool = True) -> list[ShelfItem]:
        """De varer, der passer bedst til en ingrediens. Alle lige gode kommer med.

        Med ``priced=False`` kommer også varer, hvis pris ikke er hentet endnu."""
        plain = " ".join(query.casefold().split())
        wanted = [significant_tokens(_rewrite(alias)) for alias in _ALIASES.get(plain, (plain,))]
        hits: list[tuple[int, ShelfItem]] = []
        for item, words in zip(self.items, self._index(), strict=True):
            if not words:
                continue
            scores = [s for t in wanted if t and (s := _score(t, words)) is not None]
            if not scores or min(scores) > MAX_SCORE:
                continue
            kind = _OTHER_TYPE.search(item.detail)
            if kind and kind.group(1).casefold() not in f"{plain} {item.name.casefold()}":
                continue
            if not priced or item.price_on(day) is not None:
                hits.append((min(scores), item))
        if not hits:
            return []
        best = min(score for score, _ in hits)
        return [item for score, item in hits if score == best][:MAX_HITS]

    def to_dict(self) -> dict[str, Any]:
        return {
            "fetched": self.fetched.isoformat(),
            "items": [
                [
                    i.id,
                    i.name,
                    i.detail,
                    [
                        [
                            p.price,
                            p.start.isoformat() if p.start else None,
                            p.end.isoformat() if p.end else None,
                            p.campaign,
                            p.unit_price,
                            p.base_unit,
                        ]
                        for p in i.prices
                    ],
                ]
                for i in self.items
            ],
        }

    @classmethod
    def from_dict(cls, data: Any) -> Catalog | None:
        try:
            return cls(
                [
                    ShelfItem(
                        str(i),
                        str(name),
                        str(detail),
                        tuple(
                            ShelfPrice(float(p), _day(a), _day(b), bool(c), _number(u), base)
                            for p, a, b, c, u, base in prices
                        ),
                    )
                    for i, name, detail, prices in data["items"]
                ],
                date.fromisoformat(data["fetched"]),
            )
        except (KeyError, TypeError, ValueError):
            return None


# --- hentning ---------------------------------------------------------------------------------

FetchPage = Callable[[int], Awaitable[Any]]


async def fetch_catalog(fetch: FetchPage, today: date) -> Catalog:
    """Hent hele sortimentet. Fejler én side, fejler det hele, så priserne ikke er halve."""
    items, last = parse_page(await fetch(1))
    if last > MAX_PAGES:
        raise ProviderError(f"REMA 1000: uventet mange sider ({last})")
    for start in range(2, last + 1, PARALLEL):
        pages = range(start, min(start + PARALLEL, last + 1))
        for data in await asyncio.gather(*(fetch(p) for p in pages)):
            items.extend(parse_page(data)[0])
    unique = list({i.id: i for i in items}.values())
    if len(unique) < MIN_ITEMS:
        raise ProviderError(f"REMA 1000: kun {len(unique)} varer med pris")
    return Catalog(unique, today)


class RemaPrices:
    """REMA's sortiment, hentet højst én gang om dagen, med de seneste priser som reserve."""

    def __init__(
        self,
        fetch: FetchPage,
        *,
        load: Callable[[], Awaitable[Any]] | None = None,
        save: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._fetch = fetch
        self._load = load
        self._save = save
        self._clock = clock
        self._lock = asyncio.Lock()
        self._loaded = False
        self._failed_at: float | None = None
        self.catalog: Catalog | None = None
        self.error: str | None = None  # hvorfor den seneste hentning fejlede

    async def get(self, today: date, *, force: bool = False) -> Catalog | None:
        """Dagens sortiment, ellers det seneste, der ikke er for gammelt. Fejler aldrig."""
        async with self._lock:
            if not self._loaded:
                self._loaded = True
                if self._load is not None:
                    self.catalog = Catalog.from_dict(await self._load())
            fresh = self.catalog is not None and self.catalog.fetched == today
            waiting = (
                self._failed_at is not None and self._clock() - self._failed_at < RETRY_SECONDS
            )
            if force or not (fresh or waiting):
                try:
                    self.catalog = await fetch_catalog(self._fetch, today)
                except ProviderError as err:
                    self.error = str(err)
                    self._failed_at = self._clock()
                    _LOGGER.warning("REMA 1000's priser kunne ikke hentes: %s", err)
                else:
                    self.error = None
                    self._failed_at = None
                    if self._save is not None:
                        await self._save(self.catalog.to_dict())
            if self.catalog is None or abs((today - self.catalog.fetched).days) > MAX_AGE_DAYS:
                return None
            return self.catalog

    def status(self, today: date) -> str:
        """ "ok", "old" (de seneste gemte priser bruges) eller "none" (der skønnes)."""
        if self.catalog is None or abs((today - self.catalog.fetched).days) > MAX_AGE_DAYS:
            return "none"
        return "old" if self.error else "ok"

    def covers(self, name: str) -> bool:
        return is_rema(name)

    def live_on(self, today: date) -> bool:
        return self.catalog is not None and self.catalog.fetched == today

    def note(self, today: date, language: str) -> str | None:
        """Til menuen, når dagens priser ikke kunne hentes."""
        status = self.status(today)
        if status == "none":
            return msg(language, "rema_none")
        if status == "old" and self.catalog is not None:
            return msg(language, "rema_old", date=f"{self.catalog.fetched:%d.%m}")
        return None

    async def offers(
        self,
        names: list[str],
        today: date,
        business_id: str,
        business_name: str = REMA_NAME,
        near: Store | None = None,
    ) -> dict[str, list[Offer]]:
        catalog = await self.get(today)
        if catalog is None:
            return {}
        found: dict[str, list[Offer]] = {}
        for name in names:
            offers = (
                i.offer_on(today, business_id, business_name) for i in catalog.find(name, today)
            )
            found[name] = [o for o in offers if o is not None]
        return found


def is_rema(name: str) -> bool:
    return same_store(REMA_NAME, name)
