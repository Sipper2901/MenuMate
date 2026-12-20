"""Hele forløbet: fra husstand og indstillinger til en menumate med indkøbsliste."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date

from .geo import Location, NearbyChain, nearby_chains
from .history import History, RepeatRules, same_dish
from .ingredients import DEFAULT_STAPLES, SMALL_UNITS, is_staple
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
from .shopping import ShoppingList, build_shopping_list

_LOGGER = logging.getLogger(__name__)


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
        history.entries = [
            e
            for e in history.entries
            if not (
                e.verdict is None
                and e.served_on >= start
                and any(e.served_on == p.day and same_dish(e.dish, p.dish.name) for p in previous)
            )
        ]

    # --- butikker inden for radius ------------------------------------------
    chains: list[NearbyChain] = []
    try:
        groceries = await provider.list_groceries(location)
        stores = await provider.find_stores(location, settings.radius_km, [b.id for b in groceries])
        chains = nearby_chains(
            location, groceries, stores, settings.radius_km, include_online=settings.include_online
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

    featured: list[FeaturedOffer] = []
    if chains:
        try:
            featured = await book.featured()
        except ProviderError as err:
            notes.append(f"Kunne ikke hente ugens billige varer ({err})")

    # --- retter fra AI'en ----------------------------------------------------
    children = tuple(sorted(p.age for p in portions.people if not p.is_adult))
    request = PlanRequest(
        dinners=settings.dinners,
        max_minutes=settings.max_minutes,
        adults=max(portions.adults, 1),
        children_ages=children,
        use_first=tuple(i.name for i in pantry.use_first(today))[:12],
        liked=tuple(history.liked_dishes())[:6],
        featured_offers=tuple(f.line() for f in featured[:12]),
        wishes=settings.wishes,
    )
    # Børnenes alder bruges til AI'en; navne og køn sendes aldrig.
    generation = await generate_dishes(
        ask,
        request,
        history,
        settings.rules,
        today,
        max_attempts=settings.max_attempts,
        extra_avoid=avoid_extra,
    )
    if not generation.dishes:
        detail = generation.last_error or "AI'en gav ingen brugbare retter"
        raise PlanError(f"Kunne ikke lave en menu: {detail}")
    if not generation.complete:
        notes.append(
            f"Kun {len(generation.dishes)} af {settings.dinners} retter levede op til kravene "
            f"efter {generation.attempts} forsøg"
        )

    planned = assign_days(generation.dishes, start)

    # --- tilbud og indkøbsliste ----------------------------------------------
    wanted: list[str] = []
    for dish in generation.dishes:
        for ingredient in dish.ingredients:
            if ingredient.unit in SMALL_UNITS or is_staple(ingredient.name, settings.staples):
                continue
            wanted.append(ingredient.name)
    offers = {}
    if chains and wanted:
        try:
            offers = await book.lookup(wanted)
        except ProviderError as err:
            notes.append(f"Kunne ikke hente tilbud til indkøbslisten ({err})")

    shopping = build_shopping_list(
        generation.dishes, portions.total_units, pantry, offers, staples=settings.staples
    )

    for dinner in planned:
        history.record_served(dinner.dish.name, dinner.day)
    history.prune(today)

    return PlanOutcome(
        dinners=planned,
        shopping=shopping,
        household=portions,
        chains=chains,
        generation=generation,
        notes=notes,
        created_on=today,
        featured=featured,
    )
