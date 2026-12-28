"""Gennemgå indkøbslisten med AI: forkerte varer, dubletter, bedre søgeord og billigere valg.

AI'en foreslår kun varer. Den ser ingen priser og må ikke skrive nogen: koden slår priserne op
bagefter og smider forslag væk, der ikke er billigere, eller som ikke passer til kosten. Intet
ændres, før brugeren siger ja, og det oprindelige valg huskes (``Ingredient.was``)."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import date
from typing import Any

from .ai_output import Dish, extract_json
from .aisles import classify
from .allergy import prompt_line as allergy_line
from .avoid import avoided_in
from .diet import violation as diet_violation
from .geo import Location
from .i18n import msg
from .ingredients import clean_name, is_staple, normalise_name
from .names import never_same, same_item
from .planner import AskFn, PlannedDinner
from .pricebook import PriceBook
from .progress import report
from .providers.base import OfferProvider, ProviderError, Shelf
from .service import PlanError, PlanSettings, _open_market
from .shopping import Need, ShoppingItem, ShoppingList, choose_offer, typical_price
from .title_check import missing_from_title

KINDS = {
    "same": "same",
    "duplicate": "same",
    "dublet": "same",
    "cheaper": "cheaper",
    "substitute": "cheaper",
    "billigere": "cheaper",
    "wrong": "wrong",
    "forkert": "wrong",
    "search": "search",
    "søg": "search",
}
MAX_SUGGESTIONS = 10
MIN_SAVING = 3.0  # så meget skal en erstatning spare, før den er værd at foreslå
MAX_NAME = 40
_MONEY = re.compile(r"\d+(?:[.,]\d+)?\s*(?:kr\b|kroner|dkk|,-)|\bkr\.?\s*\d", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class Suggestion:
    kind: str  # "same" | "cheaper" | "wrong" | "search"
    item: str  # varen på listen, som den hed først
    to: str = ""
    reason: str = ""
    price: float | None = None  # prisen nu (eller skønnet)
    new_price: float | None = None  # slået op af koden
    product: str = ""  # varen i butikken: den forkerte, eller den, der er fundet
    store: str = ""
    offer_id: str = ""
    dishes: tuple[str, ...] = ()

    @property
    def id(self) -> str:
        return "|".join((self.kind, normalise_name(self.item), normalise_name(self.to)))

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind,
            "item": self.item,
            "to": self.to,
            "reason": self.reason,
            "price": self.price,
            "new_price": self.new_price,
            "product": self.product,
            "store": self.store,
            "offer_id": self.offer_id,
            "dishes": list(self.dishes),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Suggestion:
        return cls(
            kind=str(data["kind"]),
            item=str(data["item"]),
            to=str(data.get("to") or ""),
            reason=str(data.get("reason") or ""),
            price=data.get("price"),
            new_price=data.get("new_price"),
            product=str(data.get("product") or ""),
            store=str(data.get("store") or ""),
            offer_id=str(data.get("offer_id") or ""),
            dishes=tuple(str(d) for d in data.get("dishes") or ()),
        )


def using(dishes: list[Dish], item: str) -> list[Dish]:
    key = normalise_name(item)
    return [d for d in dishes if any(normalise_name(i.match_name) == key for i in d.ingredients)]


def swap_item(dish: Dish, item: str, to: str) -> Dish:
    """Retten med ``to`` i stedet for ``item``. Det første valg huskes."""
    key = normalise_name(item)
    return replace(
        dish,
        ingredients=tuple(
            replace(i, name=to, name_da="", was=i.was or i.match_name)
            if normalise_name(i.match_name) == key
            else i
            for i in dish.ingredients
        ),
    )


def undo_swap(dish: Dish, item: str) -> Dish:
    key = normalise_name(item)
    return replace(
        dish,
        ingredients=tuple(
            replace(i, name=i.was, was="") if i.was and normalise_name(i.match_name) == key else i
            for i in dish.ingredients
        ),
    )


def build_review_prompt(
    items: list[ShoppingItem], dishes: list[Dish], settings: PlanSettings
) -> str:
    lang = settings.language
    lines = [msg(lang, "review_intro")]
    for item in items:
        names = ", ".join(d.name for d in using(dishes, item.name)) or "-"
        product = item.offer_name or msg(lang, "review_no_product")
        lines.append(
            msg(lang, "review_line", item=item.name, amount=item.display, product=product, d=names)
        )
    if settings.avoid:
        lines.append(msg(lang, "prompt_avoid_items", items=", ".join(settings.avoid)))
    if allergy := allergy_line(settings.allergies, lang):
        lines.append(allergy)
    if settings.diets:
        lines.append(msg(lang, "review_diets", diets=", ".join(settings.diets)))
    lines.append(msg(lang, "review_rules"))
    return "\n".join(lines)


def parse_review(text: str, items: list[ShoppingItem]) -> list[Suggestion]:
    """Læs svaret. Alt, der ikke handler om en vare på listen, springes over."""
    data = extract_json(text)
    if isinstance(data, Mapping):
        data = next((v for v in data.values() if isinstance(v, list)), [])
    known = {normalise_name(i.name): i for i in items}
    found: dict[str, Suggestion] = {}
    for raw in data if isinstance(data, list) else ():
        if not isinstance(raw, Mapping):
            continue
        kind = KINDS.get(str(raw.get("type") or raw.get("kind") or "").strip().casefold())
        item = known.get(normalise_name(same_item(clean_name(str(raw.get("item") or "")))))
        if kind is None or item is None or normalise_name(item.name) in found:
            continue
        to = same_item(clean_name(str(raw.get("to") or "")))[:MAX_NAME].strip().lower()
        if kind != "wrong" and (
            not re.search(r"[a-zæøå]{2}", to) or normalise_name(to) == normalise_name(item.name)
        ):
            continue
        reason = " ".join(str(raw.get("reason") or "").split())[:160]
        if _MONEY.search(reason):
            reason = ""  # AI'en kender ikke priserne, så et beløb er gættet
        found[normalise_name(item.name)] = Suggestion(
            kind, item.name, "" if kind == "wrong" else to, reason
        )
    return list(found.values())[:MAX_SUGGESTIONS]


def _allowed(s: Suggestion, dishes: list[Dish], settings: PlanSettings) -> bool:
    """Må varen være i de retter, den skal bruges i?"""
    if never_same(s.item, s.to) or is_staple(s.to, settings.staples):
        return False
    if classify(s.item) != classify(s.to):
        return False  # kartofler er ikke en erstatning for kød, selv om de er billigere
    for dish in dishes:
        changed = swap_item(dish, s.item, s.to)
        # "Kartoffelsuppe" skal stadig have kartofler i sig
        before = missing_from_title(dish.name, [i.match_name for i in dish.ingredients])
        after = missing_from_title(dish.name, [i.match_name for i in changed.ingredients])
        if set(after) - set(before):
            return False
        if diet_violation(changed, settings.diets, settings.language):
            return False
        if avoided_in(changed, settings.avoid) or settings.unsafe(changed):
            return False
    return True


async def review_list(
    *,
    ask: AskFn,
    provider: OfferProvider,
    location: Location,
    settings: PlanSettings,
    today: date,
    dinners: list[PlannedDinner],
    shopping: ShoppingList,
    prices: PriceBook,
    shelves: tuple[Shelf, ...] = (),
) -> list[Suggestion]:
    """Spørg AI'en, og kontrollér hvert forslag i kode."""
    lang = settings.language
    items = shopping.to_buy
    if not items:
        raise PlanError(msg(lang, "review_empty"))
    dishes = [d.dish for d in dinners if not d.is_leftovers]
    report("review", items=len(items))
    try:
        raw = parse_review(await ask(build_review_prompt(items, dishes, settings)), items)
    except ValueError as err:
        raise PlanError(msg(lang, "review_unreadable")) from err
    by_name = {normalise_name(i.name): i for i in items}

    checked: list[Suggestion] = []
    to_price: list[Suggestion] = []
    for s in raw:
        item = by_name[normalise_name(s.item)]
        used = using(dishes, s.item)
        s = replace(
            s,
            dishes=tuple(d.name for d in used),
            price=item.price if item.price is not None else typical_price(item),
        )
        if s.kind == "wrong":
            if item.offer_id and item.offer_name:
                checked.append(
                    replace(
                        s,
                        product=item.offer_name,
                        store=item.store or "",
                        offer_id=item.offer_id,
                    )
                )
            continue
        if s.kind == "search":
            if item.price is None:
                to_price.append(s)
            continue
        if not used or not _allowed(s, used, settings):
            continue
        if s.kind == "same" and normalise_name(s.to) in by_name:
            checked.append(s)
        else:  # en "dublet" af noget, der ikke er på listen, er bare en anden vare
            to_price.append(replace(s, kind="cheaper"))

    if to_price:
        market = await _open_market(
            provider, location, settings, today, [], light=True, shelves=shelves
        )
        offers: dict = {}
        if market.chains:
            try:
                offers = await market.book.lookup([s.to for s in to_price])
            except ProviderError:
                offers = {}
        for s in to_price:
            item = by_name[normalise_name(s.item)]
            choice = choose_offer(
                Need(s.to, item.amount, item.unit),
                offers.get(normalise_name(s.to), []),
                prefer=market.prefer,
            )
            if choice is None:
                continue
            offer, total, _ = choice
            if s.kind == "cheaper" and (s.price or 0) - total < MIN_SAVING:
                continue
            checked.append(
                replace(
                    s,
                    new_price=round(total, 2),
                    product=offer.offer.name,
                    store=offer.offer.business_name,
                )
            )
    order = {"wrong": 0, "same": 1, "search": 2, "cheaper": 3}
    return sorted(checked, key=lambda s: (order[s.kind], -((s.price or 0) - (s.new_price or 0))))
