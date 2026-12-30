"""Hele forløbet: fra husstand og indstillinger til en menu med indkøbsliste."""

from __future__ import annotations

import logging
import math
from collections.abc import Collection, Iterable
from dataclasses import dataclass, field, replace
from datetime import date, datetime, time, timedelta
from typing import Any

from .ai_output import Dish
from .aisles import classify
from .allergy import violation as allergy_violation
from .diet import Diet
from .geo import Location, NearbyChain, nearby_chains
from .history import History, RepeatRules, Verdict, same_dish
from .i18n import DEFAULT_LANGUAGE, msg
from .ingredients import DEFAULT_STAPLES, SMALL_UNITS, is_staple, normalise_name
from .matcher import name_matches
from .milk import apply_milk
from .models import Person, PricedOffer
from .names import apply_same
from .offerbook import FeaturedOffer, OfferBook, worth_mentioning
from .packs import MEAT_PACKS_KG
from .pantry import Pantry
from .planner import (
    AskFn,
    GenerationResult,
    PlannedDinner,
    PlanRequest,
    assign_days,
    fit_to_days,
    generate_dishes,
    leftovers_source,
    menu_days,
    time_limits,
    with_leftovers,
)
from .portions import HouseholdPortions, day_units, household_portions
from .preferences import Preference, apply_preferences
from .pricebook import PriceBook
from .progress import report
from .providers.base import OfferProvider, ProviderError, Shelf
from .recipes import pick_own
from .savings import DishCost, any_prices, apply_final_list, choose_cheapest, price_dishes
from .season import in_season
from .shopping import ShoppingList, build_shopping_list
from .stores import (
    FAVORITE_HINTS,
    MIN_EXTRA_STORE_ITEMS,
    MIN_FAVORITE_ITEMS,
    StorePlan,
    main_store,
    plan_stores,
    same_store,
    stores_line,
)
from .thaw import dish_needs, earliest_day, longest
from .themes import can_check, fits, needs_animal
from .useup import all_first, choose_home, used_from
from .why import reasons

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
    language: str = DEFAULT_LANGUAGE  # "da" eller "en": noter, fejl, indkøbsliste og AI
    organic: str = "off"  # "off" | "prefer" | "only"
    detail: str = "normal"  # "normal" | "detailed"
    preferred: tuple[Preference, ...] = ()  # "mælk = skummælk": de udgaver, I altid køber
    weekdays: tuple[int, ...] = ()  # de ugedage, der skal laves mad (0 = mandag); tom = alle
    leftovers: str = "off"  # en stor ret med rester dagen efter: "off", "random" eller "0"-"6"
    milk: str = "none"  # den mælk, I plejer at bruge, se ``milk.MILKS``
    avoid: tuple[str, ...] = ()  # ting, der ikke må være i maden, fx "svampe"
    allergies: tuple[str, ...] = ()  # må aldrig være i maden, se ``allergy``
    favorites: tuple[str, ...] = ()  # bruges gerne tit
    always: tuple[str, ...] = ()  # bruges i alle retter, hvor det passer
    seasoning: str = "normal"  # hvor krydret (smag), for sig fra chili-styrken
    # Anden tid end ``max_minutes`` på nogle ugedage: ((ugedag, minutter), ...), 0 = mandag
    day_minutes: tuple[tuple[int, int], ...] = ()
    own_recipes: tuple[Dish, ...] = ()  # jeres egne opskrifter, se ``recipes``
    own_count: int = 0  # så mange af dem kommer højst på en ny menu
    # Opskrifter lagt på en dag ved siden af menuen, med mængderne ganget ud (se ``cookbook``)
    extras: tuple[Dish, ...] = ()

    # Kortere tid på bestemte datoer, fx travle dage fra kalenderen: ((dato, minutter), ...)
    date_minutes: tuple[tuple[date, int], ...] = ()
    soft_avoid: tuple[str, ...] = ()  # lært af bedømmelserne, se ``taste``
    meat_packs: tuple[float, ...] = MEAT_PACKS_KG  # bakker med kød i kg
    max_cold: int | None = None  # højst så mange kolde retter; None = ingen grænse
    skip_dates: tuple[date, ...] = ()  # dage uden aftensmad, fx juleaften
    taken_dates: tuple[date, ...] = ()  # dage, I selv har aftalt: gæster eller noget fra fryseren
    batch: tuple[int, int] | None = None  # (ugedag, måltider): lav altid ekstra til fryseren
    # Lært af «Gennemgå med AI»: varer, der ikke er den rigtige, og bedre navne at søge på
    blocked: tuple[tuple[str, tuple[str, ...]], ...] = ()
    search_as: tuple[tuple[str, str], ...] = ()
    now: datetime | None = None  # til at regne ud, hvad der når at tø op; None = regn ikke
    dinner_time: time | None = None
    freezer_first: bool = False  # skal det i fryseren også bruges først?
    stock_repeat: bool = True  # må en ret komme igen, når den bruger noget fra lageret?
    in_season: bool = True  # brug gerne frugt og grønt, der er i sæson i Danmark
    kitchen: tuple[str, ...] = ()  # køkkenmaskiner, fx "ovn", "Ooni Koda 16"
    feedback: tuple[str, ...] = ()  # det, I har sagt om tidligere retter, se ``feedback``
    themes: tuple[tuple[int, str], ...] = ()  # faste dage: ((ugedag, "pizza"), ...)
    weekly: tuple[tuple[str, int], ...] = ()  # hver uge mindst: (("fisk", 1), ("kylling", 2))
    food_waste: tuple[str, ...] = ()  # nedsatte varer med kort dato, AI'en gerne må bruge
    use_up: bool = False  # hele menuen skal laves af det, der er hjemme, se ``useup``

    def limit_for(self, day: date) -> int:
        """Hvor lang tid retten den dag højst må tage."""
        usual = dict(self.day_minutes).get(day.weekday(), self.max_minutes)
        busy = dict(self.date_minutes).get(day)
        return min(usual, busy) if busy is not None else usual

    def theme_for(self, day: date) -> str:
        """Det, dagen fast skal være, fx "pizza". Tom, når kokken selv bestemmer."""
        return dict(self.themes).get(day.weekday(), "")

    def adapt(self, dish: Dish) -> Dish:
        """Retten med jeres mælk, jeres foretrukne varer og ét navn pr. vare."""
        own = apply_preferences(apply_milk(dish, self.milk, self.language), self.preferred)
        changed = apply_same(own, keep=(p.preferred for p in self.preferred))
        # En byttet vare må ikke gøre en sikker ret farlig, fx mandelmælk ved nøddeallergi.
        return dish if self.unsafe(changed) and not self.unsafe(dish) else changed

    def unsafe(self, dish: Dish) -> str | None:
        """Hvorfor nogen ikke tåler retten, ellers None."""
        return allergy_violation(dish, self.allergies, self.language) if self.allergies else None

    def season(self, day: date) -> tuple[str, ...]:
        """Det i sæson den dag, uden det I ikke vil have eller ikke tåler."""
        if not self.in_season:
            return ()
        avoid = (*self.avoid, *self.soft_avoid)
        return in_season(day.month, self.language, avoid, self.allergies)

    @property
    def count(self) -> int:
        """Antal retter: én pr. valgt ugedag, ellers antal aftensmåltider."""
        return len(self.weekdays) if self.weekdays else self.dinners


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
    main_store: str | None = None  # butikken, hvor varer uden tilbud købes
    # Retter fra sparemodus-puljen, der ikke kom på menuen: andre forslag, man kan bytte til
    # uden at spørge AI'en igen. None = uændret (fx når listen bare regnes om).
    spares: list[Spare] | None = None
    why: dict[str, list[str]] = field(default_factory=dict)  # retnavn -> hvorfor den er valgt


