"""Hele forløbet: fra husstand og indstillinger til en menu med indkøbsliste."""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from datetime import date

from .ai_output import Dish
from .geo import Location, NearbyChain, nearby_chains
from .history import History, RepeatRules, same_dish
from .ingredients import DEFAULT_STAPLES, SMALL_UNITS, is_staple, normalise_name
from .models import Person
from .offerbook import FeaturedOffer, OfferBook
from .pantry import Pantry
from .planner import (
    AskFn,
    GenerationResult,
    PlannedDinner,
    PlanRequest,
    assign_days,
    generate_dishes,
)
from .portions import HouseholdPortions, household_portions
from .providers.base import OfferProvider, ProviderError
from .savings import DishCost, any_prices, choose_cheapest, price_dishes
from .shopping import ShoppingList, build_shopping_list
from .stores import (
    FAVORITE_HINTS,
    MIN_FAVORITE_ITEMS,
    StorePlan,
    plan_stores,
    same_store,
)

_LOGGER = logging.getLogger(__name__)

POOL_BATCH = 4  # så mange retter bedes der om ad gangen, når der laves en pulje
FEATURED_NORMAL = 12
FEATURED_SAVING = 20


class PlanError(Exception):
    """Der kunne ikke laves en menu. Teksten kan vises til brugeren."""


@dataclass(frozen=True, slots=True)
class PlanSettings:
    dinners: int = 7
    max_minutes: int = 45
    radius_km: float = 5.0
    include_online: bool = False
    use_app_price: bool = True
    wishes: str = ""
    rules: RepeatRules = field(default_factory=RepeatRules)
    staples: tuple[str, ...] = DEFAULT_STAPLES
    max_attempts: int = 3
    pool_factor: int = 1  # 1 = fra; 2-3 = lav så mange gange flere retter og vælg de billigste
    diets: tuple[str, ...] = ()
    spice: str = "none"
    max_stores: int = 0  # 0 = ingen grænse for, hvor mange butikker der handles i
    favorite_stores: tuple[str, ...] = ()  # 1-2 butikker, der altid skal være med


@dataclass(slots=True)
class PlanOutcome:
    dinners: list[PlannedDinner]
    shopping: ShoppingList
    household: HouseholdPortions
    chains: list[NearbyChain]
    generation: GenerationResult
    notes: list[str]
    created_on: date
    featured: list[FeaturedOffer] = field(default_factory=list)
    dish_costs: dict[str, DishCost] = field(default_factory=dict)  # nøglet på retnavn


@dataclass(slots=True)
class _Market:
    chains: list[NearbyChain]
    book: OfferBook
    featured: list[FeaturedOffer]
    stores: StorePlan = field(default_factory=StorePlan)
    extra_lines: int = 0  # hvor mange af ``featured`` der er ekstra tilbud fra faste butikker

    @property
    def prefer(self) -> frozenset[str]:
        return frozenset(self.stores.favorite_ids)


async def _open_market(
    provider: OfferProvider,
    location: Location,
    settings: PlanSettings,
    today: date,
    notes: list[str],
) -> _Market:
    """Find butikkerne inden for radius og ugens billige varer."""
    chains: list[NearbyChain] = []
    try:
        groceries = await provider.list_groceries(location)
        found = await provider.find_stores(location, settings.radius_km, [b.id for b in groceries])
        chains = nearby_chains(
            location, groceries, found, settings.radius_km, include_online=settings.include_online
        )
    except ProviderError as err:
        notes.append(f"Kunne ikke hente butikker, så menuen laves uden priser ({err})")
    if not chains and not notes:
        notes.append(
            f"Ingen dagligvarebutikker inden for {settings.radius_km:g} km, "
            "så menuen laves uden priser"
        )

    book = OfferBook(
        provider,
        location,
        [c.business.id for c in chains],
        today,
        use_app_price=settings.use_app_price,
    )
    plan = StorePlan()
    featured: list[FeaturedOffer] = []
    extra = 0
    if chains:
        everything: list[FeaturedOffer] | None
        try:
            everything = await book.featured_all()
        except ProviderError as err:
            notes.append(f"Kunne ikke hente ugens billige varer ({err})")
            everything = None
        prices: dict[str, dict[str, float]] = {}
        for item in everything or ():
            if item.priced.unit_price is not None:
                query_prices = prices.setdefault(item.query, {})
                query_prices[item.priced.offer.business_id] = item.priced.unit_price
        plan = plan_stores(
            chains, list(prices.values()), settings.favorite_stores, settings.max_stores
        )
        notes.extend(plan.notes)
        book = book.restricted(list(plan.allowed_ids), plan.favorite_ids)
        if everything is not None:
            featured = await book.featured()
            hints = await _favorite_hints(book, plan, featured)
            featured = [*hints, *featured]
            extra = len(hints)
    return _Market(chains, book, featured, plan, extra)


