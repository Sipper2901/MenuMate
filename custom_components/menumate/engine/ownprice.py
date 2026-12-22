"""Priser på det, I selv skriver på indkøbslisten. Uden AI: ugens tilbud, butikkens egne priser,
og ellers et skøn fra prishukommelsen eller tabellen over normalpriser.

Kan varen ikke kendes, står der ingen pris. Hellere det end et tal, der er grebet ud af luften.
"""

from __future__ import annotations

import json
import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date
from difflib import SequenceMatcher
from typing import TYPE_CHECKING, Any

from .ai_output import Dish, Ingredient
from .aisles import classify
from .i18n import msg
from .ingredients import normalise_name, package_size
from .matcher import asks_organic, is_organic, sold_as_drink
from .models import PricedOffer
from .pantry import Pantry, parse_pantry_text
from .pricebook import PriceBook, piece_weight
from .providers.base import OfferProvider, ProviderError, Shelf
from .shopping import (
    Need,
    ShoppingItem,
    _buy_display,
    _money,
    build_shopping_list,
    offer_end_text,
)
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
EXTRA_STORE_ITEMS = 3  # flere varer end det skal være billigere, før en ekstra butik er med
KEEP = 200  # hver butiks pris skal med, ikke kun de billigste på tværs


@dataclass(frozen=True, slots=True)
class Wanted:
    """En vare, som den er skrevet: "2 pk kaffe" er to pakker, "500 g løg" er en mængde."""

    name: str
    amount: float | None = None
    unit: str | None = None
    packs: int = 1


_TIMES_FIRST = re.compile(r"^(?:antal\s+)?(\d+)\s*[*x×]\s*(.+)$", re.IGNORECASE)
_TIMES_LAST = re.compile(r"^(.+?)\s*(?:\s[x×]|\*)\s*(\d+)(?:\s*stk\.?)?$", re.IGNORECASE)
_COUNT = re.compile(r"^(?:antal\s+)?(\d{1,2})(?:\s*stk\.?)?\s+(.+)$", re.IGNORECASE)
_COUNT_LAST = re.compile(r"^(.+?)\s+(\d{1,2})(?:\s*stk\.?)?$", re.IGNORECASE)
_NUMBER_WORDS = {
    "en halv": "0,5", "et halvt": "0,5", "en": "1", "et": "1", "to": "2", "tre": "3",
    "fire": "4", "fem": "5", "seks": "6", "syv": "7", "otte": "8", "ni": "9", "ti": "10",
}  # fmt: skip
_WORDY = re.compile(rf"^({'|'.join(_NUMBER_WORDS)})\s+(?=\S)", re.IGNORECASE)
MAX_PACKS = 50


def _tidy(text: str) -> str:
    """ "et halvt kilo mel" -> "0,5 kg mel", så resten kan læses som en almindelig mængde."""
    text = " ".join(text.split())
    text = _WORDY.sub(lambda m: f"{_NUMBER_WORDS[m.group(1).casefold()]} ", text)
    text = re.sub(r"(?<![^\W\d_])(?:kilo|kilogram)\b", "kg", text, flags=re.IGNORECASE)
    return re.sub(r"^antal\s+(?=\d)", "", text, flags=re.IGNORECASE)


def read(text: str) -> Wanted | None:
    """Varen og hvor meget: "5 appelsiner", "500 g løg", "mel 1 kilo", "2 x 1,5 l cola"."""
    text = _tidy(text)
    times = None
    if packs := _PACKS.match(text) or _TIMES_FIRST.match(text):
        times, rest = packs.group(1), packs.group(2)
    elif packs := _TIMES_LAST.match(text):
        times, rest = packs.group(2), packs.group(1)
    if times is not None:
        inner = read(rest)
        if inner is None:
            return None
        count = max(1, min(int(times), MAX_PACKS))
        if inner.amount is not None:
            return replace(inner, amount=inner.amount * count)
        return replace(inner, packs=min(inner.packs * count, MAX_PACKS))
    try:
        item = parse_pantry_text(text)
    except ValueError:
        return None
    # "2 smør" og "mælk 2" er to pakker, uanset hvor store de er. Æg og løg tælles i stk.
    if item.amount and package_size(item.name):
        for pattern, n, name in ((_COUNT, 1, 2), (_COUNT_LAST, 2, 1)):
            count = pattern.match(text)
            if count and count.group(name) == item.name and 0 < int(count.group(n)) < 20:
                return Wanted(item.name, packs=int(count.group(n)))
    return Wanted(item.name, item.amount, item.unit if item.amount else None)