@dataclass(frozen=True, slots=True)
class Spare:
    """En ret, der ikke blev valgt, med den skønnede pris fra puljen."""

    dish: Dish
    estimated: float
    on_offer: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "dish": self.dish.to_dict(),
            "estimated": self.estimated,
            "on_offer": list(self.on_offer),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Spare:
        return cls(
            dish=Dish.from_dict(data["dish"]),
            estimated=float(data.get("estimated") or 0.0),
            on_offer=tuple(data.get("on_offer") or ()),
        )


MAX_SPARES = 12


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
    *,
    light: bool = False,
    shelves: tuple[Shelf, ...] = (),
) -> _Market:
    """Find butikkerne inden for radius og ugens billige varer.

    Med ``light`` springes listen over af ugens billige varer til AI'en over, når den ikke skal
    bruges (fx når en dag får flere gæster, og der ikke laves nye retter)."""
    lang = settings.language
    chains: list[NearbyChain] = []
    report("stores", radius=f"{settings.radius_km:g}")
    try:
        groceries = await provider.list_groceries(location)
        found = await provider.find_stores(location, settings.radius_km, [b.id for b in groceries])
        chains = nearby_chains(
            location, groceries, found, settings.radius_km, include_online=settings.include_online
        )
    except ProviderError as err:
        notes.append(msg(lang, "stores_failed", err=err))
    if not chains and not notes:
        notes.append(msg(lang, "no_stores", radius=f"{settings.radius_km:g}"))
    if chains:
        report("offers", stores=len(chains))

    book = OfferBook(
        provider,
        location,
        [c.business.id for c in chains],
        today,
        use_app_price=settings.use_app_price,
        organic=settings.organic,
        shelves={
            c.business.id: (shelf, c.business.name, c.nearest_store)
            for shelf in shelves
            for c in chains
            if shelf.covers(c.business.name)
        },
        lean="low_fat" in settings.diets,
        blocked=dict(settings.blocked),
        search_as=dict(settings.search_as),
    )
    plan = StorePlan()
    featured: list[FeaturedOffer] = []
    extra = 0
    if chains:
        everything: list[FeaturedOffer] | None = None
        # Priserne bruges kun til at vælge butikker, så uden en grænse er de ikke nødvendige.
        if not light or settings.max_stores:
            try:
                everything = await book.featured_all()
            except ProviderError as err:
                notes.append(msg(lang, "featured_failed", err=err))
        prices: dict[str, dict[str, float]] = {}
        for item in everything or ():
            if item.priced.unit_price is not None:
                query_prices = prices.setdefault(item.query, {})
                query_prices[item.priced.offer.business_id] = item.priced.unit_price
        plan = plan_stores(
            chains, list(prices.values()), settings.favorite_stores, settings.max_stores, lang
        )
        notes.extend(plan.notes)
        book = book.restricted(list(plan.allowed_ids), plan.favorite_ids)
        if everything is not None and not light:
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


def _day(portions: HouseholdPortions, d: PlannedDinner) -> float:
    return day_units(
        portions, extra_adults=d.extra_adults, extra_children=d.extra_children, absent=d.absent
    )


def cooking_units(dinners: list[PlannedDinner], portions: HouseholdPortions) -> dict[date, float]:
    """Voksenportioner, der skal laves pr. madlavningsdag. Restedage lægges oven i den dag, retten
    blev lavet, og har selv 0."""
    units = {d.day: (0.0 if d.is_leftovers else _day(portions, d)) for d in dinners}
    for d in dinners:
        if d.freeze and not d.is_leftovers:
            units[d.day] = round(units[d.day] + d.freeze * portions.total_units, 2)
    for d in dinners:
        if d.leftovers_from is not None and not d.frozen and d.leftovers_from in units:
            units[d.leftovers_from] = round(units[d.leftovers_from] + _day(portions, d), 2)
    return units


def _cooking(
    dinners: list[PlannedDinner], portions: HouseholdPortions, settings: PlanSettings
) -> tuple[list[Dish], dict[str, float]]:
    """Retterne, der skal laves (ikke restedage), og portioner for dem, der afviger fra normalen.

    Opskrifter ved siden af menuen (fx en dessert) er med; deres mængder er allerede ganget ud."""
    units = cooking_units(dinners, portions)
    cooked: dict[Dish, float] = {}
    for d in dinners:
        if not d.is_leftovers:  # den samme ret på to dage laves til begge dages antal
            cooked[d.dish] = round(cooked.get(d.dish, 0.0) + units[d.day], 4)
    special = {
        dish.name: count
        for dish, count in cooked.items()
        if abs(count - portions.total_units) > 1e-9
    }
    extras = [settings.adapt(d) for d in settings.extras]
    special.update({d.name: 1.0 for d in extras})
    return [*cooked, *extras], special