async def _favorite_hints(
    book: OfferBook, plan: StorePlan, featured: list[FeaturedOffer]
) -> list[FeaturedOffer]:
    """De faste butikkers egne billige varer ud over dem, der alligevel er billigst."""
    seen = {f.priced.offer.id for f in featured}
    hints: list[FeaturedOffer] = []
    for business_id in plan.favorite_ids:
        added = 0
        for item in await book.featured_for(business_id, 100):
            if added >= FAVORITE_HINTS:
                break
            if item.priced.offer.id not in seen:
                seen.add(item.priced.offer.id)
                hints.append(item)
                added += 1
    return hints


def _wanted(dishes: list[Dish], staples: tuple[str, ...]) -> list[str]:
    names: list[str] = []
    for dish in dishes:
        for ingredient in dish.ingredients:
            if ingredient.unit in SMALL_UNITS or is_staple(ingredient.name, staples):
                continue
            names.append(ingredient.name)
    return names


def _request(
    settings: PlanSettings,
    portions: HouseholdPortions,
    market: _Market,
    pantry: Pantry,
    history: History,
    today: date,
    *,
    count: int,
    saving: bool,
    extra_wishes: str = "",
) -> PlanRequest:
    # Børnenes alder bruges til AI'en; navne og køn sendes aldrig.
    children = tuple(sorted(p.age for p in portions.people if not p.is_adult))
    limit = (FEATURED_SAVING if saving else FEATURED_NORMAL) + market.extra_lines
    wishes = " ".join(w for w in (settings.wishes.strip(), extra_wishes.strip()) if w)
    return PlanRequest(
        dinners=count,
        max_minutes=settings.max_minutes,
        adults=max(portions.adults, 1),
        children_ages=children,
        use_first=tuple(i.name for i in pantry.use_first(today))[:12],
        liked=tuple(history.liked_dishes())[:6],
        featured_offers=tuple(f.line() for f in market.featured[:limit]),
        wishes=wishes,
        diets=settings.diets,
        spice=settings.spice,
        prefer_offers=saving and bool(market.featured),
        favorite_stores=market.stores.favorite_names,
        only_stores=market.stores.allowed_names if market.stores.restricted else (),
    )