def _of_store(offers: list[PricedOffer], store: str) -> list[PricedOffer]:
    return [o for o in offers if not store or same_store(o.offer.business_name, store)]


def _words(name: str) -> list[str]:
    """Ordene uden tegn. "Økologiske", "øko." og "øko" er det samme."""
    words = [w for w in (re.sub(r"[^\w-]", "", w) for w in name.split()) if w]
    return ["øko" if asks_organic(w) else w for w in words]


def _twins(name: str, offer: str) -> list[str] | None:
    """Varens egne ord for hvert af de skrevne: "stødt nelike" og "Nelliker stødt" giver
    ["stødt", "Nelliker"]. ``None``, når varen mangler et af ordene."""
    pool, found = _words(offer), []
    for word in _words(name):
        scored = [(SequenceMatcher(None, word.casefold(), w.casefold()).ratio(), w) for w in pool]
        score, best = max(scored, key=lambda s: s[0], default=(0.0, ""))
        if score < _SAME_WORD:
            return None
        pool.remove(best)
        found.append(best)
    return found


def _closest(name: str, offers: list[PricedOffer]) -> list[PricedOffer]:
    """Har nogle af varerne alle de skrevne ord, tæller kun de. "Øko" skal altid være øko."""
    aisle = classify(name)
    offers = [
        o
        for o in offers
        if not sold_as_drink(name, aisle, o.unit)
        and (not asks_organic(name) or is_organic(o.offer))
    ]
    return [o for o in offers if _twins(name, o.offer.name)] or offers


def _packages(offers: list[PricedOffer]) -> list[PricedOffer]:
    return [o for o in offers if o.price is not None and not o.offer.loose]


def _one_unit(offers: list[PricedOffer]) -> list[PricedOffer]:
    """Enhedspriser kan kun sammenlignes i samme enhed: den, de fleste har, og helst kg."""
    units = [o.unit for o in offers]
    if not units:
        return []
    unit = max(dict.fromkeys(units), key=lambda u: (units.count(u), u == "kg"))
    return [o for o in offers if o.unit == unit]


def _nice_name(written: str, offer: str) -> str:
    """Navnet, som menuens varer står: butikkens stavemåde, når det er de samme ord."""
    twins = _twins(written, offer)
    if twins and len(twins) == len(_words(offer)):
        pairs = zip(_words(written), twins, strict=True)
        written = " ".join(a if a.casefold() == b.casefold() else b.lower() for a, b in pairs)
    return written[:1].lower() + written[1:] if written[1:].islower() else written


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