def _wanted(dishes: list[Dish], staples: tuple[str, ...]) -> list[str]:
    names: list[str] = []
    for dish in dishes:
        for ingredient in dish.ingredients:
            if ingredient.unit in SMALL_UNITS or is_staple(ingredient.match_name, staples):
                continue
            names.append(ingredient.match_name)
    return names


def _pool_limits(limits: list[int], count: int) -> tuple[tuple[int, int], ...]:
    """Grænserne for de retter, der bedes om. I sparemodus bedes om flere; så ganges de op."""
    if not limits:
        return ()
    factor = max(1, round(count / len(limits)))
    return tuple((m, n * factor) for m, n in time_limits(limits))


def _varied(settings: PlanSettings, days: list[date]) -> bool:
    """Er tiden forskellig på de dage? Ellers bruges den gamle fordeling af retterne."""
    return len({settings.limit_for(d) for d in days}) > 1


def _slow_notes(settings: PlanSettings, dinners: list[PlannedDinner]) -> list[str]:
    """Retter, der tager længere tid, end der er sat af den dag."""
    lang = settings.language
    names = (
        ["mandag", "tirsdag", "onsdag", "torsdag", "fredag", "lørdag", "søndag"]
        if lang == "da"
        else ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    )
    notes = []
    for p in dinners:
        limit = settings.limit_for(p.day)
        if not p.is_leftovers and p.dish.minutes > limit:
            notes.append(
                msg(
                    lang,
                    "too_slow_for_day",
                    dish=p.dish.name,
                    minutes=p.dish.minutes,
                    day=names[p.day.weekday()],
                    limit=limit,
                )
            )
    return notes


def waste_first(planned: list[PlannedDinner], waste: tuple[str, ...]) -> list[PlannedDinner]:
    """Læg retter med madspild på de første to dage, for varerne har kort dato."""
    if any(p.is_leftovers for p in planned):
        return planned

    def uses(p: PlannedDinner) -> bool:
        return any(name_matches(i.match_name, w) for i in p.dish.ingredients for w in waste)

    result = sorted(planned, key=lambda p: p.day)
    for late in range(2, len(result)):
        early = next((i for i in range(2) if not uses(result[i])), None)
        if early is None:
            break
        if uses(result[late]):
            a, b = result[early], result[late]
            result[early], result[late] = replace(a, dish=b.dish), replace(b, dish=a.dish)
    return result


def thaw_later(
    planned: list[PlannedDinner], pantry: Pantry, settings: PlanSettings
) -> list[PlannedDinner]:
    """Flyt retter med noget fra fryseren til den første dag, det når at tø op i køleskabet.

    Retten bytter plads med en senere ret, der kan laves nu. Dagenes tidsgrænser holdes."""
    if settings.now is None or any(p.is_leftovers for p in planned):
        return planned

    def ready(dish: Dish) -> date:
        hours = longest(dish_needs(dish, pantry))
        if not hours or settings.now is None:
            return date.min
        return earliest_day(settings.now, hours, settings.dinner_time)

    result = sorted(planned, key=lambda p: p.day)
    for i, early in enumerate(result):
        if ready(early.dish) <= early.day:
            continue
        for j in range(i + 1, len(result)):
            late = result[j]
            if (
                ready(early.dish) <= late.day
                and ready(late.dish) <= early.day
                and early.dish.minutes <= max(settings.limit_for(late.day), late.dish.minutes)
                and late.dish.minutes <= max(settings.limit_for(early.day), early.dish.minutes)
            ):
                result[i], result[j] = (
                    replace(early, dish=late.dish),
                    replace(late, dish=early.dish),
                )
                break
    return result


# Findes i næsten alle retter, så de siger ikke noget om, at retten bruger lageret op.
_EVERYWHERE = ("løg", "hvidløg", "rødløg", "citron", "smør", "mælk")