async def _select_dishes(
    *,
    ask: AskFn,
    settings: PlanSettings,
    portions: HouseholdPortions,
    market: _Market,
    pantry: Pantry,
    history: History,
    today: date,
    count: int,
    avoid_extra: list[str],
    notes: list[str],
    extra_wishes: str = "",
) -> tuple[list[Dish], GenerationResult, dict, dict[str, DishCost]]:
    """Få ``count`` retter. I sparemodus laves en pulje, som prissættes, og de billigste vælges.

    Returnerer retterne, resultatet fra AI'en, de tilbud der blev slået op, og priserne.
    """
    saving = settings.pool_factor > 1 and bool(market.chains)
    pool = count * settings.pool_factor if saving else count
    request = _request(
        settings,
        portions,
        market,
        pantry,
        history,
        today,
        count=pool,
        saving=saving,
        extra_wishes=extra_wishes,
    )
    attempts = settings.max_attempts
    batch = None
    if saving:
        batch = POOL_BATCH
        attempts = max(attempts, math.ceil(pool / POOL_BATCH) + 2)
    generation = await generate_dishes(
        ask,
        request,
        history,
        settings.rules,
        today,
        max_attempts=attempts,
        extra_avoid=avoid_extra,
        batch_size=batch,
    )
    dishes = list(generation.dishes)
    if not dishes:
        detail = generation.last_error or "AI'en gav ingen brugbare retter"
        raise PlanError(f"Kunne ikke lave en menu: {detail}")
    if len(dishes) < count:
        notes.append(
            f"Kun {len(dishes)} af {count} retter levede op til kravene "
            f"efter {generation.attempts} forsøg"
        )

    offers: dict = {}
    if market.chains:
        wanted = _wanted(dishes, settings.staples)
        if wanted:
            try:
                offers = await market.book.lookup(wanted)
            except ProviderError as err:
                notes.append(f"Kunne ikke hente tilbud til indkøbslisten ({err})")

    costs = price_dishes(
        dishes,
        portions.total_units,
        pantry,
        offers,
        staples=settings.staples,
        prefer=market.prefer,
    )
    if saving and len(dishes) > count:
        if any_prices(costs):
            chosen = choose_cheapest(dishes, costs, count, favorites=market.stores.favorite_names)
            pool_total = sum(costs[d.name].estimated for d in dishes)
            average = pool_total / len(dishes) * len(chosen)
            picked = sum(costs[d.name].estimated for d in chosen)
            text = f"Sparemodus: valgte de {len(chosen)} billigste af {len(dishes)} retter"
            if average - picked >= 5:
                text += f" (ca. {round(average - picked):d} kr. billigere end et gennemsnit)"
            notes.append(text)
            dishes = chosen
        else:
            notes.append(
                "Sparemodus: der blev ikke fundet tilbud at sammenligne med, så de første "
                f"{count} retter blev valgt"
            )
            dishes = dishes[:count]
    elif len(dishes) > count:
        dishes = dishes[:count]
    return dishes, generation, offers, {d.name: costs[d.name] for d in dishes}


def _favorite_notes(shopping: ShoppingList, plan: StorePlan) -> list[str]:
    """Fortæl det, hvis en fast butik ikke fik så mange varer med, som der skulle være."""
    notes: list[str] = []
    for name in plan.favorite_names:
        count = sum(1 for item in shopping.to_buy if item.store and same_store(name, item.store))
        if count >= MIN_FAVORITE_ITEMS:
            continue
        if count == 0:
            notes.append(f"Ingen af ugens tilbud fra {name} passede til menuen")
        else:
            word = "vare" if count == 1 else "varer"
            notes.append(
                f"Der er kun {count} {word} fra {name} på listen, "
                "da der ikke var flere passende tilbud"
            )
    return notes


def _forget_unrated(history: History, dinners: list[PlannedDinner], start: date) -> None:
    """Fjern gamle, uvurderede poster for retter, der skiftes ud, og for dage, der ikke er gået."""
    history.entries = [
        e
        for e in history.entries
        if not (
            e.verdict is None
            and e.served_on >= start
            and any(e.served_on == p.day and same_dish(e.dish, p.dish.name) for p in dinners)
        )
    ]


async def make_plan(
    *,
    ask: AskFn,
    provider: OfferProvider,
    location: Location,
    persons: list[Person],
    pantry: Pantry,
    history: History,
    settings: PlanSettings,
    today: date,
    start: date | None = None,
    previous: list[PlannedDinner] | None = None,
) -> PlanOutcome:
    """Lav en ny menu. Ændrer ``history``: retterne noteres som sat på menuen."""
    if not persons:
        raise PlanError("Tilføj mindst én person i husstanden først")
    if settings.dinners < 1:
        raise PlanError("Antal aftensmåltider skal være mindst 1")

    start = start or today
    notes: list[str] = []
    portions = household_portions(persons, today)
    if portions.total_units <= 0:
        raise PlanError("Ingen i husstanden regnes som spisende")

    # En ny menu erstatter den gamle: fjern gamle, uvurderede poster for dage, der ikke er gået.
    avoid_extra: list[str] = []
    if previous:
        avoid_extra = [p.dish.name for p in previous]
        _forget_unrated(history, previous, start)

    market = await _open_market(provider, location, settings, today, notes)
    dishes, generation, offers, costs = await _select_dishes(
        ask=ask,
        settings=settings,
        portions=portions,
        market=market,
        pantry=pantry,
        history=history,
        today=today,
        count=settings.dinners,
        avoid_extra=avoid_extra,
        notes=notes,
    )
    planned = assign_days(dishes, start)
    shopping = build_shopping_list(
        dishes,
        portions.total_units,
        pantry,
        offers,
        staples=settings.staples,
        prefer=market.prefer,
        guarantee=MIN_FAVORITE_ITEMS,
    )
    notes.extend(_favorite_notes(shopping, market.stores))

    for dinner in planned:
        history.record_served(dinner.dish.name, dinner.day)
    history.prune(today)

    return PlanOutcome(
        dinners=planned,
        shopping=shopping,
        household=portions,
        chains=market.chains,
        generation=generation,
        notes=notes,
        created_on=today,
        featured=market.featured,
        dish_costs=costs,
    )