def _countable(
    want: Wanted, offers: list[PricedOffer], settings: PlanSettings, prices: PriceBook
) -> Wanted:
    """ "3 opvasketabs" er tre pakker, når varen hverken sælges i stk eller har en stykvægt."""
    if want.unit != "stk" or want.amount is None or not offers or piece_weight(want.name):
        return want
    item = _for_amount(want, offers, settings, prices)
    if item is not None and item.price is not None:
        return want
    return Wanted(want.name, packs=max(1, min(round(want.amount), MAX_PACKS)))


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
    *,
    want: Wanted | None = None,
    written: str = "",
) -> dict[str, Any]:
    """Pris eller skøn for én vare. Tomt, når varen ikke kan kendes."""
    lang = settings.language
    want = want or read(text)
    if want is None:
        return {}
    usable = [o for o in offers if o.rankable]
    mine = _closest(want.name, _of_store(usable, store))
    want = _countable(want, mine, settings, prices)
    unit_price: float | None = None
    unit: str | None = None
    nice = ""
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
                "until": offer_end_text(item.offer_ends, None, lang, short=True),
            }
            nice = _nice_name(want.name, item.offer_name or want.name)
            result["text"] = item.display.replace(item.name, nice)
            if want.unit == "stk" and unit != "stk":
                result["wrote"] = text  # "5 appelsiner" er blevet til et net på 1 kg
        elif item is not None and item.guess is not None and item.guess_source in _KNOWN:
            result = {"guess": item.guess}
    else:
        best = min(
            _one_unit(_packages(mine)),
            key=lambda o: o.unit_price or 0,
            default=None,
        )
        if best is not None and best.price is not None:
            unit_price, unit = best.unit_price, best.unit
            on_offer = best.offer.source == "publication"
            ends = best.offer.valid_until if on_offer else None
            nice = _nice_name(want.name, best.offer.name)
            need = Need(nice, None, None)
            result = {
                "price": round(best.price * want.packs, 2),
                "price_text": f"{best.offer.name} · {_money(best.price, lang)} kr.",
                "on_offer": on_offer,
                "ends": offer_end_text(ends, today, lang),
                "until": offer_end_text(ends, None, lang, short=True),
                "text": _buy_display(need, best, want.packs, lang),
            }
        else:
            size = package_size(want.name) or (1.0, "stk")
            estimate = prices.estimate(want.name, *size)
            if estimate.source in _KNOWN:
                result = {"guess": round(estimate.price * want.packs, 2)}
    if "text" in result and normalise_name(nice) != normalise_name(written or want.name):
        result["wrote"] = text
    note = _elsewhere(_closest(want.name, usable), store, unit_price, unit, lang)
    if note:
        result["elsewhere"] = note
    return result


def store_costs(
    want: Wanted,
    offers: list[PricedOffer],
    stores: Sequence[str],
    settings: PlanSettings,
    prices: PriceBook,
) -> dict[str, float]:
    """Hvad varen koster i hver butik, så priserne kan sammenlignes. ``stores`` navngiver dem.

    Med en mængde er det hele prisen, ellers enhedsprisen, og kun i samme enhed."""
    by_store: dict[str, list[PricedOffer]] = {}
    for offer in _closest(want.name, [o for o in offers if o.rankable]):
        name = offer.offer.business_name
        by_store.setdefault(next((s for s in stores if same_store(s, name)), name), []).append(
            offer
        )
    by_store = {store: _closest(want.name, mine) for store, mine in by_store.items()}
    want = _countable(want, [o for mine in by_store.values() for o in mine], settings, prices)
    if want.amount is not None:
        items = {store: _for_amount(want, m, settings, prices) for store, m in by_store.items()}
        return {s: i.price for s, i in items.items() if i is not None and i.price is not None}
    same = {id(o) for o in _one_unit([o for m in by_store.values() for o in _packages(m)])}
    found: dict[str, float] = {}
    for store, mine in by_store.items():
        unit_prices = [o.unit_price for o in mine if id(o) in same and o.unit_price is not None]
        if unit_prices:
            found[store] = min(unit_prices)
    return found


def share_out(
    costs: Mapping[str, Mapping[str, float]], stores: Sequence[str], max_stores: int = 0
) -> dict[str, str]:
    """Fordel varerne: {vare: butik}. ``stores`` er dem, I handler i alligevel, vigtigst først.

    En anden butik i nærheden kommer kun med, når mere end ``EXTRA_STORE_ITEMS`` varer er
    billigere dér; ellers er den ikke turen værd. Varer uden pris bliver i den første butik."""
    chosen = list(stores)
    while not max_stores or len(chosen) < max_stores:
        best: tuple[int, float, str] | None = None
        for other in sorted({s for c in costs.values() for s in c} - set(chosen)):
            saved = []
            for c in costs.values():
                mine = min((c[s] for s in chosen if s in c), default=None)
                if mine is not None and other in c and c[other] < mine:
                    saved.append(mine - c[other])
            if len(saved) > EXTRA_STORE_ITEMS and (
                best is None or (len(saved), sum(saved)) > best[:2]
            ):
                best = (len(saved), sum(saved), other)
        if best is None:
            break
        chosen.append(best[2])
    return {
        key: min((s for s in chosen if s in c), key=lambda s, c=c: c[s], default=chosen[0])
        for key, c in costs.items()
    }