def ageing(pantry: Pantry, today: date, settings: PlanSettings) -> tuple[str, ...]:
    """Ting på lageret, der bliver for gamle: friske varer og alt med en udløbsdato."""
    return tuple(
        i.name
        for i in pantry.use_first(today, freezer=settings.freezer_first)
        if normalise_name(i.name) not in _EVERYWHERE
        and (i.expires or i.frozen or classify(i.name) in ("produce", "meat_fish", "dairy"))
    )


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
    limits: list[int] | None = None,
    must: str = "",
) -> PlanRequest:
    # Børnenes alder bruges til AI'en; navne og køn sendes aldrig.
    children = tuple(sorted(p.age for p in portions.people if not p.is_adult))
    limit = (FEATURED_SAVING if saving else FEATURED_NORMAL) + market.extra_lines
    wishes = " ".join(w for w in (settings.wishes.strip(), extra_wishes.strip()) if w)
    hints = worth_mentioning(
        market.featured[:limit],
        tuple(i.name for i in pantry.use_first(today, freezer=settings.freezer_first)),
    )
    if settings.use_up:  # her er det lageret og ikke tilbuddene, retterne skal bygges over
        hints = []
        wishes = " ".join(w for w in (msg(settings.language, "use_up_wish"), wishes) if w)
    offers = tuple(f.line() for f in hints if f.on_offer)
    return PlanRequest(
        dinners=count,
        max_minutes=max(limits) if limits else settings.max_minutes,
        time_limits=_pool_limits(limits, count) if limits else (),
        adults=max(portions.adults, 1),
        children_ages=children,
        use_first=tuple(
            pantry.prompt_items(today, settings.language, freezer=settings.freezer_first)
        ),
        freezer=()
        if settings.freezer_first
        else tuple(pantry.in_freezer(today, settings.language)),
        stock=ageing(pantry, today, settings) if settings.stock_repeat else (),
        liked=tuple(history.liked_dishes())[:6],
        featured_offers=offers,
        regular_prices=tuple(f.line() for f in hints if not f.on_offer),
        staples=settings.staples,
        wishes=wishes,
        diets=settings.diets,
        spice=settings.spice,
        prefer_offers=saving and bool(offers),
        favorite_stores=market.stores.favorite_names,
        only_stores=market.stores.allowed_names if market.stores.restricted else (),
        language=settings.language,
        organic=settings.organic,
        detail=settings.detail,
        avoid=settings.avoid,
        allergies=settings.allergies,
        favorites=settings.favorites,
        always=settings.always,
        seasoning=settings.seasoning,
        soft_avoid=settings.soft_avoid,
        max_cold=settings.max_cold,
        food_waste=settings.food_waste,
        kitchen=settings.kitchen,
        feedback=settings.feedback,
        season=settings.season(today),
        must=must,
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
    limits: list[int] | None = None,
    prices: PriceBook | None = None,
    spares: list[Spare] | None = None,
    recent: list[str] | None = None,
    must: str = "",
) -> tuple[list[Dish], GenerationResult, dict, dict[str, DishCost]]:
    """Få ``count`` retter. I sparemodus laves en pulje, som prissættes, og de billigste vælges.

    Returnerer retterne, resultatet fra AI'en, de tilbud der blev slået op, og priserne. De retter
    fra puljen, der ikke blev valgt, lægges i ``spares`` (billigste først). Med ``must`` skal alle
    retterne være det, fx "pizza".
    """
    lang = settings.language
    # Egne opskrifter først; AI'en laver resten.
    own = pick_own(
        [
            r
            for r in settings.own_recipes
            if (not must or fits(r, must, lang)) and not settings.unsafe(settings.adapt(r))
        ],
        min(settings.own_count, count),
        # Jeres egen pizza må gerne komme igen hver fredag, medmindre nogen ikke kan lide den.
        history=_dislikes(history) if must else history,
        rules=settings.rules,
        today=today,
        max_minutes=max(limits) if limits else settings.max_minutes,
        diets=settings.diets,
        avoid=settings.avoid,
        exclude=avoid_extra + ([] if must else recent or []),
        language=lang,
    )
    if own:
        notes.append(msg(lang, "own_used", n=len(own)))
        if limits:
            limits = list(limits)
            for dish in own:
                roomy = [x for x in limits if x >= dish.minutes]
                if roomy:
                    limits.remove(min(roomy))
        avoid_extra = avoid_extra + [d.name for d in own]
    count -= len(own)
    if count <= 0:
        dishes = [settings.adapt(d) for d in own]
        return await _price_only(dishes, settings, portions, market, pantry, notes, prices)
    saving = settings.pool_factor > 1 and (settings.use_up or bool(market.chains))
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
        limits=limits,
        must=must,
    )
    report("target", count=count, pool=pool, home=settings.use_up)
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
        recent=recent,
        enough=max(count, pool - 1) if saving else None,
        rescue=(count, PlanError),
    )
    if generation.cut_short:
        notes.append(msg(lang, "ai_cut_short", n=len(generation.dishes)))
    dishes = [settings.adapt(d) for d in generation.dishes]
    if not dishes and not own:
        detail = generation.last_error or msg(lang, "no_usable_dishes")
        raise PlanError(msg(lang, "menu_failed", detail=detail))
    if len(dishes) < count:
        notes.append(
            msg(lang, "few_dishes", n=len(dishes), count=count, attempts=generation.attempts)
        )

    own_dishes = [settings.adapt(d) for d in own]
    offers: dict = {}
    if market.chains:
        # Egne opskrifter skal også have ugens tilbud, ikke kun skøn.
        wanted = _wanted(dishes + own_dishes, settings.staples)
        if wanted:
            report("prices", dishes=len(dishes) + len(own_dishes), items=len(set(wanted)))
            try:
                offers = await market.book.lookup(wanted)
            except ProviderError as err:
                notes.append(msg(lang, "offers_failed", err=err))
            else:
                await _fill_gaps(market, wanted, offers)

    costs = price_dishes(
        dishes,
        portions.total_units,
        # Ellers ville alt med noget fra fryseren vinde på at være gratis
        pantry if settings.freezer_first else pantry.without_freezer(),
        offers,
        staples=settings.staples,
        prefer=market.prefer,
        language=lang,
        prices=prices,
        packs=settings.meat_packs,
    )
    if settings.use_up and len(dishes) > count:
        report("home", n=count, total=len(dishes))
        chosen = choose_home(
            dishes,
            count,
            pantry,
            portions.total_units,
            staples=settings.staples,
            language=lang,
            packs=settings.meat_packs,
        )
        if spares is not None:
            rest = [d for d in dishes if d not in chosen]
            spares.extend(
                Spare(d, costs[d.name].estimated, costs[d.name].on_offer) for d in rest[:MAX_SPARES]
            )
        dishes = chosen
    elif saving and len(dishes) > count:
        if any_prices(costs):
            report("cheapest", n=count, total=len(dishes))
            chosen = choose_cheapest(dishes, costs, count, favorites=market.stores.favorite_names)
            pool_total = sum(costs[d.name].estimated for d in dishes)
            average = pool_total / len(dishes) * len(chosen)
            picked = sum(costs[d.name].estimated for d in chosen)
            text = msg(lang, "saving_picked", n=len(chosen), total=len(dishes))
            if average - picked >= 5:
                text += msg(lang, "saving_cheaper", amount=round(average - picked))
            notes.append(text)
            if spares is not None:
                picked_names = {d.name for d in chosen}
                rest = [d for d in dishes if d.name not in picked_names]
                rest.sort(key=lambda d: costs[d.name].estimated)
                spares.extend(
                    Spare(d, costs[d.name].estimated, costs[d.name].on_offer)
                    for d in rest[:MAX_SPARES]
                )
            dishes = chosen
        else:
            notes.append(msg(lang, "saving_no_prices", count=count))
            dishes = dishes[:count]
    elif len(dishes) > count:
        dishes = dishes[:count]
    if own:
        dishes = own_dishes + dishes
        missing = [d for d in dishes if d.name not in costs]
        if missing:
            costs.update(
                price_dishes(
                    missing,
                    portions.total_units,
                    pantry,
                    offers,
                    staples=settings.staples,
                    prefer=market.prefer,
                    language=lang,
                    prices=prices,
                    packs=settings.meat_packs,
                )
            )
    return dishes, generation, offers, {d.name: costs[d.name] for d in dishes}