async def replace_dishes(
    *,
    ask: AskFn,
    provider: OfferProvider,
    location: Location,
    persons: list[Person],
    pantry: Pantry,
    history: History,
    settings: PlanSettings,
    today: date,
    current: list[PlannedDinner],
    days: list[date],
    wishes: str = "",
) -> PlanOutcome:
    """Skift retterne på nogle dage ud med nye. De øvrige dage og deres retter røres ikke.

    De gamle retter foreslås ikke igen, og indkøbslisten og priserne regnes om for hele menuen.
    """
    if not persons:
        raise PlanError("Tilføj mindst én person i husstanden først")
    chosen_days = [d for d in dict.fromkeys(days) if any(p.day == d for p in current)]
    if not chosen_days:
        raise PlanError("Ingen af de valgte dage har en ret på menuen")

    notes: list[str] = []
    portions = household_portions(persons, today)
    if portions.total_units <= 0:
        raise PlanError("Ingen i husstanden regnes som spisende")

    removed = [p for p in current if p.day in chosen_days]
    _forget_unrated(history, removed, min(chosen_days))

    market = await _open_market(provider, location, settings, today, notes)
    new_dishes, generation, offers, _ = await _select_dishes(
        ask=ask,
        settings=settings,
        portions=portions,
        market=market,
        pantry=pantry,
        history=history,
        today=today,
        count=len(removed),
        avoid_extra=[p.dish.name for p in current],
        notes=notes,
        extra_wishes=wishes,
    )

    # Nye retter overtager de gamle retters dage, i samme rækkefølge.
    replacements = {p.day: dish for p, dish in zip(removed, new_dishes, strict=False)}
    planned = [
        PlannedDinner(p.day, replacements.get(p.day, p.dish))
        for p in sorted(current, key=lambda x: x.day)
    ]
    all_dishes = [p.dish for p in planned]

    # Tilbud til de beholdte retter, hvis de ikke allerede er slået op.
    if market.chains:
        missing = [
            n for n in _wanted(all_dishes, settings.staples) if normalise_name(n) not in offers
        ]
        if missing:
            try:
                offers.update(await market.book.lookup(missing))
            except ProviderError as err:
                notes.append(f"Kunne ikke hente tilbud til indkøbslisten ({err})")

    shopping = build_shopping_list(
        all_dishes,
        portions.total_units,
        pantry,
        offers,
        staples=settings.staples,
        prefer=market.prefer,
        guarantee=MIN_FAVORITE_ITEMS,
    )
    notes.extend(_favorite_notes(shopping, market.stores))
    all_costs = price_dishes(
        all_dishes,
        portions.total_units,
        pantry,
        offers,
        staples=settings.staples,
        prefer=market.prefer,
    )
    for day, dish in replacements.items():
        history.record_served(dish.name, day)
    history.prune(today)

    return PlanOutcome(
        dinners=planned,
        shopping=shopping,
        household=portions,
        chains=market.chains,
        generation=generation,
        notes=notes,
        created_on=today,
        featured=market.featured,
        dish_costs={d.name: all_costs[d.name] for d in all_dishes if d.name in all_costs},
    )