_SPELL = {
    "da": (
        "Her er varer fra en dansk indkøbsliste. Ret KUN stavefejl. Skift aldrig til en anden "
        "vare, læg intet til, og fjern intet. Er en vare stavet rigtigt, så skriv den uændret. "
        'Svar kun med JSON på formen {{"det skrevne": "rettet"}}.\n{items}'
    ),
    "en": (
        "These are items from a shopping list. Fix ONLY spelling mistakes. Never change to "
        "another item, add nothing and remove nothing. If an item is spelled correctly, repeat "
        'it unchanged. Answer only with JSON like {{"as written": "fixed"}}.\n{items}'
    ),
}
_SAME_WORD = 0.7  # så meget skal rettelsen ligne det skrevne, ellers er det en anden vare


def spell_prompt(names: Sequence[str], language: str) -> str:
    listed = json.dumps(list(names), ensure_ascii=False)
    return _SPELL.get(language, _SPELL["en"]).format(items=listed)


def read_spelling(answer: str, names: Sequence[str]) -> dict[str, str]:
    """AI'ens svar: {det skrevne: rettet}. Alle ``names`` er med; uklare svar ændrer intet."""
    result = {name: name for name in names}
    start, end = answer.find("{"), answer.rfind("}")
    try:
        data = json.loads(answer[start : end + 1])
    except ValueError:
        return result
    if not isinstance(data, dict):
        return result
    answers = {" ".join(str(k).split()).casefold(): v for k, v in data.items()}
    for name in names:
        fixed = " ".join(str(answers.get(name.casefold()) or "").split())
        if fixed and SequenceMatcher(None, name.casefold(), fixed.casefold()).ratio() >= _SAME_WORD:
            result[name] = fixed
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
    place: Collection[str] = (),
    stores: Sequence[str] = (),
    spelled: Mapping[str, str] | None = None,
) -> tuple[dict[str, dict[str, Any]], bool]:
    """Slå varerne op: (nøgle, tekst, butik). Svarer med priserne, og om tilbuddene kunne hentes.

    Varerne i ``place`` fordeles mellem butikkerne, se ``share_out``. Butikken, prisen gælder,
    står i ``at`` (tom: den billigste i nærheden). Varer, der slet ikke findes, får ``unknown``
    med navnet. ``spelled`` er rettede stavemåder, der søges på i stedet."""
    from .service import _fill_gaps, _open_market  # undgå ring-import

    spelled = spelled or {}
    wants: dict[str, Wanted] = {}
    written: dict[str, str] = {}
    for key, text, _ in items:
        if (want := read(text)) is None:
            continue
        fixed = spelled.get(want.name, want.name)
        written[key] = want.name
        wants[key] = replace(want, name=fixed)
    names = {key: want.name for key, want in wants.items()}
    offers: dict[str, list[PricedOffer]] = {}
    # Her ved vi, hvilken butik varen købes i, så grænsen for antal butikker er ligegyldig.
    market = await _open_market(
        provider, location, replace(settings, max_stores=0), today, [], light=True, shelves=shelves
    )
    ok = bool(market.chains)
    if ok and names:
        wanted = list(dict.fromkeys(names.values()))
        try:
            offers = await market.book.lookup(wanted, keep=KEEP)
        except ProviderError:
            ok = False
        else:
            await _fill_gaps(market, wanted, offers, keep=KEEP)
    placed: dict[str, str] = {}
    if ok and place:
        base = list(stores) or [market.chains[0].business.name]  # ingen valgt: den nærmeste
        costs = {
            key: store_costs(
                wants[key], offers.get(normalise_name(names[key]), []), base, settings, prices
            )
            if key in wants
            else {}
            for key in place
        }
        placed = share_out(costs, base, settings.max_stores)
    found = {}
    for key, text, wanted_store in items:
        want = wants.get(key)
        store = placed.get(key, wanted_store)
        mine = offers.get(normalise_name(names.get(key, "")), [])
        found[key] = price_one(
            text, store, mine, settings, prices, today, want=want, written=written.get(key, "")
        )
        found[key]["at"] = store
        if want is not None and ok and not _closest(want.name, [o for o in mine if o.rankable]):
            found[key]["unknown"] = written[key]
    return found, ok