async def _price_only(
    dishes: list[Dish],
    settings: PlanSettings,
    portions: HouseholdPortions,
    market: _Market,
    pantry: Pantry,
    notes: list[str],
    prices: PriceBook | None,
) -> tuple[list[Dish], GenerationResult, dict, dict[str, DishCost]]:
    """Kun egne opskrifter: slå priserne op uden at spørge AI'en."""
    lang = settings.language
    offers: dict = {}
    if market.chains:
        wanted = _wanted(dishes, settings.staples)
        if wanted:
            report("prices", dishes=len(dishes), items=len(set(wanted)))
            try:
                offers = await market.book.lookup(wanted)
            except ProviderError as err:
                notes.append(msg(lang, "offers_failed", err=err))
            else:
                await _fill_gaps(market, wanted, offers)
    costs = price_dishes(
        dishes,
        portions.total_units,
        pantry,
        offers,
        staples=settings.staples,
        prefer=market.prefer,
        language=lang,
        prices=prices,
        packs=settings.meat_packs,
    )
    generation = GenerationResult()
    generation.complete = True
    return dishes, generation, offers, {d.name: costs[d.name] for d in dishes}


async def _fill_gaps(
    market: _Market, wanted: list[str], offers: dict, *, keep: int | None = None
) -> None:
    """Slå varerne uden fund op igen, billigste enhedspris først.

    Første opslag sorteres efter, hvor godt varen passer, og ugens aviser fylder meget. Butikkens
    faste priser (fx REMA 1000 og føtex) kan derfor blive skubbet ud. Et ekstra opslag for netop
    de varer finder ofte en normalpris, så varen ikke skal skønnes."""
    missing = [n for n in dict.fromkeys(wanted) if not offers.get(normalise_name(n))]
    if not missing:
        return
    try:
        found = await market.book.lookup(missing, cheapest_first=True, keep=keep)
    except ProviderError as err:
        _LOGGER.debug("Ekstra opslag efter normalpriser fejlede: %s", err)
        return
    for key, candidates in found.items():
        if candidates:
            offers[key] = candidates


def _favorite_notes(
    shopping: ShoppingList, plan: StorePlan, language: str = DEFAULT_LANGUAGE
) -> list[str]:
    """Fortæl det, hvis en fast butik ikke fik så mange varer med, som der skulle være."""
    notes: list[str] = []
    for name in plan.favorite_names:
        count = sum(
            1
            for item in shopping.to_buy
            if item.offer_id and item.store and same_store(name, item.store)
        )
        if count >= MIN_FAVORITE_ITEMS:
            continue
        if count == 0:
            notes.append(msg(language, "fav_none", name=name))
        else:
            notes.append(
                msg(language, "fav_one" if count == 1 else "fav_few", count=count, name=name)
            )
    return notes


def _final_list(
    dishes: list[Dish],
    portions: HouseholdPortions,
    pantry: Pantry,
    offers: dict[str, list[PricedOffer]],
    settings: PlanSettings,
    market: _Market,
    units: dict[str, float],
    notes: list[str],
    *,
    prices: PriceBook | None = None,
    today: date | None = None,
) -> tuple[ShoppingList, str | None, dict[str, DishCost]]:
    """Ugens indkøbsliste, butikken til varer uden tilbud og prisen pr. ret.

    Retternes priser fordeles ud fra den samlede liste, så dagene tilsammen giver det samme
    som prisen for hele indkøbet."""
    report("list")
    lang = settings.language
    if prices is not None and today is not None:
        prices.observe(offers, today)
    if today is not None and offers:
        for shelf in dict.fromkeys(s for s, _, _ in market.book.shelves.values()):
            note = shelf.note(today, lang)
            if note and note not in notes:
                notes.append(note)
    shopping = build_shopping_list(
        dishes,
        portions.total_units,
        pantry,
        offers,
        staples=settings.staples,
        prefer=market.prefer,
        guarantee=MIN_FAVORITE_ITEMS,
        language=lang,
        units=units,
        min_extra=MIN_EXTRA_STORE_ITEMS,
        prices=prices,
        packs=settings.meat_packs,
    )
    notes.extend(_favorite_notes(shopping, market.stores, lang))
    change = stores_line(
        market.stores, (i.business_id for i in shopping.to_buy if i.offer_id), lang
    )
    if change and change[0] in notes:
        notes[notes.index(change[0])] = change[1]
    shopping, main = _finish_list(shopping, market)
    costs = price_dishes(
        dishes,
        portions.total_units,
        pantry,
        offers,
        staples=settings.staples,
        prefer=market.prefer,
        language=lang,
        units=units,
        prices=prices,
        packs=settings.meat_packs,
    )
    costs = apply_final_list(
        costs,
        dishes,
        shopping,
        household_units=portions.total_units,
        units=units,
        staples=settings.staples,
    )
    return shopping, main, costs


def _finish_list(shopping: ShoppingList, market: _Market) -> tuple[ShoppingList, str | None]:
    """Giv varer uden tilbud en butik, så der kan laves én indkøbsliste pr. butik."""
    chosen = main_store(
        market.stores, market.chains, (i.business_id for i in shopping.to_buy if i.offer_id)
    )
    if chosen is None:
        return shopping, None
    return shopping.assign_store(chosen[0], chosen[1]), chosen[1]


def pantry_notes(
    pantry: Pantry,
    dishes: list[Dish],
    today: date,
    language: str = DEFAULT_LANGUAGE,
    *,
    freezer: bool = False,
) -> list[str]:
    """Fortæl, hvilke ting fra lageret der ikke kom med i menuen. Regnes ud, hver gang den vises."""
    names = [i.match_name for d in dishes for i in d.ingredients]
    unused = pantry.unused(today, names, freezer=freezer)
    if not unused or (len(unused) == len(pantry.use_first(today, freezer=freezer)) and not dishes):
        return []
    return [msg(language, "pantry_unused", items=", ".join(i.text(language) for i in unused[:12]))]


def _forget_unrated(history: History, dinners: list[PlannedDinner], start: date) -> None:
    """Fjern gamle, uvurderede poster for retter, der skiftes ud, og for dage, der ikke er gået."""
    history.entries = [
        e
        for e in history.entries
        if not (
            e.verdict is None
            and not e.has_feedback
            and e.served_on >= start
            and any(e.served_on == p.day and same_dish(e.dish, p.dish.name) for p in dinners)
        )
    ]


