"""Sparemodus: prissæt en pulje af retter og vælg de billigste.

AI'en laver flere retter, end der skal bruges. Hver ret får en pris ud fra de tilbud, der er
fundet, og koden vælger de billigste, men ikke så mange af samme slags, at ugen bliver ensformig.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any

from .ai_output import Dish
from .ingredients import DEFAULT_STAPLES, normalise_name, to_base
from .matcher import collapse
from .models import PricedOffer
from .pantry import Pantry
from .pricebook import PriceBook
from .shopping import ShoppingItem, ShoppingList, build_shopping_list
from .similarity import protein_of
from .stores import MIN_FAVORITE_ITEMS, same_store


@dataclass(frozen=True, slots=True)
class DishCost:
    """Hvad en ret ca. koster at handle ind til, og hvad der er på tilbud."""

    name: str
    cost: float  # summen af de varer, der har en pris
    unpriced: int  # antal varer uden pris
    estimated: float  # ``cost`` plus et skøn for varerne uden pris
    on_offer: tuple[str, ...] = ()  # varer fra ugens aviser
    stores: tuple[str, ...] = ()
    store_items: tuple[tuple[str, int], ...] = ()  # antal varer pr. butik
    # (normaliseret varenavn, butik, "offer" = ugens avis, "regular" = fast pris i butikken)
    item_info: tuple[tuple[str, str, str], ...] = ()

    def status_of(self, key: str) -> tuple[str, str]:
        """(status, butik) for en vare i retten: "offer", "regular" eller "none"."""
        for name, store, kind in self.item_info:
            if name == key:
                return kind, store
        if any(normalise_name(n) == key for n in self.on_offer):
            return "offer", ""
        return "none", ""

    def items_at(self, store: str) -> int:
        """Hvor mange af rettens varer, der købes i en butik (navnet må være løst skrevet)."""
        return sum(n for name, n in self.store_items if same_store(store, name))

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "cost": self.cost,
            "unpriced": self.unpriced,
            "estimated": self.estimated,
            "on_offer": list(self.on_offer),
            "stores": list(self.stores),
            "store_items": dict(self.store_items),
            "item_info": [list(i) for i in self.item_info],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DishCost:
        return cls(
            name=str(data["name"]),
            cost=float(data.get("cost", 0.0)),
            unpriced=int(data.get("unpriced", 0)),
            estimated=float(data.get("estimated", data.get("cost", 0.0))),
            on_offer=tuple(data.get("on_offer", ())),
            stores=tuple(data.get("stores", ())),
            store_items=tuple((str(k), int(v)) for k, v in (data.get("store_items") or {}).items()),
            item_info=tuple((str(a), str(b), str(c)) for a, b, c in data.get("item_info") or ()),
        )


def apply_final_list(
    costs: dict[str, DishCost],
    dishes: list[Dish],
    shopping: ShoppingList,
    *,
    household_units: float | None = None,
    units: Mapping[str, float] | None = None,
    staples: tuple[str, ...] | list[str] = DEFAULT_STAPLES,
) -> dict[str, DishCost]:
    """Ret hver rets tilbudsmærker, så de passer til den indkøbsliste, der faktisk skal handles.

    Priserne i ``price_dishes`` er for hver ret alene, men der købes ind til hele ugen: 210 g
    gulerødder i én ret vælger en lille pakke til normalpris, mens ugens 1,1 kg gulerødder i alt
    vælger tilbuddet. Det er varen på den samlede liste, der står i kurven, så den afgør, hvad der
    markeres som tilbud under retten.

    Med ``household_units`` fordeles listens priser også ud på retterne (se ``allocate_costs``),
    så dagenes priser tilsammen er prisen for hele indkøbet.
    """
    final: dict[str, ShoppingItem] = {}
    for item in shopping.to_buy:
        key = normalise_name(item.name)
        current = final.get(key)
        if current is None or (item.on_offer and not current.on_offer):
            final[key] = item
    result: dict[str, DishCost] = {}
    for dish in dishes:
        cost = costs.get(dish.name)
        if cost is None:
            continue
        info: list[tuple[str, str, str]] = []
        for ingredient in dish.ingredients:
            key = normalise_name(ingredient.match_name)
            item = final.get(key)
            if item is None or not item.offer_id:
                continue
            entry = (key, item.store or "", "offer" if item.on_offer else "regular")
            if entry not in info:
                info.append(entry)
        on_offer = tuple(
            dict.fromkeys(final[key].name for key, _store, kind in info if kind == "offer")
        )
        stores = tuple(dict.fromkeys(store for _key, store, _kind in info if store))
        result[dish.name] = replace(
            cost, on_offer=on_offer, stores=stores or cost.stores, item_info=tuple(info)
        )
    if household_units is None:
        return result
    shares = allocate_costs(dishes, shopping, household_units, units=units, staples=staples)
    for name, (known, unpriced, guessed) in shares.items():
        if name in result:
            result[name] = replace(
                result[name],
                cost=round(known, 2),
                unpriced=unpriced,
                estimated=round(known + guessed, 2),
            )
    return result


def allocate_costs(
    dishes: list[Dish],
    shopping: ShoppingList,
    household_units: float,
    *,
    units: Mapping[str, float] | None = None,
    staples: tuple[str, ...] | list[str] = DEFAULT_STAPLES,
) -> dict[str, tuple[float, int, float]]:
    """Fordel indkøbslistens priser på retterne: (kendt pris, varer uden pris, skøn) pr. ret.

    En vare, flere retter bruger (fx 1,2 kg kartofler), deles efter hvor meget hver ret bruger.
    Ting fra lageret koster ingenting, og varer uden pris tæller med et skøn efter afdeling.
    Summen over retterne er derfor præcis ``ShoppingList.total_with_guess``."""
    from .shopping import aggregate_needs, typical_price  # undgå ring-import

    uses: dict[str, list[tuple[str, float | None, str | None]]] = {}
    for dish in dishes:
        for need in aggregate_needs([dish], household_units, staples=staples, units=units):
            uses.setdefault(normalise_name(need.name), []).append(
                (dish.name, need.amount, need.unit)
            )
    result: dict[str, list[float]] = {d.name: [0.0, 0.0, 0.0] for d in dishes}
    for item in shopping.to_buy:
        users = uses.get(normalise_name(item.name))
        if not users:
            continue
        same_unit = len({u for _n, _a, u in users}) == 1
        weights = [a if same_unit and a else 0.0 for _n, a, _u in users]
        total = sum(weights)
        if total <= 0:
            weights, total = [1.0] * len(users), float(len(users))
        for (name, _amount, _unit), weight in zip(users, weights, strict=True):
            share = weight / total
            if item.price is not None:
                result[name][0] += item.price * share
            else:
                result[name][1] += 1
                result[name][2] += typical_price(item) * share
    return {name: (v[0], int(v[1]), v[2]) for name, v in result.items()}


def _guess(shopping: ShoppingList, fallback: float | None) -> float:
    """Skøn for varerne uden pris: ``fallback`` pr. vare, ellers efter afdeling."""
    if fallback is not None:
        return shopping.unpriced * fallback
    return shopping.guessed_total


def _offer_sources(offers: dict[str, list[PricedOffer]]) -> dict[str, str]:
    return {p.offer.id: p.offer.source for candidates in offers.values() for p in candidates}


def price_dishes(
    dishes: list[Dish],
    household_units: float,
    pantry: Pantry,
    offers: dict[str, list[PricedOffer]],
    *,
    staples: tuple[str, ...] | list[str] = DEFAULT_STAPLES,
    fallback: float | None = None,
    prefer: frozenset[str] = frozenset(),
    language: str = "da",
    units: Mapping[str, float] | None = None,
    prices: PriceBook | None = None,
    packs: tuple[float, ...] | None = None,
) -> dict[str, DishCost]:
    """Pris for hver ret for sig, nøglet på retnavnet.

    Varer uden pris tæller med et skøn (``fallback`` pr. vare, ellers en normalpris efter mængde,
    se ``pricebook``), så en ret ikke virker billig, bare fordi dens
    varer ikke blev fundet. Tidligere blev gennemsnittet af de fundne priser brugt, men det er
    tilbud på kød og fisk, så et bundt gulerødder kunne blive skønnet til 80 kr.
    """
    lists = {
        dish.name: build_shopping_list(
            [dish],
            household_units,
            pantry,
            offers,
            staples=staples,
            prefer=prefer,
            language=language,
            units=units,
            prices=prices,
            **({"packs": packs} if packs else {}),
        )
        for dish in dishes
    }
    sources = _offer_sources(offers)

    costs: dict[str, DishCost] = {}
    for name, shopping in lists.items():
        cost = shopping.estimated_total
        unpriced = shopping.unpriced
        on_offer = tuple(
            dict.fromkeys(
                item.name
                for item in shopping.to_buy
                if item.offer_id and sources.get(item.offer_id) == "publication"
            )
        )
        stores = tuple(dict.fromkeys(i.store for i in shopping.to_buy if i.store))
        store_items = tuple(Counter(i.store for i in shopping.to_buy if i.store).items())
        item_info = tuple(
            (
                normalise_name(i.name),
                i.store or "",
                "offer" if sources.get(i.offer_id or "") == "publication" else "regular",
            )
            for i in shopping.to_buy
            if i.offer_id
        )
        costs[name] = DishCost(
            name=name,
            cost=round(cost, 2),
            unpriced=unpriced,
            estimated=round(cost + _guess(shopping, fallback), 2),
            on_offer=on_offer,
            stores=stores,
            store_items=store_items,
            item_info=item_info,
        )
    return costs


def main_ingredient(dish: Dish) -> str:
    """Rettens hovedingrediens: hovedproteinet (kylling, laks ...), ellers den tungeste vare.

    Proteinet går forud, så tre kyllingeretter med kartofler ikke regnes for tre forskellige
    retter, bare fordi kartoflerne vejer mest."""
    protein = protein_of(dish)
    if protein:
        return protein
    best: tuple[float, str] | None = None
    for ingredient in dish.ingredients:
        base = to_base(ingredient.amount, ingredient.unit)
        weight = base.value if base is not None and base.unit == "kg" else 0.0
        if best is None or weight > best[0]:
            best = (weight, ingredient.match_name)
    return collapse(normalise_name(best[1])) if best else collapse(normalise_name(dish.name))


def choose_cheapest(
    dishes: list[Dish],
    costs: dict[str, DishCost],
    count: int,
    *,
    max_same_main: int | None = None,
    favorites: tuple[str, ...] = (),
    min_favorite_items: int = MIN_FAVORITE_ITEMS,
) -> list[Dish]:
    """De ``count`` billigste retter, men højst ``max_same_main`` med samme hovedingrediens.

    Rækkefølgen i AI'ens svar afgør, hvem der vinder ved samme pris. Mangler der retter efter
    begrænsningen, fyldes der op med de billigste af resten. Har brugeren faste butikker, byttes
    de dyreste retter ud med retter, der bruger butikkens tilbud, til der er mindst
    ``min_favorite_items`` varer fra hver (hvis puljen har så mange).
    """
    if count >= len(dishes):
        return list(dishes)
    cap = max_same_main or max(1, math.ceil(count / 3))
    order = sorted(range(len(dishes)), key=lambda i: (costs[dishes[i].name].estimated, i))
    chosen: list[int] = []
    per_main: dict[str, int] = {}
    for i in order:
        if len(chosen) >= count:
            break
        key = main_ingredient(dishes[i])
        if per_main.get(key, 0) >= cap:
            continue
        per_main[key] = per_main.get(key, 0) + 1
        chosen.append(i)
    for i in order:
        if len(chosen) >= count:
            break
        if i not in chosen:
            chosen.append(i)
    if favorites:
        chosen = _cover_favorites(
            dishes, costs, order, chosen, cap, favorites=favorites, minimum=min_favorite_items
        )
    return [dishes[i] for i in sorted(chosen)]


def favorite_items(dishes: list[Dish], costs: dict[str, DishCost], store: str) -> int:
    """Hvor mange varer retterne tilsammen køber i en butik."""
    return sum(costs[d.name].items_at(store) for d in dishes if d.name in costs)


def _cover_favorites(
    dishes: list[Dish],
    costs: dict[str, DishCost],
    order: list[int],
    chosen: list[int],
    cap: int,
    *,
    favorites: tuple[str, ...],
    minimum: int,
) -> list[int]:
    def at(i: int, store: str) -> int:
        return costs[dishes[i].name].items_at(store)

    def total(indices: list[int], store: str) -> int:
        return sum(at(i, store) for i in indices)

    chosen = list(chosen)
    hopeless: set[str] = set()
    for _ in range(len(chosen) * len(favorites) + 1):
        short = [f for f in favorites if f not in hopeless and total(chosen, f) < minimum]
        if not short:
            break
        store = short[0]
        # Den dyreste valgte ret, der ikke selv leverer varer fra en fast butik, må vige.
        droppable = sorted(
            (i for i in chosen if all(at(i, f) == 0 for f in favorites)),
            key=lambda i: -costs[dishes[i].name].estimated,
        )
        candidates = [i for i in order if i not in chosen and at(i, store) > 0]
        if not droppable or not candidates:
            hopeless.add(store)
            continue
        out = droppable[0]
        rest = [i for i in chosen if i != out]
        main_counts = Counter(main_ingredient(dishes[i]) for i in rest)
        fitting = [
            i for i in candidates if main_counts[main_ingredient(dishes[i])] < cap
        ] or candidates
        # Flest varer fra butikken; ved lighed den billigste (``order`` er sorteret på pris).
        best = max(fitting, key=lambda i: (at(i, store), -order.index(i)))
        if at(best, store) <= 0:
            hopeless.add(store)
            continue
        chosen = [*rest, best]
    return chosen


def any_prices(costs: dict[str, DishCost]) -> bool:
    """Er der overhovedet fundet en pris? Ellers kan retterne ikke vælges på pris."""
    return any(c.cost > 0 for c in costs.values())