def _dislikes(history: History) -> History:
    return History([e for e in history.entries if e.verdict is Verdict.DISLIKE])


@dataclass(slots=True)
class _Chosen:
    """Retterne fra flere runder: faste dage, det til hver uge, og resten."""

    offers: dict = field(default_factory=dict)
    generation: GenerationResult = field(default_factory=GenerationResult)
    names: list[str] = field(default_factory=list)
    quota: dict[str, str] = field(default_factory=dict)  # retnavn -> det, I ville have
    own: int = 0

    def add(self, dishes: list[Dish], generation: GenerationResult, offers: dict) -> None:
        self.offers.update(offers)
        self.names += [d.name for d in dishes]
        self.own += sum(1 for d in dishes if d.own)
        total = self.generation
        total.dishes += generation.dishes
        total.rejected += generation.rejected
        total.attempts += generation.attempts
        total.last_error = generation.last_error or total.last_error
        total.complete = generation.complete


async def _themed(
    chosen: _Chosen, must: str, count: int, *, settings: PlanSettings, notes: list[str], **args: Any
) -> list[Dish]:
    """Retter, der skal være noget bestemt. Kan det ikke lade sig gøre, står det i noterne, og
    kokken vælger selv til de dage."""
    lang = settings.language
    own_notes: list[str] = []
    try:
        dishes, generation, offers, _ = await _select_dishes(
            settings=replace(settings, own_count=max(0, settings.own_count - chosen.own)),
            count=count,
            must=must,
            avoid_extra=[*args.pop("avoid_extra", []), *chosen.names],
            notes=own_notes,
            **args,
        )
    except PlanError as err:
        notes.append(msg(lang, "theme_failed", theme=must, err=err))
        return []
    chosen.add(dishes, generation, offers)
    if len(dishes) < count:
        notes.append(msg(lang, "theme_few", theme=must, n=len(dishes), count=count))
    return dishes


def _still_wanted(settings: PlanSettings, text: str, times: int, dishes: list[Dish]) -> int:
    """Hvor mange retter der mangler af noget, I gerne vil have hver uge.

    En kyllingesuppe tæller både som kylling og suppe. Kan koden ikke selv se, om en ret passer,
    tæller de andre retter ikke med."""
    meat_free = {Diet.VEGETARIAN, Diet.VEGAN} & {Diet(d) for d in settings.diets}
    if meat_free and needs_animal(text):
        return 0
    if not can_check(text):
        return times
    return max(0, times - sum(fits(d, text, settings.language) for d in dishes))


def _explain(
    dinners: list[PlannedDinner],
    settings: PlanSettings,
    pantry: Pantry,
    history: History,
    today: date,
    costs: dict[str, DishCost],
    quota: dict[str, str],
    themed: Collection[date],
) -> dict[str, list[str]]:
    return {
        p.dish.name: reasons(
            p.dish,
            pantry=pantry,
            history=history,
            today=today,
            on_offer=costs[p.dish.name].on_offer if p.dish.name in costs else (),
            theme=settings.theme_for(p.day) if p.day in themed else "",
            quota=quota.get(p.dish.name, ""),
            minutes=limit if (limit := settings.limit_for(p.day)) < settings.max_minutes else None,
            freezer_first=settings.freezer_first,
            language=settings.language,
        )
        for p in dinners
        if not p.is_leftovers
    }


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
    prices: PriceBook | None = None,
    shelves: tuple[Shelf, ...] = (),
) -> PlanOutcome:
    """Lav en ny menu. Ændrer ``history``: retterne noteres som sat på menuen."""
    if not persons:
        raise PlanError(msg(settings.language, "no_persons"))
    if settings.count < 1:
        raise PlanError(msg(settings.language, "dinners_min"))

    start = start or today
    notes: list[str] = []
    portions = household_portions(persons, today)
    if portions.total_units <= 0:
        raise PlanError(msg(settings.language, "nobody_eats"))
    if settings.use_up:
        if not pantry.items:
            raise PlanError(msg(settings.language, "use_up_empty"))
        pantry = all_first(pantry)
        settings = replace(
            settings, freezer_first=True, pool_factor=max(2, settings.pool_factor), food_waste=()
        )

    # De gamle retter må ikke foreslås igen. Historikken røres først, når den nye menu er klar,
    # så en menu, der ikke kan laves, ikke sletter noget.
    recent = [p.dish.name for p in previous or []]

    # En stor ret med rester dagen efter: der skal bruges én ret færre.
    days = menu_days(start, settings.count, settings.weekdays)
    skipped = [d for d in days if d in settings.skip_dates]
    days = [d for d in days if d not in settings.taken_dates]
    if skipped:
        days = [d for d in days if d not in settings.skip_dates]
        names = ", ".join(f"{d:%d.%m}" for d in skipped)
        notes.append(msg(settings.language, "skip_dates_note", days=names))
    if not days:
        raise PlanError(msg(settings.language, "skip_dates_all"))
    market = await _open_market(provider, location, settings, today, notes, shelves=shelves)
    factor = settings.pool_factor if market.chains or settings.use_up else 1
    report("plan", total=max(1, len(days) - (settings.leftovers != "off")) * max(1, factor))
    spares: list[Spare] = []
    chosen = _Chosen()
    common: dict[str, Any] = {
        "ask": ask,
        "portions": portions,
        "market": market,
        "pantry": pantry,
        "history": history,
        "today": today,
        "prices": prices,
        "spares": spares,
        "recent": recent,
    }

    # Faste dage først: de har hver deres krav og bliver liggende på dagen.
    fixed: dict[date, Dish] = {}
    groups: dict[str, list[date]] = {}
    for day in days:
        if settings.theme_for(day):
            groups.setdefault(settings.theme_for(day), []).append(day)
    for theme, at in groups.items():
        found = await _themed(
            chosen,
            theme,
            len(at),
            settings=settings,
            notes=notes,
            limits=[settings.limit_for(d) for d in at],
            **common,
        )
        fixed.update(fit_to_days(found, at, settings.limit_for))

    all_days = days
    big_day = leftovers_source(days, settings.leftovers, fixed=fixed) if len(days) > 1 else None
    days = [d for d in days if d not in fixed]
    count = len(days) - 1 if big_day else len(days)
    extra = msg(settings.language, "leftovers_wish") if big_day else ""
    cook_days = [d for d in days if not big_day or d != big_day + timedelta(days=1)]
    varied = _varied(settings, [d for d in all_days if d in cook_days or d in fixed])
    limits = sorted(settings.limit_for(d) for d in cook_days)

    # Så det, I gerne vil have hver uge. Det kan ligge på hvilken som helst af de andre dage.
    dishes: list[Dish] = []
    for must, times in settings.weekly:
        have = [*fixed.values(), *dishes]
        need = min(_still_wanted(settings, must, times, have), count - len(dishes))
        if need <= 0:
            continue
        found = await _themed(
            chosen,
            must,
            need,
            settings=settings,
            notes=notes,
            limits=limits[-need:] if varied else None,
            **common,
        )
        chosen.quota.update({d.name: must for d in found})
        dishes += found
        limits = limits[: len(limits) - len(found)]

    if count > len(dishes):
        rest, generation, offers, _ = await _select_dishes(
            settings=replace(settings, own_count=max(0, settings.own_count - chosen.own)),
            count=count - len(dishes),
            avoid_extra=list(chosen.names),
            notes=notes,
            extra_wishes=extra,
            limits=limits if varied else None,
            **common,
        )
        chosen.add(rest, generation, offers)
        dishes += rest
    offers = chosen.offers
    limit_for = settings.limit_for if varied else None
    if big_day and len(dishes) == count:
        planned = with_leftovers(dishes, days, big_day, limit_for)
    else:
        planned = assign_days(dishes, start, settings.weekdays, limit_for, days=days)
    if settings.food_waste and not varied:
        planned = waste_first(planned, settings.food_waste)
    planned = thaw_later(planned, pantry, settings)
    planned = sorted(
        [*planned, *(PlannedDinner(d, dish) for d, dish in fixed.items())], key=lambda p: p.day
    )
    if settings.batch:
        weekday, meals = settings.batch
        planned = [
            replace(p, freeze=meals) if p.day.weekday() == weekday and not p.is_leftovers else p
            for p in planned
        ]
    notes.extend(_slow_notes(settings, planned))
    cooked, units = _cooking(planned, portions, settings)
    if settings.extras and market.chains:
        missing = [n for n in _wanted(cooked, settings.staples) if normalise_name(n) not in offers]
        if missing:
            try:
                offers.update(await market.book.lookup(missing))
            except ProviderError as err:
                notes.append(msg(settings.language, "offers_failed", err=err))
            else:
                await _fill_gaps(market, missing, offers)
    shopping, main, costs = _final_list(
        cooked, portions, pantry, offers, settings, market, units, notes, prices=prices, today=today
    )

    if settings.use_up:
        used = len(used_from(cooked, pantry))
        text = msg(settings.language, "use_up_used", n=used, total=len(pantry.items))
        buy = len(shopping.to_buy)
        key = "use_up_buy_one" if buy == 1 else "use_up_buy" if buy else "use_up_buy_none"
        notes.insert(0, f"{text} {msg(settings.language, key, n=buy)}")

    why = _explain(planned, settings, pantry, history, today, costs, chosen.quota, fixed)

    # En ny menu erstatter den gamle: fjern gamle, uvurderede poster for dage, der ikke er gået.
    if previous:
        _forget_unrated(history, previous, start)
    for dinner in planned:
        if not dinner.is_leftovers:
            history.record_served(dinner.dish.name, dinner.day)
    history.prune(today)

    return PlanOutcome(
        dinners=planned,
        shopping=shopping,
        household=portions,
        chains=market.chains,
        generation=chosen.generation,
        notes=notes,
        created_on=today,
        featured=market.featured,
        dish_costs=costs,
        main_store=main,
        spares=spares,
        why=why,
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
    prices: PriceBook | None = None,
    max_minutes: int | None = None,
    shelves: tuple[Shelf, ...] = (),
    done: Collection[date] = (),
    unwanted: Iterable[str] = (),
) -> PlanOutcome:
    """Skift retterne på nogle dage ud med nye. De øvrige dage og deres retter røres ikke.

    De gamle retter foreslås ikke igen, og indkøbslisten og priserne regnes om for hele menuen.
    Med ``max_minutes`` må de nye retter højst tage så lang tid (fx en nem aften). Der købes ikke
    ind igen til dagene i ``done``: de er gået, eller maden er lavet. Retterne i ``unwanted``
    bliver heller ikke foreslået, fx det, gæsterne fik sidst.
    """
    if not persons:
        raise PlanError(msg(settings.language, "no_persons"))
    chosen_days = [d for d in dict.fromkeys(days) if any(p.day == d for p in current)]
    if not chosen_days:
        raise PlanError(msg(settings.language, "no_days"))

    notes: list[str] = []
    portions = household_portions(persons, today)
    if portions.total_units <= 0:
        raise PlanError(msg(settings.language, "nobody_eats"))

    removed = [p for p in current if p.day in chosen_days]
    # At bytte en ret er et ønske om noget nyt fra kokken: egne opskrifter vælges ikke her.
    settings = replace(settings, own_count=0)
    if max_minutes is not None:
        settings = replace(
            settings, max_minutes=min(max_minutes, settings.max_minutes), day_minutes=()
        )

    market = await _open_market(provider, location, settings, today, notes, shelves=shelves)
    report("plan", total=len(removed) * max(1, settings.pool_factor if market.chains else 1))
    chosen = _Chosen()
    replacements: dict[date, Dish] = {}
    kept = [p.dish for p in current if p.day not in chosen_days and not p.is_leftovers]
    common: dict[str, Any] = {
        "ask": ask,
        "portions": portions,
        "market": market,
        "pantry": pantry,
        "history": history,
        "today": today,
        "prices": prices,
    }
    old = [*(p.dish.name for p in current), *unwanted]
    left = [p.day for p in removed]
    themed: set[date] = set()
    # Uden et ønske følger en ny ret stadig den faste dag. Et ønske eller en nem aften går forud.
    if not wishes.strip() and max_minutes is None:
        for day in list(left):
            theme = settings.theme_for(day)
            if not theme:
                continue
            found = await _themed(
                chosen,
                theme,
                1,
                settings=settings,
                notes=notes,
                avoid_extra=old,
                limits=[settings.limit_for(day)],
                **common,
            )
            if found:
                replacements[day] = found[0]
                themed.add(day)
                left.remove(day)
        for must, times in settings.weekly:
            have = [*kept, *replacements.values()]
            need = min(_still_wanted(settings, must, times, have), len(left))
            # Er teksten for lang til at kontrollere, ved vi ikke, om det var den ret, der blev
            # byttet, så her vælger kokken frit.
            if need <= 0 or not can_check(must):
                continue
            days_for = left[:need]
            found = await _themed(
                chosen,
                must,
                need,
                settings=settings,
                notes=notes,
                avoid_extra=old,
                limits=[settings.limit_for(d) for d in days_for],
                **common,
            )
            chosen.quota.update({d.name: must for d in found})
            placed = fit_to_days(found, days_for, settings.limit_for)
            replacements.update(placed)
            left = [d for d in left if d not in placed]
    if left:
        new_dishes, generation, offers, _ = await _select_dishes(
            settings=settings,
            count=len(left),
            avoid_extra=[*old, *chosen.names],
            notes=notes,
            extra_wishes=wishes,
            limits=[settings.limit_for(d) for d in left],
            **common,
        )
        chosen.add(new_dishes, generation, offers)
        # Nye retter overtager de gamle retters dage, i samme rækkefølge. En restedag, der skiftes,
        # bliver en almindelig dag. Rester af en ret, der skiftes, bliver rester af den nye ret.
        if _varied(settings, left):
            replacements.update(fit_to_days(new_dishes, left, settings.limit_for))
        else:
            replacements.update(dict(zip(left, new_dishes, strict=False)))
    offers = chosen.offers
    planned = []
    for p in sorted(current, key=lambda x: x.day):
        if p.day in replacements:
            planned.append(replace(p, dish=replacements[p.day], leftovers_from=None, frozen=""))
        elif p.leftovers_from in replacements and not p.frozen:
            planned.append(replace(p, dish=replacements[p.leftovers_from]))
        else:
            planned.append(p)
    notes.extend(_slow_notes(settings, [p for p in planned if p.day in replacements]))
    all_dishes, units = _cooking([p for p in planned if p.day not in done], portions, settings)

    # Tilbud til de beholdte retter, hvis de ikke allerede er slået op.
    if market.chains:
        missing = [
            n for n in _wanted(all_dishes, settings.staples) if normalise_name(n) not in offers
        ]
        lang = settings.language
        if missing:
            try:
                offers.update(await market.book.lookup(missing))
            except ProviderError as err:
                notes.append(msg(lang, "offers_failed", err=err))
            else:
                await _fill_gaps(market, missing, offers)

    shopping, main, all_costs = _final_list(
        all_dishes,
        portions,
        pantry,
        offers,
        settings,
        market,
        units,
        notes,
        prices=prices,
        today=today,
    )
    why = _explain(
        [p for p in planned if p.day in replacements],
        settings,
        pantry,
        history,
        today,
        all_costs,
        chosen.quota,
        themed,
    )
    # Først nu røres historikken, og kun for de dage, der faktisk fik en ny ret. Kom der færre
    # nye retter end bedt om, beholder de gamle retter deres plads i historikken.
    replaced = [p for p in removed if p.day in replacements]
    if replaced:
        _forget_unrated(history, replaced, min(p.day for p in replaced))
    for day, dish in replacements.items():
        history.record_served(dish.name, day)
    history.prune(today)

    return PlanOutcome(
        dinners=planned,
        shopping=shopping,
        household=portions,
        chains=market.chains,
        generation=chosen.generation,
        notes=notes,
        created_on=today,
        featured=market.featured,
        dish_costs={d.name: all_costs[d.name] for d in all_dishes if d.name in all_costs},
        main_store=main,
        why=why,
    )


async def refresh_menu(
    *,
    provider: OfferProvider,
    location: Location,
    persons: list[Person],
    pantry: Pantry,
    settings: PlanSettings,
    today: date,
    current: list[PlannedDinner],
    generation: GenerationResult | None = None,
    prices: PriceBook | None = None,
    shelves: tuple[Shelf, ...] = (),
    done: Collection[date] = (),
) -> PlanOutcome:
    """Regn indkøbsliste og priser om for en menu, der allerede findes. AI'en bruges ikke.

    Bruges, når en dag får flere gæster, eller nogen ikke spiser med: retterne er de samme, men
    mængderne er det ikke, og tilbuddene kan vælges anderledes, når der skal købes mere eller
    mindre. Der købes ikke ind igen til dagene i ``done``: de er gået, eller maden er lavet.
    """
    if not current and not settings.extras:
        raise PlanError(msg(settings.language, "no_days"))
    lang = settings.language
    notes: list[str] = []
    portions = household_portions(persons, today)
    if portions.total_units <= 0:
        raise PlanError(msg(lang, "nobody_eats"))

    # Er der kommet nye foretrukne varer til, gælder de også for den menu, der er.
    planned = sorted(
        (replace(p, dish=settings.adapt(p.dish)) for p in current),
        key=lambda x: x.day,
    )
    dishes, units = _cooking([p for p in planned if p.day not in done], portions, settings)

    market = await _open_market(
        provider, location, settings, today, notes, light=True, shelves=shelves
    )
    offers: dict[str, list[PricedOffer]] = {}
    if market.chains:
        wanted = _wanted(dishes, settings.staples)
        if wanted:
            try:
                offers = await market.book.lookup(wanted)
            except ProviderError as err:
                notes.append(msg(lang, "offers_failed", err=err))
            else:
                await _fill_gaps(market, wanted, offers)

    shopping, main, costs = _final_list(
        dishes, portions, pantry, offers, settings, market, units, notes, prices=prices, today=today
    )
    return PlanOutcome(
        dinners=planned,
        shopping=shopping,
        household=portions,
        chains=market.chains,
        generation=generation or GenerationResult(complete=True),
        notes=notes,
        created_on=today,
        featured=market.featured,
        dish_costs=costs,
        main_store=main,
    )
