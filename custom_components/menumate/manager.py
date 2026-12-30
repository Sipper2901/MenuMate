"""Samler tilstand og handlinger for MenuMate i Home Assistant."""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import time
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import replace
from datetime import date, datetime, timedelta
from datetime import time as clock
from typing import Any

from aiohttp import ClientError, ClientTimeout
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.loader import IntegrationNotLoaded, async_get_loaded_integration
from homeassistant.util import dt as dt_util

from . import mates, post
from .adjust_ha import AdjustMixin
from .ailog_ha import AiLogMixin
from .allergy_ha import AllergyMixin
from .backup_ha import BackupMixin
from .barmate_ha import BarMateMixin
from .books_ha import BooksMixin
from .const import (
    ACTION_APPROVE,
    ACTION_SWAP_PRICIEST,
    CONF_AI_ENTITY,
    CONF_APPROVE_FIRST,
    CONF_AUTO_CONSUME,
    CONF_AVOID,
    CONF_BATCH_DAY,
    CONF_BOUGHT_TO_PANTRY,
    CONF_BUDGET,
    CONF_BUSY_CALENDARS,
    CONF_CHEF_NAME,
    CONF_COLD_MAX,
    CONF_DAY_MINUTES,
    CONF_DETAIL,
    CONF_DIETS,
    CONF_DINNER_TIME,
    CONF_DINNERS,
    CONF_DISLIKE_FOREVER,
    CONF_DISLIKE_WEEKS,
    CONF_EASY_MINUTES,
    CONF_EXPIRY_DAYS,
    CONF_EXTERNAL_LIST,
    CONF_EXTERNAL_WRITE,
    CONF_FAVORITE_STORES,
    CONF_FAVORITES,
    CONF_FREEZER_FIRST,
    CONF_HISTORY_DAYS,
    CONF_IN_SEASON,
    CONF_INCLUDE_ONLINE,
    CONF_LANGUAGE,
    CONF_LEFTOVERS_DAY,
    CONF_MAX_MINUTES,
    CONF_MAX_STORES,
    CONF_MEAT_PACKS,
    CONF_MENU_DAYS,
    CONF_MILK,
    CONF_NOTIFY,
    CONF_NOTIFY_TARGET,
    CONF_ORGANIC,
    CONF_OWN_COUNT,
    CONF_PERSONS,
    CONF_POOL_FACTOR,
    CONF_PREFERRED,
    CONF_RADIUS,
    CONF_REMA_PRICES,
    CONF_REPEAT_WEEKS,
    CONF_SEASONING,
    CONF_SKIP_DATES,
    CONF_SPICE,
    CONF_STAPLES,
    CONF_START_LEAD,
    CONF_STOCK_REPEAT,
    CONF_STORE_ORDER,
    CONF_TOWN,
    CONF_USE_APP_PRICE,
    CONF_WISHES,
    DEFAULT_DINNERS,
    DEFAULT_DISLIKE_WEEKS,
    DEFAULT_EASY_MINUTES,
    DEFAULT_EXPIRY_DAYS,
    DEFAULT_MAX_MINUTES,
    DEFAULT_OWN_COUNT,
    DEFAULT_POOL_FACTOR,
    DEFAULT_RADIUS_KM,
    DEFAULT_REPEAT_WEEKS,
    DEFAULT_START_LEAD,
    DOMAIN,
    EVENT_PLAN_FAILED,
    EVENT_PLAN_READY,
    MAX_BUDGET,
    MAX_MINUTES,
    MIN_MINUTES,
    RESET_PARTS,
    SEASONINGS,
    STORAGE_VERSION,
    WEEKDAYS,
)
from .cookbook_ha import CookbookMixin
from .engine.aisles import NAMES, classify, parse_order
from .engine.archive import Archive, ArchivedDinner, valid_keep_days
from .engine.avoid import format_avoid, parse_avoid
from .engine.budget import Ledger, MealCost, Purchase, price_meal
from .engine.busy import busy_days
from .engine.chef import MAX_NAME, ROTATE_SECONDS, PhraseBag, chef_name
from .engine.cold import DEFAULT_MAX_COLD, is_cold
from .engine.diet import valid_diets, valid_spice
from .engine.doneness import core_temps
from .engine.fridge import FridgeDish
from .engine.geo import Location
from .engine.history import History, RepeatRules, same_dish
from .engine.i18n import msg, valid_language
from .engine.ingredients import (
    DEFAULT_STAPLES,
    clean_name,
    format_amount,
    ingredient_text,
    normalise_name,
    to_base,
)
from .engine.lists import (
    Row,
    build_rows,
    group_by_store,
    looks_like_ours,
    manual_key,
    split_store,
)
from .engine.matcher import name_matches
from .engine.message import split_message
from .engine.milk import milk_name, other_milks, swap_milk, valid_milk
from .engine.mirror import (
    ListItem,
    Mirrored,
    Wanted,
    claim_new_items,
    foreign_items,
    mirror_text,
    plan_mirror,
)
from .engine.models import Person, Verdict
from .engine.nutrition import dish_nutrition
from .engine.packs import format_packs, is_meat_tray, parse_packs
from .engine.pantry import (
    Pantry,
    PantryItem,
    Use,
    consume,
    parse_pantry_text,
    split_commas,
    split_pantry_text,
    step_pantry_item,
)
from .engine.planner import (
    DEFAULT_SKIP_DATES,
    PlannedDinner,
    next_monday,
    parse_skip_dates,
    rest_of_week,
)
from .engine.portions import MAX_GUESTS, day_units, household_portions
from .engine.preferences import (
    Preference,
    parse_preferences,
    prompt_line,
    remove_preference,
    set_preference,
)
from .engine.pricebook import PriceBook
from .engine.progress import PHASES, listening
from .engine.providers.base import OfferProvider, ProviderError, Shelf
from .engine.providers.tjek_mcp import HttpResponse, McpClient, TjekMcpProvider
from .engine.rema import REMA_URL, RemaPrices
from .engine.savings import DishCost
from .engine.service import (
    PlanError,
    PlanOutcome,
    PlanSettings,
    Spare,
    cooking_units,
    make_plan,
    pantry_notes,
    refresh_menu,
    replace_dishes,
)
from .engine.shopping import ShoppingItem, ShoppingList, offer_end_text
from .engine.steps import scaled_steps
from .engine.stores import (
    COMMON_CHAINS,
    MAX_FAVORITES,
    clean_favorites,
    same_store,
    store_choices,
)
from .engine.taste import Learned, learned_dislikes
from .engine.themes import MAX_THEME
from .engine.title_check import missing_from_steps, missing_from_title
from .engine.units import price_offer
from .engine.why import keyed
from .extras import ExtrasMixin
from .feedback_ha import FeedbackMixin, OwnPurchaseMixin
from .freezer_ha import FreezerMixin
from .guests_ha import GuestsMixin
from .instore_ha import StoreNoticeMixin
from .kitchen_ha import KitchenMixin
from .list_ha import NoticeMixin, OwnPriceMixin
from .mates_ha import MatesMixin
from .party_ha import PartyMixin
from .receipt_ha import ReceiptMixin
from .rema_app import RemaAppMixin
from .retry_ha import RetryMixin
from .review_ha import ReviewMixin
from .salling_ha import SallingMixin
from .share_ha import ShareMixin
from .smart_ha import SmartMixin
from .spare_ha import SpareMixin
from .spend_ha import SpendMixin
from .stock_ha import StockMixin
from .targets import notify_targets
from .undo_ha import UndoMixin
from .voice_ha import VoiceMixin
from .weeks_ha import WeeksMixin

MAX_FAVORITE_ITEMS = 30
MEAT_REST_DAYS = 3  # frisk kød, der er tilovers, regnes for holdbart så mange dage

_LOGGER = logging.getLogger(__name__)

HTTP_TIMEOUT = ClientTimeout(total=30)
MAX_WISHES = 255  # tegn i ønskefeltet
NO_STAPLES = "-"  # gemt, når man har fjernet alle basisvarer (tom betyder standardlisten)
KEEP_COOKED_DAYS = 21  # så længe huskes det, hvad en ret har brugt fra lageret


class CancelledByUser(ServiceValidationError):
    """Kokken blev stoppet. Det er ikke en fejl, og der gives ingen besked om det."""


def signal(entry_id: str) -> str:
    return f"{DOMAIN}_update_{entry_id}"


def default_start(today: date) -> date:
    """Menuen starter næste mandag, hvis den laves i weekenden, ellers i dag."""
    if today.weekday() >= 5:
        return next_monday(today)
    return today


class MenuMateManager(
    BooksMixin,
    ExtrasMixin,
    SallingMixin,
    ReviewMixin,
    KitchenMixin,
    RemaAppMixin,
    AdjustMixin,
    OwnPriceMixin,
    NoticeMixin,
    StoreNoticeMixin,
    FeedbackMixin,
    OwnPurchaseMixin,
    ReceiptMixin,
    MatesMixin,
    UndoMixin,
    BackupMixin,
    AiLogMixin,
    CookbookMixin,
    ShareMixin,
    RetryMixin,
    SpareMixin,
    SmartMixin,
    SpendMixin,
    BarMateMixin,
    StockMixin,
    VoiceMixin,
    AllergyMixin,
    FreezerMixin,
    WeeksMixin,
    GuestsMixin,
    PartyMixin,
):
    """Ejer personer, lager, historik, ugens menu og indkøbsliste."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self._lock = asyncio.Lock()
        self._provider: OfferProvider | None = None
        # REMA's sortiment ligger for sig selv: det er stort og kan altid hentes igen.
        self._rema_store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.rema"
        )
        self.rema = RemaPrices(
            self._fetch_rema, load=self._rema_store.async_load, save=self._rema_store.async_save
        )

        self.setup_salling()
        self.setup_review()
        self.setup_kitchen()
        self.setup_adjust()
        self.setup_own_prices()
        self.setup_receipts()
        self.setup_notices()
        self.setup_store_notice()
        self.setup_ai_log()
        self.setup_rema_app()
        self.setup_retry()
        self.setup_spare()
        self.setup_smart()
        self.setup_spend()
        self.setup_barmate()
        self.setup_stock()
        self.setup_voice()
        self.setup_freezer()
        self.setup_weeks()
        self.setup_party()
        self.setup_guests()
        self.setup_mates()
        self.setup_undo()

        self.pantry = Pantry()
        self.history = History()
        self._learned: tuple[str, list[Learned]] | None = None
        self.dinners: list[PlannedDinner] = []
        self.shopping = ShoppingList()
        self.checked: set[str] = set()
        self.removed: set[str] = set()
        self.manual_items: list[str] = []
        self.manual_stores: dict[str, str] = {}  # nøgle til egen vare -> butik
        self.external_items: list[tuple[str, str]] = []  # (id, tekst) fra den anden liste
        self.external_done: set[str] = set()  # dem af dem, der er krydset af
        # Varer, MenuMate selv har skrevet på den anden liste: nøgle -> id, tekst og status
        self.mirror: dict[str, Mirrored] = {}
        self._unclaimed: list[Wanted] = []  # skrevet, men listen kunne ikke læses bagefter
        self.mirror_entity: str | None = None  # den liste, varerne i self.mirror står på
        self._sync_lock = asyncio.Lock()
        self._sync_task: asyncio.Task[None] | None = None
        self._sync_again = False
        self.main_store: str | None = None  # hvor varer uden tilbud købes
        self.list_stale = False  # lageret er ændret, siden indkøbslisten blev lavet
        self.notes: list[str] = []
        self.generated_at: datetime | None = None
        self.household_units: float = 0.0
        self.chains: list[str] = []
        self.dish_costs: dict[str, DishCost] = {}
        self.generating = False
        self.started_at: datetime | None = None  # når kokken gik i gang, mens der laves en menu
        self.last_duration: float | None = None  # hvor mange sekunder den seneste menu tog
        self.progress: str | None = None
        self.last_error: str | None = None
        self._ai_calls = 0
        self._target: tuple[int, int] = (0, 0)  # (retter, forslag) i den menu, der laves nu
        self._from_home = False  # brug det op: de bliver ikke valgt efter prisen
        self._work_task: asyncio.Task[PlanOutcome] | None = None
        # Kokkens sjove tekst skifter jævnligt; den nyttige del (fx "har 3 af 7 retter") bliver.
        self._phrases = PhraseBag()
        self._phase = "market"
        self._detail: str | None = None
        self._rotator: asyncio.Task[None] | None = None
        self._cancel_requested = False
        self.next_wishes = ""  # ønsker til den næste menu; ryddes, når den er lavet
        # Hvad hver dags ret har brugt fra lageret (dato -> ting), så det kan lægges tilbage.
        self.cooked: dict[str, list[PantryItem]] = {}
        # Dage før denne dato trækkes ikke automatisk (så en opdatering ikke trækker gamle dage).
        self.consume_from: date | None = None
        # Anden mælk i en ret, som I har sagt ja til at beholde (dato -> navne i opskriften).
        self.milk_ok: dict[str, list[str]] = {}
        self.skipped: set[str] = set()  # dage, hvor retten blev sprunget over (dato)
        # Varer fra menuen, der er krydset af og derfor lagt på lageret (nøgle -> det lagte).
        self.bought: dict[str, PantryItem] = {}
        # Det, I selv har skrevet, at en vare fra menuen kostede (nøgle -> kr.).
        self.paid: dict[str, float] = {}
        self.start_notified: date | None = None  # dagen, beskeden om at starte sidst blev sendt
        self.prices = PriceBook()  # priser, MenuMate har set, til skøn over normalpriser
        self.ledger = Ledger()  # køb, kvitteringer og hvad måltiderne kostede
        self.archive = Archive()  # tidligere menuer, så man kan kigge tilbage
        self.expiry_notified: date | None = None  # dagen, påmindelsen om lager sidst blev sendt
        self.options_snapshot: dict[str, Any] = dict(entry.options)
        # Andre forslag fra sparemodus-puljen, man kan bytte til uden AI'en.
        self.spares: list[Spare] = []
        self.approved_at: datetime | None = None  # når ugens menu blev godkendt
        self.busy: dict[str, str] = {}  # travle dage fra kalenderen: dato -> aftalen
        # Dage, hvor I spiser ude: dato -> dagene, som de var (så det kan fortrydes)
        self.eating_out: dict[str, list[PlannedDinner]] = {}
        # Dage fra den forrige menu, der endnu ikke er spist, når den nye starter senere (dato).
        self.carried: set[str] = set()
        # Dage, der skulle have været rester, men laves, fordi dagen før blev sprunget over
        self.shifted: set[str] = set()
        self.setup_books()
        self.setup_cookbook()
        self._closed = False  # integrationen er lukket (fx genindlæst)
        self.cooks: dict[str, str] = {}  # dato -> person-id; tom tekst = ingen den dag
        self.thaw_told: list[str] = []  # «dato|vare», der er sendt tø op-besked om
        self.fridge: FridgeDish | None = None  # én ret fra køleskabet, uden for menuen

    # --- indstillinger -------------------------------------------------------

    @property
    def options(self) -> dict[str, Any]:
        return dict(self.entry.options)

    @property
    def persons(self) -> list[Person]:
        return [Person.from_dict(p) for p in self.options.get(CONF_PERSONS, [])]

    @property
    def language(self) -> str:
        """Menuens sprog: valgt i indstillingerne, ellers samme som Home Assistant."""
        chosen = str(self.options.get(CONF_LANGUAGE) or "auto")
        if chosen in ("da", "en"):
            return chosen
        return "da" if self.hass.config.language.startswith("da") else "en"

    def tr(self, key: str, **values: Any) -> str:
        return msg(self.language, key, **values)

    @property
    def chef(self) -> str:
        """Kokkens navn: det, man har valgt, ellers "Kokken"."""
        return chef_name(self.options.get(CONF_CHEF_NAME), self.language)

    @property
    def weekdays(self) -> tuple[int, ...]:
        """De valgte ugedage (0 = mandag). Tom, når der laves mad hver dag."""
        days = sorted({int(d) for d in self.options.get(CONF_MENU_DAYS) or [] if 0 <= int(d) <= 6})
        return () if len(days) in (0, 7) else tuple(days)

    @property
    def avoid(self) -> tuple[str, ...]:
        return parse_avoid(self.options.get(CONF_AVOID))

    async def async_add_avoid(self, name: str) -> None:
        items = parse_avoid(name)
        if not items:
            raise ServiceValidationError(self.tr("item_needs_name"))
        current = list(self.avoid)
        known = {normalise_name(i) for i in current}
        new = [i for i in items if normalise_name(i) not in known]
        if not new:
            raise ServiceValidationError(self.tr("avoid_exists", name=name))
        self._set_options(**{CONF_AVOID: format_avoid([*current, *new])})
        self.notify()

    async def async_remove_avoid(self, name: str) -> None:
        key = normalise_name(name)
        current = list(self.avoid)
        kept = [i for i in current if normalise_name(i) != key]
        if len(kept) == len(current):
            raise ServiceValidationError(self.tr("avoid_missing", name=name))
        self._set_options(**{CONF_AVOID: format_avoid(kept)})
        self.notify()

    @property
    def favorites(self) -> list[dict[str, Any]]:
        """Ting, I gerne vil have i maden: [{"name": "kylling", "always": False}, ...]."""
        found: list[dict[str, Any]] = []
        seen: set[str] = set()
        for raw in self.options.get(CONF_FAVORITES) or []:
            name = " ".join(str(raw.get("name") if isinstance(raw, dict) else raw).split())
            key = normalise_name(name)
            if name and key not in seen:
                seen.add(key)
                always = bool(raw.get("always")) if isinstance(raw, dict) else False
                found.append({"name": name, "always": always})
        return found[:MAX_FAVORITE_ITEMS]

    async def async_add_favorite(self, name: str, always: bool = False) -> None:
        """Læg ting på listen over det, I gerne vil have. Står de der, ændres kun "altid"."""
        items = parse_avoid(name)
        if not items:
            raise ServiceValidationError(self.tr("item_needs_name"))
        avoided = {normalise_name(i) for i in self.avoid}
        for item in items:
            if normalise_name(item) in avoided:
                raise ServiceValidationError(self.tr("favorite_avoided", name=item))
        current = self.favorites
        known = {normalise_name(f["name"]): f for f in current}
        changed = False
        for item in items:
            old = known.get(normalise_name(item))
            if old is None:
                current.append({"name": item, "always": always})
                changed = True
            elif old["always"] != always:
                old["always"] = always
                changed = True
        if not changed:
            raise ServiceValidationError(self.tr("favorite_exists", name=name))
        self._set_options(**{CONF_FAVORITES: current})
        self.notify()

    async def async_remove_favorite(self, name: str) -> None:
        key = normalise_name(name)
        current = self.favorites
        kept = [f for f in current if normalise_name(f["name"]) != key]
        if len(kept) == len(current):
            raise ServiceValidationError(self.tr("favorite_missing", name=name))
        self._set_options(**{CONF_FAVORITES: kept})
        self.notify()

    @property
    def seasoning(self) -> str:
        value = str(self.options.get(CONF_SEASONING) or "normal")
        return value if value in SEASONINGS else "normal"

    async def async_set_seasoning(self, level: str) -> None:
        self._set_options(**{CONF_SEASONING: level})
        self.notify()

    async def async_set_chef_name(self, name: str) -> None:
        self._set_options(**{CONF_CHEF_NAME: " ".join(name.split())[:MAX_NAME]})
        self.notify()

    @property
    def milk(self) -> str:
        return valid_milk(self.options.get(CONF_MILK))

    async def async_set_milk(self, choice: str) -> None:
        self._set_options(**{CONF_MILK: valid_milk(choice)})
        if self.dinners:
            self.list_stale = (
                True  # "mælk" i opskrifterne bliver til jeres mælk, når listen regnes om
            )
            await self.async_save()
        self.notify()

    def milk_notice(self, dinner: PlannedDinner) -> list[str]:
        """Anden frisk mælk i retten end jeres, som I ikke har taget stilling til."""
        if dinner.is_leftovers:
            return []
        accepted = set(self.milk_ok.get(dinner.day.isoformat(), []))
        return [m for m in other_milks(dinner.dish, self.milk) if m not in accepted]

    async def async_milk_choice(self, day: date, recipe: str, use_usual: bool) -> None:
        """Svar på en mælk-besked: brug jeres mælk i retten, eller behold opskriftens."""
        if self.milk == "none":
            raise ServiceValidationError(self.tr("no_milk_chosen"))
        dinner = next((d for d in self.dinners if d.day == day), None)
        if dinner is None:
            known = ", ".join(d.day.isoformat() for d in self.dinners) or "-"
            raise ServiceValidationError(self.tr("no_such_day", day=day.isoformat(), known=known))
        if recipe not in other_milks(dinner.dish, self.milk):
            raise ServiceValidationError(self.tr("milk_not_in_dish", recipe=recipe))
        if not use_usual:
            self.milk_ok.setdefault(day.isoformat(), []).append(recipe)
            await self.async_save()
            self.notify()
            return
        new_dish = swap_milk(dinner.dish, recipe, self.milk, self.language)
        # Restedagen bruger samme ret, så den skal også have den nye udgave.
        dinners = [
            replace(d, dish=new_dish) if d.day == day or d.eats_from(day) else d
            for d in self.dinners
        ]
        await self._refresh(dinners)

    @property
    def leftovers_day(self) -> str:
        """En stor ret med rester dagen efter: "off", "random" eller en ugedag ("0" = mandag)."""
        value = str(self.options.get(CONF_LEFTOVERS_DAY) or "off")
        return value if value in {"off", "random", *(str(d) for d in range(7))} else "off"

    async def async_set_menu_days(
        self, days: list[int] | None = None, leftovers: str | None = None
    ) -> None:
        changes: dict[str, Any] = {}
        if days is not None:
            clean = sorted({int(d) for d in days if 0 <= int(d) <= 6})
            if not clean:
                raise ServiceValidationError(self.tr("dinners_min"))
            changes[CONF_MENU_DAYS] = [str(d) for d in clean]
        if leftovers is not None:
            changes[CONF_LEFTOVERS_DAY] = leftovers
        self._set_options(**changes)
        self.notify()

    @property
    def favorite_stores(self) -> tuple[str, ...]:
        """De faste butikker. Uden ``settings``, som er tungt at bygge for hver visning."""
        return clean_favorites(self.options.get(CONF_FAVORITE_STORES))[:MAX_FAVORITES]

    @property
    def freezer_first(self) -> bool:
        return bool(self.options.get(CONF_FREEZER_FIRST, False))

    @property
    def preferred(self) -> tuple[Preference, ...]:
        return parse_preferences(self.options.get(CONF_PREFERRED))

    @property
    def staples(self) -> tuple[str, ...]:
        raw = str(self.options.get(CONF_STAPLES) or "")
        if raw.strip() == NO_STAPLES:
            return ()
        return tuple(split_commas(raw)) or DEFAULT_STAPLES

    def _wishes(self) -> str:
        """De faste ønsker og jeres foretrukne varer, som tekst til AI'en."""
        parts = [
            str(self.options.get(CONF_WISHES) or "").strip(),
            prompt_line(self.preferred, self.language),
        ]
        return " ".join(p for p in parts if p)

    @property
    def location(self) -> Location:
        town = (self.options.get(CONF_TOWN) or "").strip()
        if town:
            return Location(near=town)
        lat, lon = self.hass.config.latitude, self.hass.config.longitude
        if not lat and not lon:
            raise PlanError(self.tr("need_town"))
        return Location(latitude=lat, longitude=lon)

    @property
    def settings(self) -> PlanSettings:
        opts = self.options
        forever = bool(opts.get(CONF_DISLIKE_FOREVER, False))
        staples = self.staples
        organic = str(opts.get(CONF_ORGANIC) or "off")
        if organic not in ("prefer", "only"):
            organic = "off"
        return PlanSettings(
            dinners=int(opts.get(CONF_DINNERS, DEFAULT_DINNERS)),
            max_minutes=int(opts.get(CONF_MAX_MINUTES, DEFAULT_MAX_MINUTES)),
            radius_km=float(opts.get(CONF_RADIUS, DEFAULT_RADIUS_KM)),
            include_online=bool(opts.get(CONF_INCLUDE_ONLINE, False)),
            use_app_price=bool(opts.get(CONF_USE_APP_PRICE, True)),
            wishes=self._wishes(),
            rules=RepeatRules(
                repeat_weeks=int(opts.get(CONF_REPEAT_WEEKS, DEFAULT_REPEAT_WEEKS)),
                dislike_block_weeks=None
                if forever
                else int(opts.get(CONF_DISLIKE_WEEKS, DEFAULT_DISLIKE_WEEKS)),
            ),
            staples=staples,
            pool_factor=max(1, min(3, int(opts.get(CONF_POOL_FACTOR, DEFAULT_POOL_FACTOR)))),
            diets=valid_diets(opts.get(CONF_DIETS) or []),
            spice=valid_spice(opts.get(CONF_SPICE)),
            max_stores=max(0, min(9, int(opts.get(CONF_MAX_STORES) or 0))),
            favorite_stores=self.favorite_stores,
            language=valid_language(self.language),
            organic=organic,
            detail="detailed" if opts.get(CONF_DETAIL) == "detailed" else "normal",
            preferred=self.preferred,
            weekdays=self.weekdays,
            leftovers=self.leftovers_day,
            milk=self.milk,
            avoid=self.avoid,
            allergies=self.all_allergies,
            day_minutes=self.day_minutes,
            favorites=tuple(f["name"] for f in self.favorites if not f["always"]),
            always=tuple(f["name"] for f in self.favorites if f["always"]),
            seasoning=self.seasoning,
            own_recipes=self.dinner_recipes(),
            extras=tuple(e.scaled() for e in self.open_extras()),
            own_count=self.own_count,
            date_minutes=self.busy_minutes(),
            soft_avoid=tuple(x.item for x in self.learned()),
            meat_packs=self.meat_packs,
            max_cold=self.cold_max,
            blocked=tuple((k, tuple(v)) for k, v in self.blocked.items()),
            search_as=tuple(self.search_as.items()),
            freezer_first=self.freezer_first,
            stock_repeat=bool(self.options.get(CONF_STOCK_REPEAT, True)),
            in_season=bool(self.options.get(CONF_IN_SEASON, True)),
            now=dt_util.now(),
            dinner_time=self.dinner_time,
            **self.batch_settings(),
            taken_dates=tuple(d.day for d in self.kept_dinners()),
            feedback=self.feedback_lines(),
            skip_dates=tuple(
                sorted(
                    {
                        *parse_skip_dates(self.skip_dates_text, dt_util.now().date()),
                        *self.out_dates(),
                        *self.extra_dinner_dates(),
                    }
                )
            ),
        )

    @property
    def meat_packs(self) -> tuple[float, ...]:
        return parse_packs(self.options.get(CONF_MEAT_PACKS))

    @property
    def cold_max(self) -> int:
        try:
            value = int(self.options.get(CONF_COLD_MAX, DEFAULT_MAX_COLD))
        except (TypeError, ValueError):
            value = DEFAULT_MAX_COLD
        return max(0, min(value, 14))

    @property
    def skip_dates_text(self) -> str:
        value = self.options.get(CONF_SKIP_DATES)
        return DEFAULT_SKIP_DATES if value is None else str(value)

    @property
    def day_minutes(self) -> tuple[tuple[int, int], ...]:
        """Ugedage med anden tid end standardtiden: ((ugedag, minutter), ...)."""
        raw = self.options.get(CONF_DAY_MINUTES) or {}
        found: dict[int, int] = {}
        for key, value in dict(raw).items():
            try:
                day, minutes = int(key), int(value)
            except (TypeError, ValueError):
                continue
            if 0 <= day <= 6 and MIN_MINUTES <= minutes <= MAX_MINUTES:
                found[day] = minutes
        return tuple(sorted(found.items()))

    async def async_set_cooking_time(self, minutes: int, days: list[int] | None = None) -> None:
        """Hvor lang tid maden må tage. Uden ``days`` er det standardtiden for alle dage.

        Med ``days`` gælder tiden kun de ugedage (0 = mandag). 0 minutter = brug standardtiden.
        En dag, der sættes til standardtiden, gemmes ikke for sig."""
        standard = int(self.options.get(CONF_MAX_MINUTES, DEFAULT_MAX_MINUTES))
        current = dict(self.day_minutes)
        if not days:
            if not MIN_MINUTES <= minutes <= MAX_MINUTES:
                raise ServiceValidationError(self.tr("minutes_range"))
            standard = minutes
        else:
            if minutes and not MIN_MINUTES <= minutes <= MAX_MINUTES:
                raise ServiceValidationError(self.tr("minutes_range"))
            for day in days:
                if minutes:
                    current[int(day)] = minutes
                else:
                    current.pop(int(day), None)
        clean = {str(d): m for d, m in sorted(current.items()) if m != standard}
        self._set_options(**{CONF_MAX_MINUTES: standard, CONF_DAY_MINUTES: clean})
        self.notify()

    # --- lagring -------------------------------------------------------------

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.pantry = Pantry.from_list(data.get("pantry"))
        self.history = History.from_list(data.get("history"))
        self.dinners = [PlannedDinner.from_dict(d) for d in data.get("dinners", [])]
        self.shopping = ShoppingList.from_list(data.get("shopping"))
        self.checked = set(data.get("checked", []))
        self.removed = set(data.get("removed", []))
        self.manual_items = list(data.get("manual_items", []))
        self.manual_stores = dict(data.get("manual_stores", {}))
        self.mirror = {str(k): Mirrored.from_dict(v) for k, v in (data.get("mirror") or {}).items()}
        self.mirror_entity = data.get("mirror_entity")
        self.main_store = data.get("main_store")
        self.list_stale = bool(data.get("list_stale", False))
        if self.dinners and any(i.name != clean_name(i.name) for i in self.shopping.items):
            # Listen er lavet før 0.9.0, hvor "rugbrød (brug allerede hjemme)" ikke blev fundet på
            # lageret. Vis knappen, så den kan regnes om (uden at spørge AI'en).
            self.list_stale = True
        duration = data.get("last_duration")
        self.last_duration = float(duration) if duration is not None else None
        self.notes = list(data.get("notes", []))
        self.household_units = float(data.get("household_units", 0.0))
        self.chains = list(data.get("chains", []))
        costs = (DishCost.from_dict(d) for d in data.get("dish_costs", []))
        self.dish_costs = {c.name: c for c in costs}
        generated = data.get("generated_at")
        self.generated_at = dt_util.parse_datetime(generated) if generated else None
        self.next_wishes = str(data.get("next_wishes") or "")
        self.next_theme = str(data.get("next_theme") or "")
        self.why = keyed(data.get("why") or {})
        pace = data.get("ai_pace")
        self.tracker.pace = float(pace) if isinstance(pace, int | float) and pace > 0 else None
        self.tracker.source = data.get("ai_pace_source")
        self.adjusted = dict(data.get("adjusted") or {})
        self.missing_ok = keyed(data.get("missing_ok") or {})
        self.own_prices = dict(data.get("own_prices") or {})
        self.external_done = set(data.get("external_done") or ())
        self.placed = dict(data.get("placed") or {})
        self.receipt_names = dict(data.get("receipt_names") or {})
        self.renamed = dict(data.get("renamed") or {})
        self.told = data.get("told")
        self.pushed = data.get("pushed")
        self.load_store_notice(data.get("store_notice") or {})
        self.rema_sent = dict(data.get("rema_sent") or {})
        self.budget_told = dict(data.get("budget_told") or {})
        self.cooked = {
            str(day): [PantryItem.from_dict(i) for i in items]
            for day, items in (data.get("cooked") or {}).items()
        }
        self.bought = {
            str(k): PantryItem.from_dict(v) for k, v in (data.get("bought") or {}).items()
        }
        self.skipped = set(data.get("skipped") or [])
        self.carried = set(data.get("carried") or [])
        self.shifted = set(data.get("shifted") or [])
        self.load_books(data.get("dropped"))
        self.load_cookbook(data)
        self.load_retry(data.get("retry"))
        started = data.get("start_notified")
        try:
            self.start_notified = date.fromisoformat(started) if started else None
        except (TypeError, ValueError):
            self.start_notified = None
        self.paid = {}
        for key, value in (data.get("paid") or {}).items():
            try:
                self.paid[str(key)] = float(value)
            except (TypeError, ValueError):
                continue
        self.milk_ok = {str(k): list(v) for k, v in (data.get("milk_ok") or {}).items()}
        self.prices = PriceBook.from_dict(data.get("prices"))
        self.ledger = Ledger.from_dict(data.get("ledger"))
        self.archive = Archive.from_list(data.get("archive"))
        notified = data.get("expiry_notified")
        try:
            self.expiry_notified = date.fromisoformat(notified) if notified else None
        except (TypeError, ValueError):
            self.expiry_notified = None
        self.spares = []
        for raw in data.get("spares") or []:
            try:
                self.spares.append(Spare.from_dict(raw))
            except (KeyError, TypeError, ValueError):
                continue
        self.busy = {str(k): str(v) for k, v in (data.get("busy") or {}).items()}
        self.eating_out = {}
        for key, rows in (data.get("eating_out") or {}).items():
            try:
                self.eating_out[str(key)] = [PlannedDinner.from_dict(r) for r in rows]
            except (KeyError, TypeError, ValueError):
                continue
        self.cooks = {str(k): str(v or "") for k, v in (data.get("cooks") or {}).items()}
        self.fridge = FridgeDish.from_dict(data.get("fridge"))
        self.load_review(data.get("review") or {})
        self.load_smart(data)
        self.load_spend(data)
        self.load_mates(data)
        self.load_barmate(data)
        self.load_stock(data)
        self.load_freezer(data)
        self.load_weeks(data)
        self.load_party(data)
        self.load_guests(data)
        self.thaw_told = [str(x) for x in data.get("thaw_told") or []]
        approved = data.get("approved_at")
        self.approved_at = dt_util.parse_datetime(approved) if approved else None
        start = data.get("consume_from")
        self.consume_from = date.fromisoformat(start) if start else None
        if self.consume_from is None:
            # Første gang med denne version: kun dage fra i dag og frem trækkes automatisk.
            self.consume_from = dt_util.now().date()
            await self.async_save()

        # Personer, der er slettet i indstillingerne, må ikke hænge ved i bedømmelserne.
        known = {p.id for p in self.persons}
        stale = {pid for e in self.history.entries for pid in e.disliked_by} - known
        for person_id in stale:
            self.history.remove_person(person_id)
        if stale:
            await self.async_save()

    async def async_save(self) -> None:
        await self._store.async_save(self.dump())

    def dump(self) -> dict[str, Any]:
        """Alt, der skal huskes, som almindelige lister og ordbøger."""
        return {
            "pantry": self.pantry.to_list(),
            "history": self.history.to_list(),
            "dinners": [d.to_dict() for d in self.dinners],
            "shopping": self.shopping.to_list(),
            "checked": sorted(self.checked),
            "removed": sorted(self.removed),
            "manual_items": self.manual_items,
            "manual_stores": self.manual_stores,
            "mirror": {k: m.to_dict() for k, m in self.mirror.items()},
            "mirror_entity": self.mirror_entity,
            "main_store": self.main_store,
            "list_stale": self.list_stale,
            "last_duration": self.last_duration,
            "notes": self.notes,
            "household_units": self.household_units,
            "chains": self.chains,
            "dish_costs": [c.to_dict() for c in self.dish_costs.values()],
            "generated_at": self.generated_at.isoformat() if self.generated_at else None,
            "next_wishes": self.next_wishes,
            "next_theme": self.next_theme,
            "why": self.why,
            "ai_pace": self.tracker.pace,
            "ai_pace_source": self.tracker.source,
            "adjusted": self.adjusted,
            "missing_ok": self.missing_ok,
            "own_prices": self.own_prices,
            "external_done": sorted(self.external_done),
            "placed": self.placed,
            "receipt_names": self.receipt_names,
            "renamed": self.renamed,
            "told": self.told,
            "pushed": self.pushed,
            "store_notice": self.save_store_notice(),
            "rema_sent": self.rema_sent,
            "budget_told": self.budget_told,
            "cooked": {day: [i.to_dict() for i in items] for day, items in self.cooked.items()},
            "bought": {k: i.to_dict() for k, i in self.bought.items()},
            "skipped": sorted(self.skipped),
            "carried": sorted(self.carried),
            "shifted": sorted(self.shifted),
            "dropped": self.save_books(),
            "paid": self.paid,
            **self.save_cookbook(),
            "start_notified": (self.start_notified.isoformat() if self.start_notified else None),
            "retry": self.retry,
            **self.save_smart(),
            **self.save_spend(),
            **self.save_barmate(),
            **self.save_stock(),
            **self.save_freezer(),
            "weeks": self.weeks,
            "week_offers": self.week_offers,
            "week_told": self.week_told,
            **self.save_guests(),  # før save_party: den glemmer de aftener, der er gået
            **self.save_party(),
            **self.save_mates(),
            "milk_ok": self.milk_ok,
            "consume_from": self.consume_from.isoformat() if self.consume_from else None,
            "prices": self.prices.to_dict(),
            "ledger": self.ledger.to_dict(),
            "archive": self.archive.to_list(),
            "expiry_notified": (self.expiry_notified.isoformat() if self.expiry_notified else None),
            "spares": [x.to_dict() for x in self.spares],
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "busy": self.busy,
            "cooks": self.cooks,
            "review": self.save_review(),
            "fridge": self.fridge.to_dict() if self.fridge else None,
            "thaw_told": self.thaw_told,
            "eating_out": {k: [d.to_dict() for d in rows] for k, rows in self.eating_out.items()},
        }

    @callback
    def notify(self) -> None:
        if self._closed:
            return
        self._push()
        self.schedule_sync()
        self.schedule_own_prices()
        self.schedule_notice()
        self.watch_stores()

    @callback
    def _push(self) -> None:
        """Opdatér entiteterne og kortet, uden at røre den anden liste."""
        async_dispatcher_send(self.hass, signal(self.entry.entry_id))
        mates.news(self.hass, DOMAIN)

    # --- kilder --------------------------------------------------------------

    def provider(self) -> OfferProvider:
        if self._provider is None:
            session = async_get_clientsession(self.hass)

            async def transport(url: str, headers: dict[str, str], body: str) -> HttpResponse:
                async with session.post(
                    url, data=body, headers=headers, timeout=HTTP_TIMEOUT
                ) as response:
                    text = await response.text()
                    return HttpResponse(
                        response.status, {k.lower(): v for k, v in response.headers.items()}, text
                    )

            self._provider = TjekMcpProvider(McpClient(transport))
        return self._provider

    async def _fetch_rema(self, page: int) -> Any:
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(
                REMA_URL.format(page=page),
                headers={"Accept": "application/json"},
                timeout=HTTP_TIMEOUT,
            ) as response:
                if response.status != 200:
                    raise ProviderError(f"REMA 1000: HTTP {response.status}")
                return await response.json(content_type=None)
        except (ClientError, TimeoutError, ValueError) as err:
            raise ProviderError(f"REMA 1000: {err or type(err).__name__}") from err

    @property
    def shelves(self) -> tuple[Shelf, ...]:
        """Kæder med egne priser: REMA, hvis det ikke er slået fra, og Salling med en nøgle."""
        found: list[Shelf] = [self.rema] if self.options.get(CONF_REMA_PRICES, True) else []
        if self.salling is not None:
            found.append(self.salling)
        return tuple(found)

    async def async_check_rema(self, items: list[str]) -> dict[str, Any]:
        """Hent REMA's priser nu, og vis hvilke varer nogle ingredienser rammer."""
        today = dt_util.now().date()
        await self.rema.get(today, force=True)
        catalog = self.rema.catalog
        found = await self.rema.offers(items, today, "rema") if items else {}
        rows = []
        for name in items:
            priced = [price_offer(o) for o in found.get(name, [])]
            good = sorted(
                (p for p in priced if p.rankable), key=lambda p: (p.unit_price or 0, p.offer.name)
            )
            rows.append(
                {
                    "item": name,
                    "matches": [
                        {
                            "name": p.offer.name,
                            "size": p.offer.description,
                            "price": p.price,
                            "unit_price": round(p.unit_price or 0, 2),
                            "unit": p.unit,
                            "campaign": p.offer.source == "publication",
                        }
                        for p in good[:5]
                    ],
                }
            )
        return {
            "status": self.rema.status(today),
            "error": self.rema.error,
            "fetched": catalog.fetched.isoformat() if catalog else None,
            "products": len(catalog.items) if catalog else 0,
            "items": rows,
        }

    def _ai_entity(self) -> str | None:
        entity = self.options.get(CONF_AI_ENTITY)
        if not entity:
            # Ingen valgt: findes der kun én AI-opgave, bruger vi den. Ellers overlader vi det
            # til Home Assistants foretrukne AI-opgave.
            spare = self._spare_entity()
            candidates = [e for e in self.hass.states.async_entity_ids("ai_task") if e != spare]
            if len(candidates) == 1:
                entity = candidates[0]
        return entity or None

    def _ai_source(self, entity: str | None = None) -> str:
        """AI'en og dens model, fx Ollamas, som står på enheden. Bruges til at se et skift."""
        entity = entity or self._ai_entity()
        entry = er.async_get(self.hass).async_get(entity) if entity else None
        registry = dr.async_get(self.hass)
        device = registry.async_get(entry.device_id) if entry and entry.device_id else None
        if parent := getattr(device, "parent_device_id", None):
            device = registry.async_get(parent)  # en underenhed har ikke selv en model
        parts = (entity, device.model, device.sw_version) if device else (entity,)
        return "|".join(p or "" for p in parts)

    async def ask_ai(self, prompt: str, attachments: list[dict[str, str]] | None = None) -> str:
        """Send en opgave til Home Assistants AI-opgave og returnér svaret som tekst.

        ``attachments`` er billeder (media-source-id'er), fx en kvittering."""
        entity = await self.async_pick_ai()
        try:
            return await self._ask_one(entity, prompt, attachments)
        except PlanError:
            spare = self._spare_entity()
            if spare is None or spare == entity:
                raise
            self._use_spare(spare)
            return await self._ask_one(spare, prompt, attachments)

    async def _ask_one(
        self, entity: str | None, prompt: str, attachments: list[dict[str, str]] | None
    ) -> str:
        self._ai_calls += 1
        data: dict[str, Any] = {"task_name": "MenuMate", "instructions": prompt}
        if attachments:
            data["attachments"] = attachments
        if entity:
            data["entity_id"] = entity
        call, began = self.log_ask(prompt, len(attachments or ())), time.monotonic()
        try:
            answer = await self._generate(data, entity)
        except asyncio.CancelledError:
            self.log_answer(call, began, error=self.tr("log_stopped"))
            raise
        except PlanError as err:
            self.log_answer(call, began, error=str(err))
            raise
        self.log_answer(call, began, answer)
        return answer

    async def _generate(self, data: dict[str, Any], entity: str | None) -> str:
        try:
            result = await self.hass.services.async_call(
                "ai_task", "generate_data", data, blocking=True, return_response=True
            )
        except HomeAssistantError as err:
            if not entity:
                raise PlanError(self.tr("no_ai", err=err)) from err
            raise PlanError(self.tr("ai_error", err=err)) from err
        except Exception as err:  # fx en timeout hos en lokal model: en fejl, man får besked om
            _LOGGER.debug("AI-opgaven fejlede", exc_info=True)
            raise PlanError(self.tr("ai_error", err=str(err) or type(err).__name__)) from err
        if not result or "data" not in result:
            raise PlanError(self.tr("ai_empty"))
        answer = result["data"]
        # De fleste giver tekst. Nogle AI'er giver selv JSON læst som data.
        return answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False)

    # --- handlinger ----------------------------------------------------------

    async def _locked(
        self, work: Callable[[], Awaitable[PlanOutcome]], *, timed: bool = False
    ) -> PlanOutcome:
        """Kør noget, der bruger AI'en, så der kun sker én ting ad gangen."""
        if self._lock.locked():
            raise ServiceValidationError(self.tr("busy"))
        async with self._lock:
            self.generating = True
            self.last_error = None
            self._phase = "market"
            self._detail = None
            self.tracker.reset()
            self.tracker.use(self._ai_source())
            self.log_event(self.tr("log_start"))
            self._show_progress()
            self._ai_calls = 0
            self.spare_active = False
            self._cancel_requested = False
            self.started_at = dt_util.now()
            began = time.monotonic()
            self.notify()

            async def run() -> PlanOutcome:
                with listening(self._on_progress):
                    return await work()

            # Arbejdet kører i sin egen opgave, så det kan stoppes uden at stoppe den, der kaldte.
            task = self.hass.async_create_task(run(), name="menumate work")
            self._work_task = task
            self._rotator = self.hass.async_create_background_task(
                self._rotate_progress(), name="menumate chef"
            )
            try:
                outcome = await task
                if timed:  # kun en hel ny menu, ikke når enkelte retter skiftes
                    self.last_duration = round(time.monotonic() - began, 1)
                return outcome
            except asyncio.CancelledError:
                current = asyncio.current_task()
                if self._cancel_requested and not (current and current.cancelling()):
                    raise CancelledByUser(self.tr("cancelled", chef=self.chef)) from None
                raise
            except PlanError as err:
                self.last_error = str(err)
                raise ServiceValidationError(str(err)) from err
            except HomeAssistantError:
                raise
            except Exception as err:  # en fejl i MenuMate selv: sig det i stedet for at tie stille
                _LOGGER.exception("Uventet fejl, mens menuen blev lavet")
                self.last_error = self.tr("unexpected", err=str(err) or type(err).__name__)
                raise ServiceValidationError(self.last_error) from err
            finally:
                self._work_task = None
                if self._rotator is not None:
                    self._rotator.cancel()
                    self._rotator = None
                self.generating = False
                self.progress = None
                self.started_at = None
                self.log_event(self.last_error or self.tr("log_end"))
                self.notify()

    @callback
    def _on_progress(self, step: str, values: dict[str, Any]) -> None:
        """Vis, hvad kokken laver nu, fx "Kokken smager på saucen · har 3 af 7 retter"."""
        self.track(step, values)
        if step == "plan":
            return
        if step == "target":
            self._target = (int(values.get("count") or 0), int(values.get("pool") or 0))
            self._from_home = bool(values.get("home"))
            return
        phase = PHASES.get(step, "ai")
        count, pool = self._target
        saving = pool > count > 0
        # Menuen laves i flere runder (faste dage, hver uge, resten). Vis tallene for dem alle.
        whole = self.tracker.planned and self.tracker.total > pool
        if self.tracker.planned:
            values = {**values, "have": self.tracker.done, "want": self.tracker.total}
        if step == "ask":
            first = not values.get("have")
            if saving:
                key = "step_ask_saving_first" if first else "step_ask_saving"
            else:
                key = "step_ask_first" if first else "step_ask"
        elif step == "got":
            if saving:
                key = "step_got_saving"
            else:
                key = "step_got_rejected" if values.get("rejected") else "step_got"
        else:
            key = f"step_{step}"
        detail = self.tr(key, **values)
        if saving and not whole and not self._from_home and step in ("ask", "got"):
            extra = "step_saving_one" if count == 1 else "step_saving_many"
            detail = f"{detail} · {self.tr(extra, count=count)}"
        self._phase = phase
        self._detail = detail
        self.log_event(detail)
        self._show_progress()
        self._push()

    def _show_progress(self) -> None:
        """En ny sjov tekst fra kokken, med den nyttige del af status bagefter."""
        fun = self._phrases.next(self._phase, self.chef, self.language)
        self.progress = f"{fun} · {self._detail}" if self._detail else fun

    async def _rotate_progress(self) -> None:
        """Skift kokkens tekst med jævne mellemrum, så længe der arbejdes."""
        while self.generating:
            await asyncio.sleep(ROTATE_SECONDS)
            if not self.generating:
                return
            self._show_progress()
            self._push()

    @callback
    def async_stop_work(self) -> None:
        """Integrationen lukkes: stop kokken, så han ikke gemmer oven i det, der læses ind igen."""
        self._closed = True
        if self._work_task is not None and not self._work_task.done():
            self._cancel_requested = True
            self._work_task.cancel()

    async def async_cancel(self) -> None:
        """Stop kokken: den menu, der laves nu, droppes, og den gamle bliver stående."""
        task = self._work_task
        waiting = self.retry is not None
        await self.async_drop_retry()  # stoppes han, prøver han heller ikke igen
        if task is None or task.done():
            if waiting:
                self.last_error = None
                self.notify()
                return
            raise ServiceValidationError(self.tr("not_generating"))
        self._cancel_requested = True
        task.cancel()
        # Vent, til arbejdet er stoppet, så tilstanden er ryddet op, når kaldet er færdigt.
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await asyncio.wait({task}, timeout=10)

    async def async_generate(
        self,
        *,
        dinners: int | None = None,
        max_minutes: int | None = None,
        wishes: str | None = None,
        theme: str | None = None,
        start: date | None = None,
        period: str | None = None,
        diets: list[str] | None = None,
        spice: str | None = None,
        saving: bool | None = None,
        max_stores: int | None = None,
        favorite_stores: list[str] | None = None,
        weekdays: list[int] | None = None,
        leftovers: str | None = None,
        use_up: bool = False,
        automatic: bool = False,
    ) -> PlanOutcome:
        """Lav en ny menu og indkøbsliste.

        ``automatic``: lavet af tidsplanen, så der gives besked bagefter.
        ``period``: "rest_of_week" (i dag til og med søndag) eller "next_week" (fra mandag).
        """
        if period is not None:
            now = dt_util.now().date()
            start = next_monday(now) if period == "next_week" else now

        kept = self.kept_dinners()

        async def work() -> PlanOutcome:
            settings = self.settings
            overrides: dict[str, Any] = {}
            if dinners is not None:
                overrides["dinners"] = dinners
                overrides["weekdays"] = ()  # et antal retter betyder dage i træk
            if weekdays is not None:
                days = tuple(sorted({int(d) for d in weekdays if 0 <= int(d) <= 6}))
                overrides["weekdays"] = () if len(days) == 7 else days
            if period == "rest_of_week":
                chosen = replace(settings, **overrides)
                left = rest_of_week(start, chosen.dinners, chosen.weekdays)
                if not left:
                    raise PlanError(self.tr("no_days_this_week"))
                overrides["dinners"] = len(left)
                overrides["weekdays"] = tuple(d.weekday() for d in left) if chosen.weekdays else ()
            if leftovers is not None:
                overrides["leftovers"] = leftovers
            if max_minutes is not None:
                overrides["max_minutes"] = max_minutes
            if wishes is not None:
                overrides["wishes"] = wishes
            elif used_wishes:
                extra = self.tr("next_wishes_prompt", wishes=used_wishes)
                overrides["wishes"] = " ".join(w for w in (settings.wishes, extra) if w)
            if used_theme:
                extra = self.tr("next_theme_prompt", theme=used_theme)
                before = overrides.get("wishes", settings.wishes)
                overrides["wishes"] = " ".join(w for w in (before, extra) if w)
            if diets is not None:
                overrides["diets"] = valid_diets(diets)
            if spice is not None:
                overrides["spice"] = valid_spice(spice)
            if saving is not None:
                overrides["pool_factor"] = max(settings.pool_factor, 2) if saving else 1
            if use_up:
                overrides["use_up"] = True
            if max_stores is not None:
                overrides["max_stores"] = max(0, min(9, int(max_stores)))
            if favorite_stores is not None:
                overrides["favorite_stores"] = clean_favorites(favorite_stores)[:MAX_FAVORITES]
            if overrides:
                settings = replace(settings, **overrides)

            await self.async_pick_ai()  # svarer AI'en ikke, siges det nu og ikke om en halv time
            today = dt_util.now().date()
            begin = start or default_start(today)
            waste = await self.async_waste_hints(begin)
            if waste:
                settings = replace(settings, food_waste=tuple(waste))
            outcome = await make_plan(
                ask=self.ask_ai,
                provider=self.provider(),
                location=self.location,
                persons=self.persons,
                pantry=self.pantry,
                history=self.history,
                settings=settings,
                today=today,
                start=begin,
                previous=[d for d in self.dinners if d not in kept],
                prices=self._price_book(today),
                shelves=self.shelves,
            )
            if used_theme:
                outcome.notes.insert(0, self.tr("next_theme_note", theme=used_theme))
            if self.spare_active:
                outcome.notes.append(self.tr("ai_spare_note"))
            return outcome

        used_wishes = self.next_wishes.strip() if wishes is None else ""
        used_theme = " ".join((self.next_theme if theme is None else theme).split())[:MAX_THEME]
        if not self.generating:
            today = dt_util.now().date()
            await self.async_update_busy(start or default_start(today))
        try:
            outcome = await self._locked(work, timed=True)
        except CancelledByUser as err:
            self.hass.bus.async_fire(
                EVENT_PLAN_FAILED, {"error": str(err), "automatic": automatic, "cancelled": True}
            )
            raise
        except ServiceValidationError as err:
            if self.generating:  # en anden menu er i gang: det er ikke en fejl i denne
                raise
            self.hass.bus.async_fire(EVENT_PLAN_FAILED, {"error": str(err), "automatic": automatic})
            if automatic and self.retry is None:  # ellers står ``RetryMixin`` for beskeden
                await self.async_send_notification(
                    self.tr("notify_failed_title"), self.tr("notify_failed", err=err)
                )
            raise
        # De gamle dage, den nye menu ikke dækker, kommer i historikken, før de forsvinder.
        new_start = min((d.day for d in outcome.dinners), default=dt_util.now().date())
        self._archive(d for d in self.dinners if d.day < new_start or self._was_cooked(d))
        # Laves menuen søndag og starter mandag, skal søndagens ret stadig stå der til i aften.
        today = dt_util.now().date()
        keep = [d for d in self.dinners if today <= d.day < new_start]
        if period == "rest_of_week":  # retterne i næste uge røres ikke
            taken = {d.day for d in outcome.dinners}
            keep = [d for d in self.dinners if d.day >= next_monday(today) and d.day not in taken]
            keep += [d for d in self.dinners if today <= d.day < new_start]
        # Gæster og måltider fra fryseren er aftalt og bliver stående.
        taken = {d.day for d in (*outcome.dinners, *keep)}
        agreed = [d for d in kept if d in self.dinners]
        keep += [d for d in agreed if d.day not in taken]
        if used_wishes and self.next_wishes.strip() == used_wishes:
            self.next_wishes = ""
        if used_theme and self.next_theme == used_theme:
            self.next_theme = ""
        # Vælger man selv dagene, mangler der måske stadig at blive købt ind til de dage, der
        # bliver stående. Er alt til retten krydset af, skal der ikke købes ind igen.
        await self._start_menu(
            outcome, keep, unbought=keep if period else agreed, automatic=automatic
        )
        if automatic:
            await self.async_send_notification(
                self.tr("notify_ready_title"),
                self.menu_summary(),
                actions=self.ready_actions(),
                targets=self.ready_targets(),
            )
        return outcome

    async def _start_menu(
        self,
        outcome: PlanOutcome,
        keep: list[PlannedDinner],
        *,
        unbought: Iterable[PlannedDinner],
        automatic: bool = False,
    ) -> None:
        """En ny menu begynder, og det, der hørte til den gamle liste, forsvinder.

        ``keep`` er dage fra den gamle menu, der bliver stående. Mangler der stadig at blive købt
        ind til en af dem i ``unbought``, kommer dens varer med på den nye liste."""
        missing = self._still_to_buy(unbought)
        self.settle_extras(self.rows())
        self._apply(outcome, keep=keep)
        self.carried = {d.day.isoformat() for d in keep} - missing
        self.approved_at = None  # en ny menu skal godkendes igen
        # Dagene, hvor I spiser ude, bliver husket, men de gamle retter hører til den gamle menu.
        today = dt_util.now().date().isoformat()
        self.eating_out = {k: [] for k in self.eating_out if k >= today}
        # Egne varer bliver stående, også de afkrydsede, til I selv rydder listen.
        self.checked = {k for k in self.checked if k.startswith(("manual:", "ext:"))}
        self.removed = set()
        self.bought = {}  # det købte bliver på lageret; det hører bare ikke til en række mere
        self.paid = {}
        self._prune_cooked()
        # En ny ret er ikke sprunget over, fordi den gamle på dagen var det.
        self.skipped &= {d.day.isoformat() for d in keep}
        self.milk_ok = {}
        self.shifted, self.dropped = set(), {}
        self.suggestions, self.reviewed_at = [], None  # hørte til den gamle liste
        await self.async_save()
        if missing or self.list_stale or any(e.shopped for e in self.extras):
            await self._recount(self.dinners, quiet=True)
        self.notify()
        self.hass.bus.async_fire(
            EVENT_PLAN_READY,
            {
                "automatic": automatic,
                "dinners": [
                    {"date": d.day.isoformat(), "dish": d.dish.name} for d in outcome.dinners
                ],
                "estimated_total": self.shopping.estimated_total,
            },
        )

    def _still_to_buy(self, dinners: Iterable[PlannedDinner]) -> set[str]:
        """Dage, hvor mindst én af rettens varer stadig står på listen uden at være krydset af."""
        missing = [
            r.item.name for r in self.rows() if r.item is not None and r.key not in self.checked
        ]
        return {
            key
            for d in dinners
            if not d.frozen
            and (key := d.day.isoformat()) not in self.carried | set(self.cooked) | self.skipped
            and any(name_matches(i.match_name, m) for i in d.dish.ingredients for m in missing)
        }

    def menu_summary(self) -> str:
        """Kort tekst om menuen, fx til en notifikation."""
        names = WEEKDAYS[self.language]
        lines = [
            f"{names[d.day.weekday()][:3]}: {d.dish.name}"
            for d in self.dinners
            if d.day.isoformat() not in self.carried
        ]
        total = self.shopping.estimated_total
        if total:
            lines.append(self.tr("notify_total", total=f"{total:.0f}"))
        warning = self.budget_warning()
        if warning:
            lines.append(warning)
        return "\n".join(lines)

    def ready_actions(self) -> list[dict[str, str]]:
        """Knapper på telefonbeskeden, når menuen er klar: godkend eller byt den dyreste ret."""
        return [
            {"action": ACTION_APPROVE, "title": self.tr("action_approve")},
            {"action": ACTION_SWAP_PRICIEST, "title": self.tr("action_swap_priciest")},
        ]

    async def async_send_notification(
        self,
        title: str,
        message: str,
        *,
        notification_id: str = DOMAIN,
        actions: list[dict[str, str]] | None = None,
        targets: list[str] | None = None,
        level: str = "normal",
    ) -> None:
        """Send en besked. Uden valgt modtager vises den som notifikation i Home Assistant.

        ``actions`` er knapper på telefonen (kun for klassiske notify-tjenester som mobile_app).
        """
        if not self.options.get(CONF_NOTIFY, True):
            return
        targets = targets or notify_targets(self.options.get(CONF_NOTIFY_TARGET))
        if not targets:
            try:
                await self.hass.services.async_call(
                    "persistent_notification",
                    "create",
                    {"title": title, "message": message, "notification_id": notification_id},
                    blocking=True,
                )
            except HomeAssistantError as err:
                _LOGGER.warning("Beskeden kunne ikke vises i Home Assistant: %s", err)
            return
        for target in targets:
            await self._send_to(target, title, message, actions, tag=notification_id, level=level)

    async def _send_to(
        self,
        target: str,
        title: str,
        message: str,
        actions: list[dict[str, str]] | None = None,
        url: str = "",
        tag: str = DOMAIN,
        level: str = "now",
    ) -> None:
        """Send til én modtager. En fejl hos én stopper ikke de andre."""
        name = target.removeprefix("notify.")
        try:
            if self.hass.services.has_service("notify", name):
                # En klassisk notify-tjeneste, fx notify.mobile_app_simons_iphone
                data: dict[str, Any] = {"title": title, "message": message}
                if actions and name.startswith("mobile_app"):
                    data["data"] = {"actions": actions, "tag": tag}
                elif url and name.startswith("mobile_app"):
                    data["data"] = {"url": url, "clickAction": url}  # iPhone og Android
                await post.send(self.hass, name, data, level)
            elif self.hass.states.get(f"notify.{name}") is not None:
                # En notify-entitet
                await self.hass.services.async_call(
                    "notify",
                    "send_message",
                    {"entity_id": f"notify.{name}", "title": title, "message": message},
                    blocking=True,
                )
            else:
                _LOGGER.warning("Fandt ikke %s, så beskeden blev ikke sendt", target)
        except Exception as err:  # en andens integration må ikke stoppe os
            _LOGGER.warning("Beskeden kunne ikke sendes til %s: %s", target, err)

    async def async_replace(
        self,
        *,
        dates: list[date] | None = None,
        dishes: list[str] | None = None,
        wishes: str | None = None,
        max_minutes: int | None = None,
    ) -> PlanOutcome:
        """Skift en eller flere retter på menuen ud med nye. De øvrige røres ikke."""
        if not self.dinners:
            raise ServiceValidationError(self.tr("no_menu_to_change"))
        days: list[date] = list(dates or [])
        for name in dishes or []:
            match = next((d for d in self.dinners if same_dish(d.dish.name, name)), None)
            if match is None:
                known = ", ".join(d.dish.name for d in self.dinners)
                raise ServiceValidationError(self.tr("not_on_menu", name=name, known=known))
            days.append(match.day)
        if not days:
            raise ServiceValidationError(self.tr("say_which"))
        if not any(d.day in days for d in self.dinners):
            raise ServiceValidationError(self.tr("no_days"))
        if any(d.isoformat() in self.cooked for d in days):
            # Det, retten brugte fra lageret, er trukket; en ny ret ville tælle forkert.
            raise ServiceValidationError(self.tr("easy_cooked"))

        async def work() -> PlanOutcome:
            return await replace_dishes(
                ask=self.ask_ai,
                provider=self.provider(),
                location=self.location,
                persons=self.persons,
                pantry=self.pantry,
                history=self.history,
                settings=self.settings_on(days),
                today=dt_util.now().date(),
                current=self.dinners,
                days=days,
                wishes=wishes or "",
                prices=self._price_book(dt_util.now().date()),
                shelves=self.shelves,
                max_minutes=max_minutes,
                done=self.done_days(self.dinners) - set(days),
            )

        before = {d.day: d.dish.name for d in self.dinners}
        outcome = await self._locked(work)
        self._apply(outcome)
        self.carried -= {d.isoformat() for d in days}
        # Dage med en ny ret: svar om mælk og "sprunget over" hørte til den gamle ret.
        for dinner in self.dinners:
            if before.get(dinner.day) not in (None, dinner.dish.name):
                self.milk_ok.pop(dinner.day.isoformat(), None)
                self.skipped.discard(dinner.day.isoformat())
        await self.async_save()
        self.notify()
        return outcome

    async def async_set_guests(
        self,
        day: date,
        *,
        extra_adults: int | None = None,
        extra_children: int | None = None,
        absent: list[str] | None = None,
    ) -> PlanOutcome | None:
        """Sæt ekstra gæster på en dag, eller meld nogen fra den dag. AI'en bruges ikke.

        Kun de felter, der er givet, ændres. Retterne er de samme: mængderne på indkøbslisten og
        priserne regnes om for hele ugen.
        """
        current = next((d for d in self.dinners if d.day == day), None)
        if current is None:
            known = ", ".join(d.day.isoformat() for d in self.dinners) or "-"
            raise ServiceValidationError(self.tr("no_such_day", day=day.isoformat(), known=known))
        adults = current.extra_adults if extra_adults is None else extra_adults
        children = current.extra_children if extra_children is None else extra_children
        if not (0 <= adults <= MAX_GUESTS and 0 <= children <= MAX_GUESTS):
            raise ServiceValidationError(self.tr("guests_range"))
        away = current.absent if absent is None else self._person_ids(absent)
        changed = replace(current, extra_adults=adults, extra_children=children, absent=away)
        if changed == current:
            return None
        today = dt_util.now().date()
        portions = household_portions(self.persons, today)
        if day_units(portions, extra_adults=adults, extra_children=children, absent=away) <= 0:
            raise ServiceValidationError(self.tr("guests_nobody"))
        dinners = [changed if d.day == day else d for d in self.dinners]
        return await self._refresh(dinners)

    async def async_set_leftovers(self, day: date, leftovers: bool = True) -> PlanOutcome | None:
        """Lav dobbelt på ``day``, og spis rester dagen efter. Eller slå resterne fra igen.

        At slå rester til bruger ikke AI'en: dagen efter får samme ret, og indkøbslisten regnes om.
        At slå dem fra giver dagen efter en ny ret, og det bruger AI'en.
        """
        source = next((d for d in self.dinners if d.day == day), None)
        if source is None:
            known = ", ".join(d.day.isoformat() for d in self.dinners) or "-"
            raise ServiceValidationError(self.tr("no_such_day", day=day.isoformat(), known=known))
        following = next((d for d in self.dinners if d.day == day + timedelta(days=1)), None)
        if leftovers:
            if source.is_leftovers:
                raise ServiceValidationError(self.tr("leftovers_of_leftovers"))
            if following is None:
                raise ServiceValidationError(self.tr("leftovers_no_next_day"))
            if following.eats_from(day):
                return None
            if any(d.eats_from(following.day) for d in self.dinners):
                raise ServiceValidationError(self.tr("leftovers_next_has_leftovers"))
            changed = replace(following, dish=source.dish, leftovers_from=day, frozen="", freeze=0)
            history = list(self.history.entries)
            # Retten, der var planlagt den dag, er ikke spist, så den tæller ikke i historikken.
            self.history.entries = [
                e
                for e in self.history.entries
                if not (
                    e.verdict is None
                    and e.served_on == following.day
                    and same_dish(e.dish, following.dish.name)
                )
            ]
            dinners = [changed if d.day == following.day else d for d in self.dinners]
            try:
                return await self._refresh(dinners)
            except Exception:
                self.history.entries = history
                raise
        if following is None or not following.eats_from(day):
            return None
        return await self.async_replace(dates=[following.day])

    async def async_swap_days(self, day: date, other: date) -> None:
        """Byt retterne på to dage. AI'en bruges ikke.

        Retten flytter, men dagen beholder sit: gæster, hvem der er med, og om der laves dobbelt
        til rester. Laves der dobbelt på en dag, er resterne dagen efter den ret, der nu står der.
        Restedage, dage der er gået, og retter der er lavet, kan ikke flyttes.
        """
        if day == other:
            return
        today = dt_util.now().date()
        found = {d.day: d for d in self.dinners}
        known = ", ".join(d.day.isoformat() for d in self.dinners) or "-"
        for wanted in (day, other):
            dinner = found.get(wanted)
            if dinner is None:
                raise ServiceValidationError(
                    self.tr("no_such_day", day=wanted.isoformat(), known=known)
                )
            if dinner.is_leftovers:
                raise ServiceValidationError(self.tr("swap_leftovers"))
            if wanted < today or wanted.isoformat() in self.cooked:
                raise ServiceValidationError(self.tr("swap_done", day=wanted.isoformat()))
        a, b = found[day], found[other]
        moved = {day: b.dish, other: a.dish}
        dinners = [
            replace(d, dish=moved[d.day])
            if d.day in moved
            else replace(d, dish=moved[d.leftovers_from])
            if d.leftovers_from in moved
            else d
            for d in self.dinners
        ]
        ka, kb = day.isoformat(), other.isoformat()
        before = (list(self.history.entries), dict(self.milk_ok), set(self.skipped))
        # Historikken skal vise den dag, retten nu bliver spist.
        entries = []
        for e in self.history.entries:
            if e.verdict is None and e.served_on == day and same_dish(e.dish, a.dish.name):
                e = replace(e, served_on=other)
            elif e.verdict is None and e.served_on == other and same_dish(e.dish, b.dish.name):
                e = replace(e, served_on=day)
            entries.append(e)
        self.history.entries = entries
        # Svar om mælk hører til retten, så de flytter med.
        milk_a, milk_b = self.milk_ok.pop(ka, None), self.milk_ok.pop(kb, None)
        if milk_a:
            self.milk_ok[kb] = milk_a
        if milk_b:
            self.milk_ok[ka] = milk_b
        # Var en af dem sprunget over, bliver begge retter lavet nu.
        again = self.skipped & {ka, kb}
        if again:
            self.skipped -= again
            self.history.record_served(b.dish.name, day)
            self.history.record_served(a.dish.name, other)
        # Er mængderne de samme på begge dage, er indkøbslisten den samme. Ellers regnes den om.
        involved = [a, b, *(d for d in self.dinners if d.leftovers_from in moved)]
        same_amounts = (
            a.extra_adults == b.extra_adults
            and a.extra_children == b.extra_children
            and a.absent == b.absent
            and a.freeze == b.freeze
            and len(involved) == 2
            and not again
        )
        if same_amounts:
            self.dinners = dinners
            # Er der købt ind til den ene ret, er der stadig det, når den flytter.
            if len(self.carried & {ka, kb}) == 1:
                self.carried ^= {ka, kb}
            await self.async_save()
            self.notify()
            return
        try:
            await self._refresh(dinners)
        except Exception:
            # Listen kunne ikke regnes om, så menuen er som før.
            self.history.entries, self.milk_ok, self.skipped = before
            raise

    def _person_ids(self, names: list[str]) -> tuple[str, ...]:
        """Id'er på de personer, der er nævnt med navn (eller id)."""
        found: list[str] = []
        for name in names:
            wanted = name.strip().casefold()
            match = next(
                (p for p in self.persons if p.id == name or p.name.strip().casefold() == wanted),
                None,
            )
            if match is None:
                known = ", ".join(p.name for p in self.persons)
                raise ServiceValidationError(self.tr("unknown_person", name=name, known=known))
            if match.id not in found:
                found.append(match.id)
        return tuple(found)

    def _apply(
        self,
        outcome: PlanOutcome,
        *,
        refresh: bool = False,
        keep: Iterable[PlannedDinner] = (),
    ) -> None:
        if refresh:
            # Er en dag fra den forrige menu ændret, skal der også købes ind til den.
            self.carried &= {d.isoformat() for d in self.done_days(outcome.dinners)}
        self.dinners = sorted([*keep, *outcome.dinners], key=lambda d: d.day)
        self.shopping = outcome.shopping
        self.settle_bought()
        names = {d.dish.name for d in self.dinners}
        self.why = {k: v for k, v in {**self.why, **outcome.why}.items() if k in names}
        self.prune_adjusted()
        if refresh:
            # Samme menu, nye mængder: de gamle noter om valg af retter og butikker gælder stadig.
            self.notes = [*self.notes, *(n for n in outcome.notes if n not in self.notes)]
        else:
            self.notes = outcome.notes
            self.generated_at = dt_util.now()
        if outcome.spares is not None:
            self.spares = list(outcome.spares)
        on_menu = [d.dish.name for d in self.dinners]
        self.spares = [
            x for x in self.spares if not any(same_dish(x.dish.name, n) for n in on_menu)
        ]
        self.household_units = outcome.household.total_units
        # Er en opskrift lagt på en dag, mens listen blev lavet, er den ikke med endnu.
        self.list_stale, self._extras_changed = self._extras_changed, False
        self.chains = [c.business.name for c in outcome.chains]
        # Dage, der er gået eller lavet, er ikke med i den nye beregning, men beholder deres pris.
        old = {k: v for k, v in self.dish_costs.items() if k in names}
        self.dish_costs = {**old, **outcome.dish_costs}
        self.main_store = outcome.main_store
        self.start_salling_fill()

    def current_dinner(self, today: date | None = None) -> PlannedDinner | None:
        """Dagens ret, eller den seneste, der har været, hvis der ikke er en i dag."""
        today = today or dt_util.now().date()
        exact = [d for d in self.dinners if d.day == today]
        if exact:
            return exact[0]
        past = [d for d in self.dinners if d.day < today]
        return max(past, key=lambda d: d.day) if past else None

    async def async_rate(
        self, dish: str | None, verdict: Verdict, disliked_by: list[str] | None
    ) -> str:
        """Bedøm en ret. Returnerer retten, der blev bedømt."""
        today = dt_util.now().date()
        if not dish:
            current = self.current_dinner(today)
            if current is None:
                raise ServiceValidationError(self.tr("no_dish_to_rate"))
            dish = current.dish.name

        ids = list(self._person_ids(disliked_by or []))
        if verdict is not Verdict.DISLIKE and ids:
            raise ServiceValidationError(self.tr("only_dislike_people"))

        planned = next((d for d in self.dinners if same_dish(d.dish.name, dish)), None)
        self.history.rate(
            planned.dish.name if planned else dish,
            verdict,
            today,
            disliked_by=tuple(ids),
            served_on=planned.day if planned else None,
        )
        await self.async_save()
        self.notify()
        return planned.dish.name if planned else dish

    async def async_add_pantry(self, item: PantryItem) -> None:
        self.pantry.add(item)
        self._pantry_changed()
        await self.async_save()
        self.notify()

    async def async_add_pantry_text(
        self,
        text: str,
        *,
        use_first: bool = True,
        expires: date | None = None,
        frozen: bool = False,
    ) -> list[PantryItem]:
        """Læg ting på lageret ud fra fri tekst: "2 kg kartofler, 6 æg, mælk"."""
        # En kopieret besked har flere linjer. Hilsner og punkttegn skal ikke på lageret
        many = len(text.strip().splitlines()) > 1
        parts = [p for _, p in split_message(text)] if many else split_pantry_text(text)
        try:
            items = [parse_pantry_text(part) for part in parts]
        except ValueError as err:
            raise ServiceValidationError(self.tr("pantry_parse", text=text)) from err
        if not items:
            raise ServiceValidationError(self.tr("pantry_parse", text=text))
        items = [
            replace(i, use_first=use_first, expires=expires, frozen=frozen or i.frozen)
            for i in items
        ]
        for item in items:
            self.pantry.add(item)
        self._pantry_changed()
        await self.async_save()
        self.notify()
        return items

    async def async_remove_pantry(self, name: str) -> bool:
        removed = self.pantry.remove(name)
        if removed:
            self._pantry_changed()
            await self.async_save()
            self.notify()
        return removed

    def _pantry_changed(self) -> None:
        """Indkøbslisten er lavet med det gamle lager. Den kan regnes om uden at spørge AI'en."""
        if self.has_plan:
            self.list_stale = True

    async def async_refresh_list(self) -> PlanOutcome:
        """Regn indkøbslisten og priserne om for den menu, der er. AI'en bruges ikke."""
        if not self.has_plan:
            raise ServiceValidationError(self.tr("no_menu_to_change"))
        return await self._refresh(self.dinners)

    def done_days(self, dinners: Iterable[PlannedDinner]) -> set[date]:
        """Dage, der ikke skal købes ind til igen: de er gået, eller maden er lavet.

        Dage fra den forrige menu tæller også med, så længe retten og mængderne er de samme."""
        today = dt_util.now().date()
        before = {d.day: d for d in self.dinners}
        found = set()
        for d in dinners:
            key = d.day.isoformat()
            same = before.get(d.day) == d
            gone = d.day < today or key in self.cooked or key in self.skipped
            if gone or (key in self.carried and same):
                found.add(d.day)
        return found

    async def _refresh(self, dinners: list[PlannedDinner]) -> PlanOutcome:
        today = dt_util.now().date()
        self.check_new_dishes(dinners)

        async def work() -> PlanOutcome:
            return await refresh_menu(
                provider=self.provider(),
                location=self.location,
                persons=self.persons,
                pantry=self.pantry,
                settings=self.settings,
                today=today,
                current=dinners,
                prices=self._price_book(today),
                shelves=self.shelves,
                done=self.done_days(dinners),
            )

        outcome = await self._locked(work)
        self._apply(outcome, refresh=True)
        await self.async_save()
        self.notify()
        return outcome

    # --- lageret: antal og forbrug ---------------------------------------------

    async def async_update_pantry(
        self,
        name: str,
        *,
        amount: float | None = None,
        unit: str | None = None,
        delta: float | None = None,
        use_first: bool | None = None,
        expires: date | None = None,
        clear_expires: bool = False,
        frozen: bool | None = None,
    ) -> PantryItem | None:
        """Ret en ting på lageret: sæt mængden, læg til eller træk fra, eller ret resten.

        Kommer mængden ned på 0, fjernes tingen. Returnerer tingen, som den er nu (None = væk).
        """
        current = self.pantry.get(name) or self.pantry.find(name)
        if current is None:
            raise ServiceValidationError(self.tr("not_in_pantry", name=name))
        if (
            all(v is None for v in (amount, delta, use_first, expires, unit, frozen))
            and not clear_expires
        ):
            raise ServiceValidationError(self.tr("pantry_amount"))
        # Har tingen to mængder ("200 g + 1 pose"), rettes den, enheden passer til. En helt ny
        # enhed erstatter dem begge, som når man retter en ting med én mængde.
        parts, index = current.parts(), 0
        base = to_base(1.0, unit) if unit and (amount is not None or delta is not None) else None
        if len(parts) > 1 and base is not None:
            found = current.part_for(base.unit)
            if found is not None:
                index = found
            elif amount is not None:
                parts = parts[:1]
        item = parts[index]
        if amount is not None:
            item = replace(item, amount=float(amount), unit=unit or item.unit or "stk").measured()
            unit = None  # enheden hører til mængden og er brugt
        elif unit is not None and item.amount is not None and delta is None:
            item = replace(item, unit=unit)
        if delta is not None:
            try:
                item = step_pantry_item(item, float(delta), unit)
            except ValueError as err:
                raise ServiceValidationError(
                    self.tr("pantry_other_unit_change", name=current.name, unit=unit or "")
                ) from err
        if use_first is not None:
            item = replace(item, use_first=use_first)
        if frozen is not None:
            # I fryseren gælder den korte holdbarhed ikke længere.
            item = replace(item, frozen=frozen, expires=None if frozen else item.expires)
        if expires is not None or clear_expires:
            item = replace(item, expires=expires)
        left = item.base_amount() if delta is not None and delta < 0 else None
        # Et halvt gram fra en afrunding er ikke en rest.
        if (item.amount is not None and item.amount <= 1e-9) or (left and left.value < 0.0005):
            parts.pop(index)
        else:
            parts[index] = item
        result = item.with_parts(parts)
        self.pantry.set_item(current.name, result)
        if amount is not None or delta is not None:
            # Man har lige set efter, så der spørges ikke igen foreløbig.
            self.stock.confirm(current.name, dt_util.now().date())
        self._pantry_changed()
        await self.async_save()
        self.notify()
        return result

    def _uses(self, dinner: PlannedDinner) -> list[Use]:
        """Det, retten bruger den dag, i den mængde, der laves (med rester, gæster osv.)."""
        if dinner.is_leftovers:
            return []
        cook = self.cook_units(dinner)
        factor = cook / dinner.dish.base_servings if dinner.dish.base_servings else 1.0
        return [
            Use(i.match_name, i.amount * factor, i.unit)
            for i in dinner.dish.ingredients
            if i.amount > 0
        ]

    async def async_mark_cooked(self, day: date, cooked: bool = True) -> list[PantryItem]:
        """Retten på ``day`` er lavet: træk det, den brugte, fra lageret. Eller fortryd det.

        Returnerer det, der blev trukket fra (eller lagt tilbage).
        """
        key = day.isoformat()
        dinner = next((d for d in self.dinners if d.day == day), None)
        if cooked:
            if dinner is None:
                known = ", ".join(d.day.isoformat() for d in self.dinners) or "-"
                raise ServiceValidationError(self.tr("no_such_day", day=key, known=known))
            if key in self.cooked:
                return []
            if key in self.skipped:
                # Alligevel lavet: den tæller som spist igen, og dagen efter er rester igen.
                await self.async_skip(day, False)
                dinner = next(d for d in self.dinners if d.day == day)
            taken = consume(self.pantry, self._uses(dinner))
            self.cooked[key] = taken
            self.note_rescued(day, taken)
            self._record_meal(dinner)
            self.stash(dinner)
            self.note_eaten(dinner, True)
        else:
            if key not in self.cooked:
                raise ServiceValidationError(self.tr("not_cooked_yet", day=key))
            self.check_unstash(day)
            self.unstash(day)
            if dinner is not None:
                self.note_eaten(dinner, False)
            taken = self.cooked.pop(key)
            self.forget_rescued(day)
            for item in taken:
                self.pantry.add(item)
            self.ledger.forget_meal(day)
        if taken:
            self._pantry_changed()
        await self.async_save()
        self.notify()
        return taken

    async def async_skip(self, day: date, skipped: bool = True) -> None:
        """Retten blev ikke lavet (I fik en anden idé). Så trækkes intet fra lageret, og retten
        tæller ikke som spist. Var den allerede trukket, lægges det tilbage."""
        key = day.isoformat()
        dinner = next((d for d in self.dinners if d.day == day), None)
        if dinner is None:
            known = ", ".join(d.day.isoformat() for d in self.dinners) or "-"
            raise ServiceValidationError(self.tr("no_such_day", day=key, known=known))
        if skipped:
            self.check_unstash(day)
            self.unstash(day)
            self.note_eaten(dinner, False)
            returned = self.cooked.pop(key, [])
            self.forget_rescued(day)
            for item in returned:
                self.pantry.add(item)
            if returned:
                self._pantry_changed()
            self.skipped.add(key)
            self.ledger.forget_meal(day)
            # Ikke spist: retten må gerne komme igen snart.
            self._unserve(dinner)
        else:
            if key in self.skipped:  # måltidet kan være lagt på en anden dag imens
                self.check_frozen([dinner])
            self.skipped.discard(key)
            if dinner.counts:
                self.history.record_served(dinner.dish.name, day)
        dinners = self.dinners if self._lock.locked() else self._shift_leftovers(day, skipped)
        if (day >= dt_util.now().date() or dinners != self.dinners) and not self._lock.locked():
            # Det, retten skulle have brugt, skal ikke købes. Andre retters del bliver stående.
            await self._recount(dinners, quiet=True)
            return
        if self._lock.locked() and day >= dt_util.now().date():
            self._extras_changed = True  # listen, der laves nu, ved det ikke: vis, at den er gammel
        await self.async_save()
        self.notify()

    # --- historik ------------------------------------------------------------------

    @property
    def history_days(self) -> int:
        return valid_keep_days(self.options.get(CONF_HISTORY_DAYS))

    async def async_set_history_days(self, days: int) -> None:
        self._set_options(**{CONF_HISTORY_DAYS: valid_keep_days(days)})
        self.archive.prune(dt_util.now().date(), valid_keep_days(days))
        await self.async_save()
        self.notify()

    def _was_cooked(self, dinner: PlannedDinner) -> bool:
        return dinner.day.isoformat() in self.cooked

    def _archive(self, dinners: Iterable[PlannedDinner]) -> int:
        """Gem dagene i historikken, som de ser ud nu."""
        return self.archive.record_all(
            ArchivedDinner.from_attributes(self.dinner_attributes(d)) for d in dinners
        )

    async def async_archive_past(self, today: date | None = None) -> int:
        """Læg de dage, der er gået, i historikken. Kører lige efter midnat."""
        today = today or dt_util.now().date()
        settled = self.settle_meals(today)
        count = self._archive(d for d in self.dinners if d.day < today)
        before = len(self.archive.days)
        self.archive.prune(today, self.history_days)
        # En dag fra den forrige menu forsvinder, når den er spist og trukket fra lageret.
        waits = bool(self.options.get(CONF_AUTO_CONSUME, True))
        eaten = {
            d.day.isoformat()
            for d in self.dinners
            if d.day < today
            and (key := d.day.isoformat()) in self.carried
            and (not waits or key in self.cooked or key in self.skipped)
        }
        if eaten:
            self.carried -= eaten
            self.dinners = [d for d in self.dinners if d.day.isoformat() not in eaten]
            self._push()
        if count or settled or len(self.archive.days) != before:
            await self.async_save()
        return count

    def history_between(self, first: date, last: date) -> dict[str, Any]:
        """Retterne fra ``first`` til ``last``: historikken, ugens menu (den går forud, så det
        seneste er med) og, for ældre dage uden historik, bare navnet fra bedømmelserne."""
        today = dt_util.now().date()
        oldest = today - timedelta(days=self.history_days)
        first = max(first, oldest)
        days: dict[str, dict[str, Any]] = {}
        if first <= last:
            for item in self.archive.between(first, last):
                days[item.day.isoformat()] = {**item.to_dict(), "source": "archive"}
            for dinner in self.dinners:
                if first <= dinner.day <= last:
                    found = ArchivedDinner.from_attributes(self.dinner_attributes(dinner))
                    if found is not None:
                        days[dinner.day.isoformat()] = {**found.to_dict(), "source": "menu"}
            for entry in self.history.entries:
                key = entry.served_on.isoformat()
                if first <= entry.served_on <= last and key not in days:
                    days[key] = {
                        "day": key,
                        "dish": entry.dish,
                        "status": "planned",
                        "source": "names",
                    }
        names = WEEKDAYS[self.language]
        result = []
        for key in sorted(days):
            item = days[key]
            day = date.fromisoformat(key)
            entry = self.history.latest_for(item["dish"])
            verdict = None
            if entry is not None and entry.verdict is not None:
                verdict = entry.verdict.value
            result.append({**item, "weekday": names[day.weekday()], "verdict": verdict})
        first_known = min(
            [
                d
                for d in (
                    self.archive.first_day,
                    min((e.served_on for e in self.history.entries), default=None),
                    min((d.day for d in self.dinners), default=None),
                )
                if d is not None
            ],
            default=None,
        )
        return {
            "days": result,
            "keep_days": self.history_days,
            "oldest": max(first_known, oldest).isoformat() if first_known else None,
            "today": today.isoformat(),
        }

    async def async_auto_consume(self, today: date | None = None) -> list[str]:
        """Træk dagene, der er gået, fra lageret, hvis man ikke selv har markeret dem.

        Kører lige efter midnat. Returnerer de dage, der blev trukket."""
        if not self.options.get(CONF_AUTO_CONSUME, True):
            return []
        today = today or dt_util.now().date()
        start = self.consume_from or today
        done: list[str] = []
        for dinner in sorted(self.dinners, key=lambda d: d.day):
            key = dinner.day.isoformat()
            if dinner.day >= today or dinner.day < start or key in self.cooked:
                continue
            if key in self.skipped:
                continue
            self.cooked[key] = consume(self.pantry, self._uses(dinner))
            self.note_rescued(dinner.day, self.cooked[key])
            self._record_meal(dinner)
            done.append(key)
        if done:
            if any(self.cooked[k] for k in done):
                self._pantry_changed()
            self._prune_cooked(today)
            await self.async_save()
            self.notify()
        if self.ledger.purchases or self.ledger.receipts or self.ledger.meals:
            self.ledger.prune(today)
        return done

    def _prune_cooked(self, today: date | None = None) -> None:
        today = today or dt_util.now().date()
        oldest = today - timedelta(days=KEEP_COOKED_DAYS)
        self.cooked = {k: v for k, v in self.cooked.items() if date.fromisoformat(k) >= oldest}

    # --- købt på indkøbslisten -> lageret --------------------------------------

    @property
    def bought_to_pantry(self) -> bool:
        return bool(self.options.get(CONF_BOUGHT_TO_PANTRY, True))

    def _bought(self, rows: dict[str, Row], done: set[str], undone: set[str]) -> bool:
        """Læg afkrydsede varer fra menuen på lageret, og tag dem af igen, hvis krydset fjernes.

        Ændrer ikke ``list_stale``: det købte er jo til den menu, listen er lavet til.

        Prisen på det købte huskes også (se ``budget``), uanset om det lægges på lageret."""
        self._record_purchases(rows, done, undone)
        changed = False
        for key in undone:
            self.release_line(key)
            item = self.bought.pop(key, None)
            if item is not None and item.amount is not None and item.unit:
                consume(self.pantry, [Use(item.name, item.amount, item.unit)])
                changed = True
        if not self.bought_to_pantry:
            return changed
        for key in done:
            row = rows.get(key)
            if key in self.bought or row is None or row.item is None:
                continue
            shop = row.item
            if shop.amount is None or not shop.unit or shop.covered_by_pantry:
                continue
            # Hele pakken kommer på lageret: menuen trækker sit, når retten er lavet, og resten
            # (fx 200 g af en bakke på 700 g) står tilbage til en anden gang.
            amount = shop.bought_amount if shop.bought_amount else shop.amount
            purchase = self.ledger.purchases.get(f"{self.menu_id}|{key}")
            if receipt := self.claim_line(shop.label or shop.name, key):
                if purchase is not None:
                    purchase.receipt = receipt
                continue
            # Frisk kød, der bliver tilovers, holder ikke længe: sæt en holdbarhed på, så det
            # kommer øverst på lageret, i påmindelsen og først i næste menu.
            expires = (
                dt_util.now().date() + timedelta(days=MEAT_REST_DAYS)
                if shop.leftover > 0 and is_meat_tray(shop.name)
                else None
            )
            item = PantryItem(name=shop.name, amount=amount, unit=shop.unit, expires=expires)
            self.pantry.add(item)
            self.bought[key] = item
            if purchase is not None:
                purchase.stored = True
            changed = True
        return changed

    # --- priser og økonomi -----------------------------------------------------

    def _price_book(self, today: date) -> PriceBook:
        """Prishukommelsen, klar til at give skøn for i dag."""
        self.prices.today = today
        return self.prices

    @property
    def menu_id(self) -> str:
        """Id for den menu, indkøbslisten hører til, så samme vare ikke tælles som købt to gange."""
        return self.generated_at.isoformat() if self.generated_at else "menu"

    def _record_purchases(self, rows: dict[str, Row], done: set[str], undone: set[str]) -> None:
        """Husk prisen på varer fra menuen, der krydses af, og glem den, når krydset fjernes."""
        today = dt_util.now().date()
        for key in undone:
            if not self.ledger.forget_purchase(f"{self.menu_id}|{key}"):
                self.forget_own_purchase(key)
        for key in done:
            row = rows.get(key)
            if row is None:
                continue
            if row.item is None:
                self.record_own_purchase(row)
                continue
            if row.item.covered_by_pantry:
                continue
            item = row.item
            paid = self.paid.get(key)
            amount = (
                paid if paid is not None else item.price if item.price is not None else item.guess
            )
            if not amount:
                continue
            self.ledger.record_purchase(
                Purchase(
                    id=f"{self.menu_id}|{key}",
                    day=today,
                    name=item.display,
                    amount=float(amount),
                    store=item.store or row.store or "",
                    estimated=paid is None and item.price is None,
                    product=item.name,
                    qty=item.bought_amount or item.amount,
                    unit=item.unit,
                    saved=self.offer_saving(item, float(amount)),
                )
            )

    async def async_set_paid(self, key: str, price: float | None) -> None:
        """Skriv, hvad en vare fra menuen faktisk kostede (None = glem det igen).

        Varen krydses af, økonomien bruger beløbet, og prisen huskes, så skønnet over
        normalprisen passer bedre næste gang."""
        rows = {r.key: r for r in self.rows()}
        row = rows.get(key)
        if row is None or (row.item is not None and row.item.covered_by_pantry):
            raise ServiceValidationError(self.tr("paid_unknown"))
        if price is None:
            self.paid.pop(key, None)
            if key not in self.checked:  # at slette prisen er ikke at købe varen
                await self.async_save()
                self.notify()
                return
        else:
            if price <= 0:
                raise ServiceValidationError(self.tr("paid_positive"))
            price = round(float(price), 2)
            self.paid[key] = price
            today = dt_util.now().date()
            item = row.item
            # En tilbudspris er ikke normalprisen: den huskes ikke til skøn over normalpriser.
            if item is not None and not item.on_offer:
                # Prisen er for det, der blev købt (hele bakken), ikke kun det, menuen bruger.
                amount = item.bought_amount or item.amount
                self.prices.learn_paid(item.name, amount, item.unit, price, today)
        if key in self.checked:
            # Købet er allerede talt med: skift beløbet ud (samme dag som før).
            if row.item is None:
                bought_on = self.forget_own_purchase(key)
                self.record_own_purchase(row, bought_on)
                await self.async_save()
                self.notify()
                return
            old = self.ledger.purchases.get(f"{self.menu_id}|{key}")
            self._record_purchases(rows, set(), {key})
            self._record_purchases(rows, {key}, set())
            new = self.ledger.purchases.get(f"{self.menu_id}|{key}")
            if old is not None and new is not None:
                new.day, new.stored, new.receipt = old.day, old.stored, old.receipt
            await self.async_save()
            self.notify()
        else:
            await self.async_set_done([key], True)

    def _record_meal(self, dinner: PlannedDinner) -> None:
        """Husk, hvad retten kostede, da den blev lavet (også det, der kom fra lageret)."""
        if dinner.is_leftovers:
            return
        cook = self.cook_units(dinner)
        cost, guessed = price_meal(
            dinner.dish,
            cook,
            self.shopping,
            self._price_book(dt_util.now().date()),
            staples=self.staples,
        )
        if cost <= 0:
            return
        # Laves der dobbelt til rester, spises den anden halvdel dagen efter: prisen gælder begge.
        self.ledger.record_meal(
            MealCost(
                day=dinner.day,
                dish=dinner.dish.name,
                cost=cost,
                portions=cook,
                estimated_share=guessed,
            )
        )

    @property
    def budget(self) -> float:
        try:
            value = float(self.options.get(CONF_BUDGET) or 0)
        except (TypeError, ValueError):
            return 0.0
        return max(0.0, min(value, MAX_BUDGET))

    async def async_set_budget(self, amount: float) -> None:
        value = round(max(0.0, min(float(amount), MAX_BUDGET)))
        self._set_options(**{CONF_BUDGET: value})

    def planned_left(self) -> float:
        """Det, der står tilbage at købe på listen (ikke krydset af og ikke fjernet), i kr."""
        total = 0.0
        for row in self.rows():
            item = row.item
            if item is None or row.key in self.checked or item.covered_by_pantry:
                continue
            price = item.price if item.price is not None else item.guess
            total += price or 0.0
        return round(total, 2)

    def receipt_stores(self) -> list[str]:
        """Butikkerne til rullelisten under Kvitteringer: faste butikker, kæderne i nærheden og
        butikker fra tidligere kvitteringer først, så de almindelige danske kæder."""
        used = [r.store for r in sorted(self.ledger.receipts, key=lambda r: r.day, reverse=True)]
        known = [*self.favorite_stores, *self.chains, *(s for s in used if s)]
        return store_choices(known)

    def economy(self) -> dict[str, Any]:
        """Månedens økonomi til sensoren og kortet."""
        today = dt_util.now().date()
        data = self.ledger.summary(today, self.budget, self.planned_left())
        data["stores"] = self.receipt_stores()
        data["receipt_job"] = self.receipt_status()
        data["estimates"] = self.estimates_count()
        data["to_check"] = len(self._issues())
        data["week_report"] = self.week_report()
        return data

    async def async_add_receipt(
        self,
        amount: float,
        *,
        day: date | None = None,
        store: str = "",
        note: str = "",
    ) -> str:
        """Skriv, hvad en indkøbstur faktisk kostede. Returnerer kvitteringens id."""
        try:
            receipt = self.ledger.add_receipt(
                day or dt_util.now().date(), float(amount), store or "", note or ""
            )
        except (TypeError, ValueError) as err:
            raise ServiceValidationError(self.tr("receipt_amount")) from err
        self.ledger.prune(dt_util.now().date())
        await self.async_save()
        self.notify()
        return receipt.id

    async def _remove_media(self, media_id: str) -> None:
        """Slet et uploadet billede igen (kun fra Home Assistants egen mediemappe)."""
        if not media_id.startswith("media-source://media_source/"):
            return
        try:
            from homeassistant.components import media_source

            media = await media_source.async_resolve_media(self.hass, media_id, None)
        except Exception as err:
            _LOGGER.debug("Billedet %s kunne ikke findes: %s", media_id, err)
            return
        path = getattr(media, "path", None)
        if path is not None:
            await self.hass.async_add_executor_job(lambda: path.unlink(missing_ok=True))

    # --- nem aften ---------------------------------------------------------------

    @property
    def easy_minutes(self) -> int:
        try:
            value = int(self.options.get(CONF_EASY_MINUTES) or DEFAULT_EASY_MINUTES)
        except (TypeError, ValueError):
            value = DEFAULT_EASY_MINUTES
        return max(MIN_MINUTES, min(value, MAX_MINUTES))

    async def async_easy_evening(self, day: date | None = None) -> PlanOutcome:
        """Skift dagens ret (eller en anden dags) ud med noget hurtigt og nemt, helst af det, der
        er på lageret. Retter, der er lavet eller er rester, kan ikke skiftes."""
        if not self.dinners:
            raise ServiceValidationError(self.tr("no_menu_to_change"))
        today = dt_util.now().date()
        if day is None:
            # Den første dag fra i dag, der kan skiftes (ikke lavet og ikke en restedag).
            candidates = sorted(
                (
                    d
                    for d in self.dinners
                    if d.day >= today
                    and not d.is_leftovers
                    and d.day.isoformat() not in self.cooked
                ),
                key=lambda d: d.day,
            )
            if not candidates:
                raise ServiceValidationError(self.tr("easy_no_day"))
            day = candidates[0].day
        dinner = next((d for d in self.dinners if d.day == day), None)
        if dinner is None:
            known = ", ".join(d.day.isoformat() for d in self.dinners) or "-"
            raise ServiceValidationError(self.tr("no_such_day", day=day.isoformat(), known=known))
        if day.isoformat() in self.cooked:
            raise ServiceValidationError(self.tr("easy_cooked"))
        if dinner.is_leftovers:
            raise ServiceValidationError(self.tr("easy_leftovers"))
        minutes = self.easy_minutes
        return await self.async_replace(
            dates=[day],
            wishes=self.tr("easy_wish", minutes=minutes),
            max_minutes=minutes,
        )

    # --- lager, der snart udløber ---------------------------------------------------

    @property
    def expiry_days(self) -> int:
        raw = self.options.get(CONF_EXPIRY_DAYS, DEFAULT_EXPIRY_DAYS)
        try:
            return max(-1, min(int(raw), 14))
        except (TypeError, ValueError):
            return DEFAULT_EXPIRY_DAYS

    def expiring(self, today: date | None = None) -> list[PantryItem]:
        if self.expiry_days < 0:
            return []
        return self.pantry.expiring(today or dt_util.now().date(), self.expiry_days)

    def expiry_message(self, items: list[PantryItem], today: date) -> str:
        lines = []
        for item in items:
            if item.expires is None:
                continue
            delta = (item.expires - today).days
            if delta < 0:
                when = self.tr("expired_on", date=item.expires.strftime("%d.%m"))
            elif delta == 0:
                when = self.tr("expires_today")
            elif delta == 1:
                when = self.tr("expires_tomorrow")
            else:
                when = self.tr("expires_in", days=delta)
            lines.append(f"• {item.text(self.language)}: {when}")
        return "\n".join(lines)

    async def async_check_expiring(self, *, force: bool = False) -> list[PantryItem]:
        """Påmind om lager, der snart udløber. Højst én gang om dagen, medmindre ``force``."""
        today = dt_util.now().date()
        items = self.expiring(today)
        if not items or (not force and self.expiry_notified == today):
            return items
        self.expiry_notified = today
        await self.async_save()
        # Sin egen notifikation, så den ikke overskriver beskeden om ugens menu.
        await self.async_send_notification(
            self.tr("expiry_title", n=len(items)),
            self.expiry_message(items, today),
            notification_id=f"{DOMAIN}_pantry",
        )
        return items

    # --- egne opskrifter -----------------------------------------------------------

    @property
    def own_count(self) -> int:
        try:
            return max(0, min(int(self.options.get(CONF_OWN_COUNT, DEFAULT_OWN_COUNT)), 7))
        except (TypeError, ValueError):
            return DEFAULT_OWN_COUNT

    async def async_set_own_count(self, count: int) -> None:
        self._set_options(**{CONF_OWN_COUNT: max(0, min(int(count), 7))})
        self.notify()

    # --- spisetid og besked om at starte ---------------------------------------------

    @property
    def dinner_time(self) -> clock | None:
        raw = str(self.options.get(CONF_DINNER_TIME) or "").strip()
        if not raw:
            return None
        try:
            hour, minute = (int(x) for x in raw.split(":")[:2])
            return clock(hour, minute)
        except (TypeError, ValueError):
            return None

    @property
    def start_lead(self) -> int:
        try:
            return max(0, min(int(self.options.get(CONF_START_LEAD, DEFAULT_START_LEAD)), 120))
        except (TypeError, ValueError):
            return DEFAULT_START_LEAD

    async def async_set_dinner_time(self, value: str | None, lead: int | None = None) -> None:
        """Sæt spisetiden ("18:00"); tom slår beskeden fra."""
        text = str(value or "").strip()
        if text:
            try:
                hour, minute = (int(x) for x in text.split(":")[:2])
                text = clock(hour, minute).strftime("%H:%M")
            except (TypeError, ValueError) as err:
                raise ServiceValidationError(self.tr("dinner_time_bad")) from err
        changes: dict[str, Any] = {CONF_DINNER_TIME: text}
        if lead is not None:
            changes[CONF_START_LEAD] = max(0, min(int(lead), 120))
        self._set_options(**changes)
        self.notify()

    def start_time(self, dinner: PlannedDinner) -> datetime | None:
        """Hvornår man skal gå i gang for at spise til spisetiden."""
        eat = self.dinner_time
        if eat is None or dinner.is_leftovers:
            return None
        at = datetime.combine(dinner.day, eat, tzinfo=dt_util.get_default_time_zone())
        return at - timedelta(minutes=dinner.dish.minutes)

    async def async_check_start(self, now: datetime | None = None) -> bool:
        """Send beskeden om aftenens ret, når det er tid (én gang om dagen)."""
        now = now or dt_util.now()
        today = now.date()
        if self.dinner_time is None or self.start_notified == today:
            return False
        dinner = next((d for d in self.dinners if d.day == today), None)
        if dinner is None or dinner.is_leftovers:
            return False
        key = today.isoformat()
        if key in self.cooked or key in self.skipped:
            return False
        start = self.start_time(dinner)
        if start is None or now < start - timedelta(minutes=self.start_lead):
            return False
        eat = datetime.combine(today, self.dinner_time, tzinfo=start.tzinfo)
        if now >= eat:
            return False  # for sent til at være nyttig
        self.start_notified = today
        await self.async_save()
        fmt = "%H:%M"
        body = (
            self.tr("start_body_late", eat=eat.strftime(fmt), minutes=dinner.dish.minutes)
            if now >= start
            else self.tr(
                "start_body",
                start=start.strftime(fmt),
                eat=eat.strftime(fmt),
                minutes=dinner.dish.minutes,
            )
        )
        cook = self.cook_name(today)
        if cook:
            body = f"{self.tr('cook_line', name=cook)} {body}"
        await self.async_send_notification(
            self.tr("start_title", dish=dinner.dish.name),
            body,
            notification_id=f"{DOMAIN}_start",
            targets=self.cook_targets(today),
            level="now",
        )
        return True

    # --- ryd og nulstil ---------------------------------------------------------------

    async def async_clear_shopping(self) -> None:
        """Ryd MenuMates indkøbslister: menuens varer, egne varer og flueben.

        Menuen og lageret røres ikke, og det, der er købt, er stadig talt med i økonomien.
        Listen kan laves igen med *Regn indkøbslisten om*. Må MenuMate skrive på jeres almindelige
        liste, slettes varerne også dér; ellers røres jeres egne varer på den ikke."""
        ticked = {k for k in self.checked if not k.startswith("ext:")} | set(self.bought)
        await self._clear_external(lambda uid: True)
        self.close_rows(ticked)
        self.shopping = ShoppingList()
        self.manual_items = []
        self.manual_stores = {}
        self.checked = {k for k in self.checked if k.startswith("ext:")}
        self.removed = set()
        self.bought = {}
        self.paid = {}
        self.list_stale = self.has_plan
        self.extra_rows = {}
        self.suggestions, self.reviewed_at = [], None  # hørte til varerne på listen
        await self.async_save()
        self.notify()

    async def async_reset_memory(self, parts: list[str]) -> list[str]:
        """Glem dele af MenuMates hukommelse.

        - ``dishes``: hvilke retter I har haft (også historikken), og hvad I syntes om dem.
          Ugens menu bliver
          stående, og dens retter noteres igen som på menuen.
        - ``prices``: de priser, MenuMate har set.
        - ``economy``: køb, kvitteringer, det, der er smidt ud, og hvad måltiderne kostede.
        """
        chosen = [p for p in dict.fromkeys(parts) if p in RESET_PARTS]
        if not chosen:
            raise ServiceValidationError(self.tr("reset_what"))
        if self._lock.locked():
            # Mens kokken laver en menu, skriver den i historikken og prishukommelsen.
            raise ServiceValidationError(self.tr("busy"))
        if "dishes" in chosen:
            self.history = History()
            self.archive = Archive()
            for dinner in self.dinners:
                if dinner.counts and dinner.day.isoformat() not in self.skipped:
                    self.history.record_served(dinner.dish.name, dinner.day)
        if "prices" in chosen:
            self.prices = PriceBook()
            self.blocked, self.search_as = {}, {}
        if "economy" in chosen:
            self.ledger, self.thrown = Ledger(), []
        await self.async_save()
        self.notify()
        return chosen

    # --- basisvarer ------------------------------------------------------------

    def _set_options(self, **changes: Any) -> None:
        """Gem indstillinger, der ikke kræver en genstart (se ``LIGHT_OPTIONS``)."""
        new = {**self.entry.options, **changes}
        if new != dict(self.entry.options):
            self.hass.config_entries.async_update_entry(self.entry, options=new)

    def _write_staples(self, staples: list[str]) -> None:
        self._set_options(**{CONF_STAPLES: ", ".join(staples) if staples else NO_STAPLES})

    def find_staple(self, name: str) -> str | None:
        key = normalise_name(name)
        return next((s for s in self.staples if normalise_name(s) == key), None)

    async def async_add_staple(self, name: str) -> str:
        clean = " ".join(name.split()).strip(" ,")
        if not clean:
            raise ServiceValidationError(self.tr("item_needs_name"))
        if self.find_staple(clean):
            raise ServiceValidationError(self.tr("staple_exists", name=clean))
        self._write_staples([*self.staples, clean])
        if self.dinners:
            self.list_stale = True  # varen skal ikke købes mere
            await self.async_save()
        self.notify()
        return clean

    async def async_remove_staple(self, name: str) -> None:
        found = self.find_staple(name)
        if found is None:
            raise ServiceValidationError(self.tr("not_a_staple", name=name))
        self._write_staples([s for s in self.staples if s != found])
        self.remove_manual(manual_key(found))
        if self.dinners:
            self.list_stale = True
        await self.async_save()
        self.notify()

    def staple_store(self) -> str | None:
        """Butikken, basisvarer købes i: den første faste butik, ellers hovedbutikken."""
        favorites = self.favorite_stores
        return favorites[0] if favorites else self.main_store

    def missing_staples(self) -> set[str]:
        """Basisvarer, der står på indkøbslisten og ikke er købt endnu."""
        manual = {manual_key(t) for t in self.manual_items}
        return {
            s for s in self.staples if manual_key(s) in manual and manual_key(s) not in self.checked
        }

    async def async_staple_missing(self, name: str, missing: bool = True) -> None:
        """Vi mangler en basisvare: sæt den på indkøbslisten. Eller tag den af igen."""
        found = self.find_staple(name)
        if found is None:
            raise ServiceValidationError(self.tr("not_a_staple", name=name))
        key = manual_key(found)
        self.remove_manual(key)
        self.checked.discard(key)
        if missing:
            self.add_manual(found, self.staple_store())
        await self.async_save()
        self.notify()

    def staples_state(self) -> list[dict[str, Any]]:
        missing = self.missing_staples()
        return [{"name": s, "missing": s in missing} for s in self.staples]

    # --- foretrukne varer ------------------------------------------------------

    async def async_set_preferred(self, generic: str, preferred: str) -> None:
        if not generic.strip() or not preferred.strip():
            raise ServiceValidationError(self.tr("item_needs_name"))
        text = set_preference(self.options.get(CONF_PREFERRED), generic, preferred)
        self._set_options(**{CONF_PREFERRED: text})
        if self.dinners:
            self.list_stale = True  # indkøbslisten kan regnes om med den nye vare
            await self.async_save()
        self.notify()

    async def async_remove_preferred(self, generic: str) -> None:
        text, changed = remove_preference(self.options.get(CONF_PREFERRED), generic)
        if not changed:
            raise ServiceValidationError(self.tr("preference_missing", name=generic))
        self._set_options(**{CONF_PREFERRED: text})
        if self.dinners:
            self.list_stale = True  # listen kan regnes om uden den foretrukne vare
            await self.async_save()
        self.notify()

    # --- ønsker og kok ---------------------------------------------------------

    async def async_set_wishes(
        self, *, next_menu: str | None = None, always: str | None = None
    ) -> None:
        if next_menu is not None:
            self.next_wishes = " ".join(next_menu.split())[:MAX_WISHES]
            await self.async_save()
        if always is not None:
            self._set_options(**{CONF_WISHES: always.strip()[:MAX_WISHES]})
        self.notify()

    # --- egne varer på indkøbslisten -------------------------------------------

    def known_store(self, store: str) -> str:
        """Butikkens navn, som MenuMate kender det ("rema" -> "REMA 1000"). Ellers som skrevet."""
        known = [*self.store_names(), *self.favorite_stores, *self.chains]
        return next((k for k in known if same_store(store, k)), " ".join(store.split()))

    async def async_add_shopping(self, text: str, store: str | None = None) -> list[str]:
        """Sæt en vare på listen. En kopieret besked med flere varer bliver delt op."""
        rows = split_message(text)
        if not rows:
            raise ServiceValidationError(self.tr("item_needs_name"))
        wanted = self.known_store(store) if store and store.strip() else None
        added = []
        for heading, item in rows:
            # "smør (rema)" vælger selv butikken, og "Netto:" gælder for linjerne under
            chosen, clean = wanted, item
            if chosen is None:
                chosen, clean = split_store(item, self.auto_candidates())
            if chosen is None and heading:
                # Skriver man selv butikken, gælder den, også når I ikke plejer at handle der
                known = [*self.auto_candidates(), *self.store_names(), *COMMON_CHAINS]
                chosen = split_store(f"x ({heading})", known)[0]
            self.add_manual(clean, chosen)
            added.append(clean)
        await self.async_save()
        self.notify()
        return added

    # --- visning -------------------------------------------------------------

    def all_notes(self) -> list[str]:
        """Noterne fra menuen og det, der er nyt om lageret siden."""
        today = dt_util.now().date()
        dishes = [d.dish for d in self.dinners]
        extra = (
            pantry_notes(
                self.pantry,
                dishes,
                today,
                self.language,
                freezer=self.freezer_first,
            )
            if dishes
            else []
        )
        names = WEEKDAYS[self.language]
        milk = [
            self.tr(
                "milk_note",
                day=names[d.day.weekday()],
                dish=d.dish.name,
                recipe=m,
                usual=milk_name(self.milk, self.language),
            )
            for d in self.dinners
            if d.day >= today
            for m in self.milk_notice(d)
        ]
        warning = self.budget_warning()
        rests = [
            self.tr(
                "rest_note",
                amount=format_amount(i.leftover, i.unit, self.language),
                item=i.label or i.name,
            )
            for i in self.shopping.to_buy
            if i.leftover > 0 and i.unit and is_meat_tray(i.name)
        ]
        missing = [
            self.tr("steps_missing_note", dish=d.dish.name, items=", ".join(found))
            for d in self.dinners
            if d.day >= today
            and not d.is_leftovers
            and (
                found := missing_from_steps(
                    d.dish.steps,
                    [n for i in d.dish.ingredients for n in (i.name, i.name_da, i.was)],
                )
            )
        ]
        busy = [
            self.tr("busy_note", day=names[d.day.weekday()], event=event, minutes=self.easy_minutes)
            for d in self.dinners
            if d.day >= today and (event := self.busy.get(d.day.isoformat()))
        ]
        salling = self.salling.problem(self.language) if self.salling is not None else None
        return [
            *self.allergy_notes(),
            *self.notes,
            *([salling] if salling else []),
            *extra,
            *milk,
            *busy,
            *rests,
            *missing,
            *([warning] if warning else []),
        ]

    def budget_warning(self) -> str | None:
        """En advarsel, hvis resten af indkøbslisten ikke kan nå at være i månedens budget."""
        if self.budget <= 0 or not self.dinners:
            return None
        after = self.economy().get("after_list")
        if after is None or after >= 0:
            return None
        return self.tr("budget_over", amount=f"{-after:.0f}")

    def day_units(self, dinner: PlannedDinner) -> float:
        """Voksenportioner til en dag: hele husstanden, eller flere/færre, hvis dagen er ændret."""
        if not dinner.has_changes:
            return self.household_units
        household = household_portions(self.persons, dt_util.now().date())
        return day_units(
            household,
            extra_adults=dinner.extra_adults,
            extra_children=dinner.extra_children,
            absent=dinner.absent,
        )

    def cook_units(self, dinner: PlannedDinner) -> float:
        """Portioner, der skal laves den dag: med rester til dagen efter, og 0 på en restedag."""
        if not any(d.is_leftovers or d.freeze for d in self.dinners):
            return self.day_units(dinner)
        household = household_portions(self.persons, dt_util.now().date())
        return cooking_units(self.dinners, household).get(dinner.day, self.day_units(dinner))

    def dinner_attributes(self, dinner: PlannedDinner) -> dict[str, Any]:
        names = WEEKDAYS[self.language]
        units = self.day_units(dinner)
        cook = self.cook_units(dinner)
        away = [p.name for p in self.persons if p.id in dinner.absent]
        leftovers_for = next(
            (d.day.isoformat() for d in self.dinners if d.eats_from(dinner.day)), None
        )
        lines = []
        for ingredient in [] if dinner.is_leftovers else dinner.dish.ingredients:
            factor = cook / dinner.dish.base_servings if cook else 1.0
            line = ingredient_text(
                ingredient.name, ingredient.amount * factor, ingredient.unit, self.language
            )
            lines.append(line or ingredient.name)
            if ingredient.was:
                lines[-1] += f" ({self.tr('instead_of', item=ingredient.was)})"
        cost = self.dish_costs.get(dinner.dish.name)
        info = []
        for ingredient in [] if dinner.is_leftovers else dinner.dish.ingredients:
            key = normalise_name(ingredient.match_name)
            status, store = cost.status_of(key) if cost else ("none", "")
            if status == "none" and self.pantry.find(ingredient.match_name):
                status = "pantry"
            info.append({"status": status, "store": store})
        entry = self.history.latest_for(dinner.dish.name)
        if dinner.is_leftovers:
            cost = None
        return {
            "date": dinner.day.isoformat(),
            "weekday": names[dinner.day.weekday()],
            "dish": dinner.dish.name,
            "minutes": dinner.dish.minutes,
            "description": dinner.dish.description,
            "ingredients": lines,
            "ingredient_info": info,
            "portions": units,
            "extra_adults": dinner.extra_adults,
            "extra_children": dinner.extra_children,
            "absent": away,
            "steps": scaled_steps(
                dinner.dish, cook / dinner.dish.base_servings if cook else 1.0, self.language
            ),
            "nutrition": dish_nutrition(dinner.dish),
            "core_temps": [t.text(self.language) for t in core_temps(dinner.dish)],
            "estimated_cost": cost.estimated if cost else None,
            "known_cost": cost.cost if cost else None,
            "items_without_price": cost.unpriced if cost else None,
            "on_offer": list(cost.on_offer) if cost and not dinner.is_leftovers else [],
            "stores": list(cost.stores) if cost else [],
            "verdict": entry.verdict.value if entry and entry.verdict else None,
            "leftovers_from": dinner.leftovers_from.isoformat() if dinner.leftovers_from else None,
            "leftovers_for": leftovers_for,
            "cook_portions": cook,
            "freeze": 0 if dinner.is_leftovers else dinner.freeze,
            "frozen": bool(dinner.frozen),
            "allergy": self.allergy_hits(dinner.dish, dinner.day)
            if dinner.day >= dt_util.now().date()
            else [],
            "cooked": dinner.day.isoformat() in self.cooked,
            "bottle": self.bottle_for(dinner.day),
            "skipped": dinner.day.isoformat() in self.skipped,
            "meal_cost": meal.cost if (meal := self.ledger.meal_on(dinner.day)) else None,
            "meal_per_portion": meal.per_portion if meal else None,
            "own": dinner.dish.own,
            "start_at": start.strftime("%H:%M") if (start := self.start_time(dinner)) else None,
            # Ord i navnet, som ingredienserne ikke har (fx "pasta" uden pasta)
            "title_missing": []
            if dinner.is_leftovers
            else missing_from_title(
                dinner.dish.name,
                [n for i in dinner.dish.ingredients for n in (i.name, i.name_da, i.was)],
            ),
            "milk_notice": [
                {"recipe": m, "usual": milk_name(self.milk, self.language)}
                for m in self.milk_notice(dinner)
            ],
            "alternatives": self.alternatives_for(dinner),
            "cold": not dinner.is_leftovers and is_cold(dinner.dish),
            # Varer, fremgangsmåden nævner, men som ikke står i ingredienserne
            "steps_missing": self.steps_missing(dinner),
            "busy": self.busy.get(dinner.day.isoformat()),
            "cook": self.cook_name(dinner.day),
            # Hvad der skal op af fryseren dagen før
            "thaw": self.thaw_items(dinner),
            "thaw_info": self.thaw_info(dinner),
            **self.why_state(dinner),
            "feedback": self.dish_feedback(dinner.dish.name),
            "adjusted": None if dinner.is_leftovers else self.adjusted_state(dinner.dish) or None,
        }

    # --- vi spiser ude ---------------------------------------------------------------

    def out_dates(self) -> list[date]:
        """Dage fra i dag, hvor I spiser ude (de springes også over i næste menu)."""
        today = dt_util.now().date()
        found = []
        for key in self.eating_out:
            try:
                day = date.fromisoformat(key)
            except ValueError:
                continue
            if day >= today:
                found.append(day)
        return sorted(found)

    def eating_out_state(self) -> list[dict[str, Any]]:
        names = WEEKDAYS[self.language]
        result = []
        for day in self.out_dates():
            rows = self.eating_out.get(day.isoformat()) or []
            dish = next((r.dish.name for r in rows if r.day == day), "")
            result.append({"date": day.isoformat(), "weekday": names[day.weekday()], "dish": dish})
        return result

    async def async_eat_out(
        self, day: date, eating_out: bool = True, *, every_week: bool = False
    ) -> None:
        """I spiser ude den dag: retten tages af menuen, og indkøbslisten regnes om.

        Var der rester dagen efter, laves retten bare den dag i stedet. Med ``every_week``
        slås ugedagen også fra i *Dage med aftensmad*. ``eating_out: false`` fortryder."""
        key = day.isoformat()
        if not eating_out:
            rows = self.eating_out.pop(key, None)
            if every_week:
                await self._set_weekday(day.weekday(), True)
            if not rows:
                await self.async_save()
                self.notify()
                return
            self.check_frozen(rows)
            history, saved = list(self.history.entries), rows
            # Er dagen efter ændret eller lavet i mellemtiden, beholdes den, som den er nu.
            now = {d.day: d for d in self.dinners}
            rows = [
                r
                for r in rows
                if r.day == day
                or r.day not in now
                or (now[r.day].dish == r.dish and r.day.isoformat() not in self.cooked)
            ]
            restored = {r.day: r for r in rows}
            dinners = [restored.pop(d.day, d) for d in self.dinners]
            dinners.extend(restored.values())
            dinners.sort(key=lambda d: d.day)
            for row in rows:
                if row.counts:
                    self.history.record_served(row.dish.name, row.day)
            try:
                await self._recount(dinners)
            except Exception:
                # Listen kunne ikke regnes om: dagen er stadig «vi spiser ude».
                self.eating_out[key] = saved
                self.history.entries = history
                raise
            return

        today = dt_util.now().date()
        if day < today:
            raise ServiceValidationError(self.tr("swap_done", day=key))
        dinner = next((d for d in self.dinners if d.day == day), None)
        if dinner is not None and (key in self.cooked or self._lock.locked()):
            # Først tjekket, så ugedagen ikke bliver slået fra, når dagen ikke kan ændres.
            raise ServiceValidationError(
                self.tr("busy") if self._lock.locked() else self.tr("swap_done", day=key)
            )
        if every_week:
            await self._set_weekday(day.weekday(), False)
        if dinner is None:
            # Ingen ret den dag (endnu): husk den, så næste menu springer den over.
            self.eating_out[key] = []
            await self.async_save()
            self.notify()
            return
        dinners, affected = self._without(day)
        self.eating_out[key] = affected
        history, milk = list(self.history.entries), self.milk_ok.get(key)
        if dinner.counts:
            self._unserve(dinner)
        self.milk_ok.pop(key, None)
        try:
            await self._recount(dinners)
        except Exception:
            self.eating_out.pop(key, None)
            self.history.entries = history
            if milk:
                self.milk_ok[key] = milk
            raise

    async def _set_weekday(self, weekday: int, on: bool) -> None:
        current = set(self.weekdays or range(7))
        if on:
            current.add(weekday)
        else:
            current.discard(weekday)
        if not current:
            raise ServiceValidationError(self.tr("dinners_min"))
        await self.async_set_menu_days(sorted(current))

    # --- lært af bedømmelserne ---------------------------------------------------------

    def learned(self) -> list[Learned]:
        """Varer, der går igen i retter, nogen ikke kunne lide (se ``engine.taste``)."""
        recipes: dict[str, list[str]] = {}
        for day in self.archive.days.values():
            recipes.setdefault(day.dish, list(day.ingredients))
        for dish in [
            *(d.dish for d in self.dinners),
            *self.recipes,
            *(x.dish for x in self.spares),
        ]:
            recipes[dish.name] = [i.match_name for i in dish.ingredients]
        people = [p.id for p in self.persons]
        # Kaldes, hver gang kortet får nyt, og en lang historik tager tid: gem det sidste svar.
        key = repr((self.history.entries, recipes, people, self.avoid, self.staples))
        if self._learned is None or self._learned[0] != key:
            found = learned_dislikes(
                self.history, recipes, people, avoid=self.avoid, staples=self.staples
            )
            self._learned = (key, found)
        return list(self._learned[1])

    def learned_state(self) -> list[dict[str, Any]]:
        names = {p.id: p.name for p in self.persons}
        return [
            {
                "item": x.item,
                "who": [names.get(pid, pid) for pid in x.people],
                "dishes": list(x.dishes),
            }
            for x in self.learned()
        ]

    # --- travle dage fra kalenderen ----------------------------------------------------

    @property
    def busy_calendars(self) -> list[str]:
        raw = self.options.get(CONF_BUSY_CALENDARS) or []
        if isinstance(raw, str):
            raw = [raw]
        return [str(c) for c in raw if str(c).startswith("calendar.")]

    def busy_window(self, day: date) -> tuple[datetime, datetime]:
        """Tiden omkring aftensmaden: 2 timer før til 2 timer efter spisetid, ellers 16-20."""
        zone = dt_util.get_default_time_zone()
        if self.dinner_time is not None:
            middle = datetime.combine(day, self.dinner_time, tzinfo=zone)
            return middle - timedelta(hours=2), middle + timedelta(hours=2)
        return (
            datetime.combine(day, clock(16, 0), tzinfo=zone),
            datetime.combine(day, clock(20, 0), tzinfo=zone),
        )

    async def async_update_busy(self, start: date, days: int = 14) -> dict[str, str]:
        """Find dage med en aftale omkring spisetid i de valgte kalendere."""
        calendars = self.busy_calendars
        if not calendars:
            self.busy = {}
            return self.busy
        zone = dt_util.get_default_time_zone()
        begin = datetime.combine(start, clock(0, 0), tzinfo=zone)
        try:
            result = await self.hass.services.async_call(
                "calendar",
                "get_events",
                {
                    "entity_id": calendars,
                    "start_date_time": begin.isoformat(),
                    "end_date_time": (begin + timedelta(days=days)).isoformat(),
                },
                blocking=True,
                return_response=True,
            )
        except Exception as err:  # en andens integration må ikke stoppe os
            _LOGGER.warning("Kalenderen kunne ikke læses: %s", err)
            return self.busy
        self.busy = busy_days(result or {}, self.busy_window)
        return self.busy

    def busy_minutes(self) -> tuple[tuple[date, int], ...]:
        """Travle dage får højst «Nem aften»-tiden."""
        found = []
        for key in self.busy:
            try:
                found.append((date.fromisoformat(key), self.easy_minutes))
            except ValueError:
                continue
        return tuple(sorted(found))

    def busy_days_state(self) -> list[dict[str, str]]:
        return [{"date": k, "event": v} for k, v in sorted(self.busy.items())]

    # --- godkend menuen ------------------------------------------------------------

    @property
    def approve_first(self) -> bool:
        return bool(self.options.get(CONF_APPROVE_FIRST, False))

    @property
    def waiting_for_approval(self) -> bool:
        """Menuens varer venter på, at menuen bliver godkendt, før de skrives på din liste."""
        return self.approve_first and bool(self.dinners) and self.approved_at is None

    async def async_approve(self, approved: bool = True, *, reply: bool = False) -> None:
        """Godkend ugens menu (eller fortryd). Med ``approve_first`` kommer varerne så på listen."""
        if approved and not self.dinners:
            raise ServiceValidationError(self.tr("no_menu_to_change"))
        self.approved_at = dt_util.now() if approved else None
        await self.async_save()
        self.notify()
        self.schedule_sync(force=True)
        if reply and approved:
            await self.async_send_notification(
                self.tr("notify_approved_title"),
                self.tr("notify_approved", total=f"{self.shopping.total_with_guess:.0f}"),
                level="now",
            )

    def priciest_day(self) -> PlannedDinner | None:
        """Den dyreste ret fra i dag, der kan skiftes (ikke lavet, ikke rester, ikke egen)."""
        today = dt_util.now().date()
        candidates = [
            d
            for d in self.dinners
            if d.day >= today and not d.is_leftovers and d.day.isoformat() not in self.cooked
        ]
        if not candidates:
            return None

        def price(d: PlannedDinner) -> float:
            cost = self.dish_costs.get(d.dish.name)
            return cost.estimated if cost else 0.0

        return max(candidates, key=lambda d: (price(d), -d.day.toordinal()))

    async def async_swap_priciest(self, *, reply: bool = False) -> str | None:
        """Byt den dyreste ret: helst med et af de andre forslag (hurtigt), ellers med AI'en."""
        dinner = self.priciest_day()
        if dinner is None:
            raise ServiceValidationError(self.tr("easy_no_day"))
        old = dinner.dish.name
        options = self.alternatives_for(dinner, limit=1)
        if options:
            await self.async_use_alternative(dinner.day, options[0]["dish"])
        else:
            await self.async_replace(dates=[dinner.day])
        new = next((d.dish.name for d in self.dinners if d.day == dinner.day), None)
        if reply:
            await self.async_send_notification(
                self.tr("notify_swapped_title", old=old, new=new or "-"),
                self.menu_summary(),
                actions=self.ready_actions(),
                level="now",
            )
        return new

    async def async_notification_action(self, action: str) -> bool:
        """Et tryk på en knap i telefonbeskeden. Returnerer True, hvis det var MenuMates."""
        if action == ACTION_APPROVE:
            await self.async_approve(True, reply=True)
            return True
        if action == ACTION_SWAP_PRICIEST:
            await self.async_swap_priciest(reply=True)
            return True
        return await self.async_stock_action(action)

    # --- andre forslag (uden AI) -------------------------------------------------

    def alternatives_for(self, dinner: PlannedDinner, limit: int = 3) -> list[dict[str, Any]]:
        """Op til ``limit`` andre retter fra puljen, der passer til dagens tid, billigste først."""
        today = dt_util.now().date()
        if (
            dinner.is_leftovers
            or dinner.day < today
            or dinner.day.isoformat() in self.cooked
            or not self.spares
        ):
            return []
        # Uden ``self.settings``: det bygges for hver dag, og kortet opdateres tit.
        usual = dict(self.day_minutes).get(
            dinner.day.weekday(), int(self.options.get(CONF_MAX_MINUTES, DEFAULT_MAX_MINUTES))
        )
        max_minutes = (
            min(usual, self.easy_minutes) if dinner.day.isoformat() in self.busy else usual
        )
        found = []
        for spare in sorted(self.spares, key=lambda x: x.estimated):
            if spare.dish.minutes > max_minutes or self.allergy_text(spare.dish, dinner.day):
                continue
            found.append(
                {
                    "dish": spare.dish.name,
                    "minutes": spare.dish.minutes,
                    "description": spare.dish.description,
                    "estimated_cost": spare.estimated,
                    "on_offer": list(spare.on_offer),
                }
            )
            if len(found) >= limit:
                break
        return found

    async def async_use_alternative(self, day: date, dish: str) -> PlanOutcome:
        """Sæt et af de andre forslag på dagen. Den gamle ret bliver et forslag i stedet.

        AI'en bruges ikke: retten var allerede lavet i puljen, så kun listen regnes om."""
        today = dt_util.now().date()
        dinner = next((d for d in self.dinners if d.day == day), None)
        if dinner is None:
            known = ", ".join(d.day.isoformat() for d in self.dinners) or "-"
            raise ServiceValidationError(self.tr("no_such_day", day=day.isoformat(), known=known))
        if dinner.is_leftovers:
            raise ServiceValidationError(self.tr("swap_leftovers"))
        if day < today or day.isoformat() in self.cooked:
            raise ServiceValidationError(self.tr("swap_done", day=day.isoformat()))
        spare = next((x for x in self.spares if same_dish(x.dish.name, dish)), None)
        if spare is None:
            names = ", ".join(x.dish.name for x in self.spares) or "-"
            raise ServiceValidationError(self.tr("no_such_alternative", dish=dish, known=names))
        old = dinner.dish
        dinners = [
            replace(d, dish=spare.dish) if d.day == day or d.eats_from(day) else d
            for d in self.dinners
        ]
        before_spares = list(self.spares)
        before_history = list(self.history.entries)
        old_cost = self.dish_costs.get(old.name)
        self.spares = [x for x in self.spares if x is not spare]
        if not old.own:
            self.spares.insert(
                0,
                Spare(
                    old,
                    old_cost.estimated if old_cost else 0.0,
                    tuple(old_cost.on_offer) if old_cost else (),
                ),
            )
        self.history.entries = [
            e
            for e in self.history.entries
            if not (e.verdict is None and e.served_on == day and same_dish(e.dish, old.name))
        ]
        self.history.record_served(spare.dish.name, day)
        milk = self.milk_ok.pop(day.isoformat(), None)
        # Var dagen sprunget over, skal der købes ind til den nye ret.
        skipped = day.isoformat() in self.skipped
        self.skipped.discard(day.isoformat())
        try:
            return await self._refresh(dinners)
        except Exception:
            self.spares = before_spares
            self.history.entries = before_history
            if skipped:
                self.skipped.add(day.isoformat())
            if milk:
                self.milk_ok[day.isoformat()] = milk
            raise

    # --- indkøbslister -------------------------------------------------------

    @property
    def store_order(self) -> tuple[str, ...]:
        """Afdelingerne i den rækkefølge, man går dem i butikken."""
        return parse_order(self.options.get(CONF_STORE_ORDER))

    def rows(self) -> list[Row]:
        """Alle varer på listerne, sorteret efter butik og efter gangen i butikken."""
        return build_rows(
            self.shopping.items,
            removed=self.removed,
            manual=self.manual_items,
            manual_stores=self.manual_stores,
            external=self.external_items,
            main_store=self.main_store,
            order=self.store_order,
            stores=self.favorite_stores,
            placed=self.placed,
        )

    def rows_by_store(self) -> dict[str, list[Row]]:
        return group_by_store(self.rows())

    def store_label(self, store: str) -> str:
        return store or self.tr("shopping_generic")

    def store_lists(self) -> list[dict[str, Any]]:
        """Listerne til kortet: en pr. butik, varerne i den rækkefølge, man går i butikken."""
        names = NAMES.get(self.language) or NAMES["da"]
        today = dt_util.now().date()
        totals = self.shopping.store_totals(self.tr("shopping_generic"), with_guess=True)
        first = self.first_thoughts()
        result = []
        for store, rows in self.rows_by_store().items():
            wait = any(r.pending for r in rows)
            label = self.store_label(store)
            result.append(
                {
                    "store": self.tr("pending_store") if wait else label,
                    "pending": wait,
                    "generic": not store,  # ingen butik: navnet er kun en overskrift
                    "total": round((totals.get(label) or 0) + self.own_total(store), 2) or None,
                    "items": [
                        {
                            "key": r.key,
                            "text": self.shown_text(r),
                            "done": r.key in self.checked,
                            "aisle": names.get(r.aisle or classify(r.text), ""),
                            "price": r.item.price if r.item else own.get("price"),
                            "price_text": r.item.price_text(self.language)
                            if r.item
                            else own.get("price_text", ""),
                            "uses": self.uses_text(r.item) if r.item else "",
                            "offer": bool(r.item.offer_id if r.item else own.get("price")),
                            "on_offer": bool(r.item.on_offer if r.item else own.get("on_offer")),
                            "offer_ends": r.item.offer_ends.isoformat()
                            if r.item and r.item.offer_ends
                            else None,
                            "offer_ends_text": offer_end_text(
                                r.item.offer_ends,
                                today,
                                self.language,
                            )
                            if r.item
                            else own.get("ends", ""),
                            "check": r.item.check if r.item else "",
                            "alerts": list(r.item.alerts)
                            if r.item
                            else [x for x in [own.get("elsewhere")] if x],
                            "was": first.get(normalise_name(r.item.name), "") if r.item else "",
                            "name": r.item.name if r.item else "",
                            "waste": f"{waste.store}: {waste.text(self.language)}"
                            if r.key not in self.checked and (waste := self.waste_for_row(r))
                            else "",
                            "guess": (r.item.guess if r.item.price is None else None)
                            if r.item
                            else own.get("guess"),
                            "paid": self.paid.get(r.key),
                            "own": r.item is None,
                            "wrote": own.get("wrote", ""),
                            "can_pay": r.item is None or not r.item.covered_by_pantry,
                        }
                        for r in rows
                        for own in [self.own_price(r)]
                    ],
                }
            )
        return result

    def uses_text(self, item: ShoppingItem) -> str:
        """ "menuen bruger 420 g, 380 g kommer på lageret", når der købes mere end menuen bruger."""
        if item.amount is None or not item.unit or item.covered_by_pantry:
            return ""
        used = format_amount(item.amount, item.unit, self.language)
        if item.display.startswith(f"{used} "):
            return ""
        text = self.tr("menu_uses", amount=used)
        if item.leftover > 0:
            rest = format_amount(item.leftover, item.unit, self.language)
            text += " · " + self.tr("pack_rest", amount=rest)
        return text

    def store_names(self) -> list[str]:
        """Butikkerne, der skal have en liste. Hovedbutikken først."""
        names = [s for s in self.rows_by_store() if s]
        if self.main_store and self.main_store not in names:
            names.insert(0, self.main_store)
        return names

    def add_manual(self, text: str, store: str | None = None) -> None:
        key = manual_key(text)
        if any(manual_key(t) == key for t in self.manual_items):
            # Står der allerede: ingen dobbelt række (den kunne ikke slettes). Var den krydset
            # af, skal den købes igen.
            if key in self.checked:
                self.close_rows({key})
            self.checked.discard(key)
        else:
            self.manual_items.append(text)
            self.placed.pop(normalise_name(text), None)
        if store:
            self.manual_stores[key] = store

    def remove_manual(self, key: str) -> None:
        key = key.split("|", 1)[0]  # en ældre dobbelt række har "|" bag nøglen
        self.manual_items = [t for t in self.manual_items if manual_key(t) != key]
        self.manual_stores.pop(key, None)

    def is_own_row(self, key: str) -> bool:
        return any(r.key == key and r.is_manual for r in self.rows())

    async def async_rename_own(self, key: str, text: str, done: bool) -> None:
        """Teksten på en egen vare er rettet på to-do-listen: den nye afløser den gamle."""
        store = self.manual_stores.get(key)
        chosen, clean = split_store(text, [*self.store_names(), *self.auto_candidates()])
        if key in self.checked:
            await self.async_set_done([key], False)
        self.remove_manual(key)
        self.add_manual(clean, chosen or store)  # "smør (REMA)" flytter varen
        if done:
            await self.async_set_done([manual_key(clean)], True)
            return
        await self.async_save()
        self.notify()

    async def async_set_done(self, keys: list[str], done: bool) -> None:
        """Kryds varer af eller fra. Varer fra den anden liste krydses også af dér."""
        rows = {r.key: r for r in self.rows()}
        external = {k: r.uid for k, r in rows.items() if r.uid}
        for key in keys:
            if done:
                self.checked.add(key)
            else:
                self.checked.discard(key)
            uid = external.get(key)
            if uid:
                await self._update_external(uid, done)
        wanted = set(keys)
        self._bought(rows, wanted if done else set(), set() if done else wanted)
        await self.async_save()
        self.notify()

    async def async_remove_rows(self, keys: list[str]) -> None:
        external = {r.key: r.uid for r in self.rows() if r.uid}
        self.close_rows({k for k in keys if k in self.checked and k not in self.bought})
        for key in keys:
            if key.startswith("manual:"):
                self.remove_manual(key)
            elif key in external:
                # En vare fra den anden liste fjernes ikke dér, men krydses af, så den er væk.
                self.external_items = [x for x in self.external_items if x[0] != external[key]]
                self.external_done.discard(external[key])
                await self._update_external(external[key], True)
            else:
                self.removed.add(key)
            self.checked.discard(key)
        await self.async_save()
        self.notify()

    # --- den almindelige indkøbsliste ----------------------------------------

    @property
    def external_entity(self) -> str | None:
        """Den to-do-liste, MenuMate læser med, hvis man har valgt en. Aldrig MenuMates egne."""
        entity = self.options.get(CONF_EXTERNAL_LIST)
        if not entity:
            return None
        entry = er.async_get(self.hass).async_get(entity)
        if entry is not None and entry.platform == DOMAIN:
            return None
        return str(entity)

    @property
    def writes_external(self) -> bool:
        """Skal MenuMate også skrive menuens varer på den anden liste?"""
        return bool(self.options.get(CONF_EXTERNAL_WRITE)) and self.external_entity is not None

    @callback
    def async_listen_external(self) -> Callable[[], None] | None:
        entity = self.external_entity
        if entity is None:
            return None

        @callback
        def changed(_event: Any) -> None:
            self.schedule_sync(force=True)

        return async_track_state_change_event(self.hass, [entity], changed)

    @callback
    def schedule_sync(self, *, force: bool = False) -> None:
        """Bring den anden liste i trit, lidt efter. Flere kald lige efter hinanden giver én
        synkronisering mere, ikke én pr. kald."""
        if self.external_entity is None and not self.mirror:
            return
        if not (force or self.writes_external or self.mirror):
            return
        if self._sync_task is not None and not self._sync_task.done():
            self._sync_again = True
            return
        self._sync_task = self.hass.async_create_background_task(
            self._sync_loop(), name="menumate sync list"
        )

    @callback
    def async_stop_sync(self) -> None:
        if self._sync_task is not None and not self._sync_task.done():
            self._sync_task.cancel()

    async def _sync_loop(self) -> None:
        for _ in range(5):  # en øvre grænse, så to lister aldrig kan holde hinanden i gang
            self._sync_again = False
            await self.async_refresh_external()
            if not self._sync_again:
                return

    async def async_refresh_external(self) -> None:
        """Læs den anden liste, og skriv menuens varer derover, hvis det er slået til."""
        async with self._sync_lock:
            entity = self.external_entity
            if self.mirror and self.mirror_entity != entity:
                # Der er valgt en anden liste (eller ingen): ryd op på den gamle.
                if self.mirror_entity and self.hass.states.get(self.mirror_entity):
                    await self._remove_mirror(
                        self.mirror_entity, await self._read_external(self.mirror_entity)
                    )
                self.mirror = {}
                self.mirror_entity = None
                await self.async_save()
            if entity is None:
                if self.external_items:
                    self.external_items, self.external_done = [], set()
                    self._push()
                return
            items = await self._read_external(entity)
            if items is None:
                return
            if self.writes_external:
                await self._mirror_to(entity, items)
                return
            if self.mirror:
                # Skrivningen er slået fra: tag MenuMates egne varer af listen igen.
                await self._remove_mirror(entity, items)
                self.mirror = {}
                self.mirror_entity = None
                await self.async_save()
            self._set_external_items(items)

    async def _read_external(self, entity: str) -> list[ListItem] | None:
        try:
            result = await self.hass.services.async_call(
                "todo",
                "get_items",
                {"entity_id": entity, "status": ["needs_action", "completed"]},
                blocking=True,
                return_response=True,
            )
        except Exception as err:  # en andens integration må ikke stoppe os
            _LOGGER.debug("Kunne ikke læse %s: %s", entity, err)
            return None
        raw = ((result or {}).get(entity) or {}).get("items") or []
        return [
            ListItem(
                str(i.get("uid") or i["summary"]),
                str(i["summary"]).strip(),
                i.get("status") == "completed",
            )
            for i in raw
            if i.get("summary")
        ]

    def _set_external_items(self, items: list[ListItem]) -> None:
        """Varerne fra den anden liste, som MenuMate ikke selv har skrevet.

        En vare, der krydses af, bliver stående, til I rydder listen. Det, der allerede var
        krydset af, da MenuMate så det første gang, er fra en tidligere tur og er ikke med."""
        foreign = foreign_items(items, self.mirror)
        shown = {uid for uid, _ in self.external_items}
        was_open = shown - self.external_done
        done = {i.uid for i in foreign if i.done}
        ticked = was_open & done
        kept = (self.external_done | ticked) & done
        found = [(i.uid, self.raw_text(i)) for i in foreign if not i.done or i.uid in kept]
        if found == self.external_items and kept == self.external_done:
            return
        now_open = {i.uid for i in foreign if not i.done}
        if shown:
            self.external_ticked([r for r in self.rows() if r.uid], ticked, now_open - was_open)
        reopened = {f"ext:{uid}" for uid in self.external_done & now_open}
        self.external_items, self.external_done = found, kept
        self.prune_placed()
        known = {f"ext:{uid}" for uid, _ in found}
        self.checked = {
            k
            for k in self.checked
            if not k.startswith("ext:") or (k in known and k not in reopened)
        } | {f"ext:{uid}" for uid in kept}
        self.hass.async_create_task(self.async_save(), name="menumate save ordinary list")
        self._push()

    def _wanted(self) -> list[Wanted]:
        """Menuens og de selvskrevne varer, som de skal stå på den anden liste.

        Venter menuen på at blive godkendt, kommer kun de selvskrevne varer med."""
        waiting = self.waiting_for_approval
        # Fast dato (ikke "i morgen"), så teksten på den anden liste ikke skifter hver dag.
        return [
            Wanted(
                r.key,
                mirror_text(
                    self.shown_text(r),
                    r.store,
                    offer_end_text(r.item.offer_ends, None, self.language, short=True)
                    if r.item
                    else self.own_price(r).get("until", ""),
                ),
                r.key in self.checked,
            )
            for r in self.rows()
            if not r.is_external and not (waiting and r.item is not None)
        ]

    def _orphans(self, items: list[ListItem]) -> list[ListItem]:
        """Varer på den anden liste, som MenuMate har skrevet, men mistet styr på (fx fra en
        tidligere menu). De står ellers tilbage som "fremmede" varer med en forkert butik."""
        chains = [*self.chains, *COMMON_CHAINS]
        return [
            i
            for i in foreign_items(items, self.mirror)
            if not i.done and i.uid not in self.renamed and looks_like_ours(i.summary, chains)
        ]

    async def _mirror_to(self, entity: str, items: list[ListItem]) -> None:
        self.mirror_entity = entity
        if self._unclaimed:
            pending, self._unclaimed = self._unclaimed, []
            taken = {m.uid for m in self.mirror.values()}
            self.mirror.update(claim_new_items(pending, items, taken))
        orphans = self._orphans(items)
        if orphans and await self._remove_external(entity, [i.uid for i in orphans]):
            gone = {i.uid for i in orphans}
            items = [i for i in items if i.uid not in gone]
        plan = plan_mirror(self._wanted(), self.mirror, items)
        changed = plan.inbound
        # Først det, der er sket på listen: flueben og sletninger føres over til MenuMate.
        self.checked |= plan.checked
        self.checked -= plan.unchecked
        if plan.checked or plan.unchecked:
            rows = {r.key: r for r in self.rows()}
            if self._bought(rows, set(plan.checked), set(plan.unchecked)):
                changed = True
        for key in plan.checked | plan.unchecked:
            self.mirror[key].done = key in plan.checked
        for key in plan.deleted:
            self.mirror.pop(key, None)
            self.checked.discard(key)
            if key.startswith("manual:"):
                self.remove_manual(key)
            else:
                self.removed.add(key)
        if changed:
            plan = plan_mirror(self._wanted(), self.mirror, items)

        # Så det, MenuMate har ændret: skriv nyt, ret og slet på listen.
        for key, uid, want in plan.update:
            data: dict[str, Any] = {"entity_id": entity, "item": uid}
            seen = next(i for i in items if i.uid == uid)
            if seen.summary != want.text:
                data["rename"] = want.text
            if seen.done != want.done:
                data["status"] = "completed" if want.done else "needs_action"
            if await self._call_external("update_item", data):
                self.mirror[key] = Mirrored(uid, want.text, want.done)
        if plan.remove:
            uids = [uid for _, uid in plan.remove]
            if await self._remove_external(entity, uids):
                for key, _ in plan.remove:
                    self.mirror.pop(key, None)
        added = []
        for want in plan.add:
            if await self._call_external("add_item", {"entity_id": entity, "item": want.text}):
                added.append(want)
        if added:
            fresh = await self._read_external(entity)
            if fresh is None:
                # Listen kunne ikke læses igen. Den er ikke tom, så jeres egne varer og flueben
                # skal ikke ryddes; de nye varer findes ved næste synkronisering.
                self._unclaimed = added
                await self.async_save()
                self._push()
                return
            taken = {m.uid for k, m in self.mirror.items() if k not in {w.key for w in added}}
            claimed = claim_new_items(added, fresh, taken)
            for want in added:
                found = claimed.get(want.key)
                if found is None:
                    continue
                self.mirror[want.key] = found
                if (
                    want.done
                    and not found.done
                    and await self._call_external(
                        "update_item",
                        {"entity_id": entity, "item": found.uid, "status": "completed"},
                    )
                ):
                    found.done = True
            items = fresh
        self._set_external_items(items)
        await self.async_rename_external(entity, items)
        if changed or plan.outbound:
            await self.async_save()
        if changed:
            self._push()

    async def _call_external(self, service: str, data: dict[str, Any]) -> bool:
        try:
            await self.hass.services.async_call("todo", service, data, blocking=True)
        except Exception as err:  # en andens integration må ikke stoppe os
            _LOGGER.warning("Kunne ikke skrive på %s: %s", data.get("entity_id"), err)
            return False
        return True

    async def _remove_mirror(self, entity: str, items: list[ListItem] | None) -> None:
        """Tag MenuMates egne varer af listen. Mangler én af dem, ville Home Assistant ellers
        sige nej til dem alle."""
        here = {i.uid for i in items or []}
        await self._remove_external(entity, [m.uid for m in self.mirror.values() if m.uid in here])

    async def _remove_external(self, entity: str, uids: list[str]) -> bool:
        if not uids:
            return True
        return await self._call_external("remove_item", {"entity_id": entity, "item": uids})

    async def _update_external(self, uid: str, done: bool) -> None:
        entity = self.external_entity
        if entity is None:
            return
        try:
            await self.hass.services.async_call(
                "todo",
                "update_item",
                {
                    "entity_id": entity,
                    "item": uid,
                    "status": "completed" if done else "needs_action",
                },
                blocking=True,
            )
        except Exception as err:  # en andens integration må ikke stoppe os
            _LOGGER.warning("Kunne ikke opdatere %s: %s", entity, err)

    @property
    def version(self) -> str:
        """Den version, Home Assistant kører. Kortet viser den, og ser, om det selv er gammelt."""
        try:
            return str(async_get_loaded_integration(self.hass, DOMAIN).version or "")
        except IntegrationNotLoaded:
            return ""

    @property
    def new_here(self) -> bool:
        """Er der endnu aldrig lavet en menu? Så viser kortet de første trin."""
        return not self.generated_at and not self.history.entries

    @property
    def ai_ready(self) -> bool:
        chosen = str(self.options.get(CONF_AI_ENTITY) or "")
        if chosen:
            return self.hass.states.get(chosen) is not None
        return bool(self.hass.states.async_entity_ids("ai_task"))

    def preferences(self) -> dict[str, Any]:
        """Kort overblik over valg, der påvirker menuen. Bruges af kortet."""
        settings = self.settings
        return {
            "version": self.version,
            "new_here": self.new_here,
            "ai_ready": self.ai_ready,
            "dinners": settings.count,
            "weekdays": list(settings.weekdays) or list(range(7)),
            "leftovers_day": settings.leftovers,
            "max_minutes": settings.max_minutes,
            "day_minutes": {str(d): m for d, m in settings.day_minutes},
            "diets": list(settings.diets),
            "spice": settings.spice,
            "saving": settings.pool_factor > 1,
            "pool_factor": settings.pool_factor,
            "max_stores": settings.max_stores,
            "favorite_stores": list(settings.favorite_stores),
            "language": settings.language,
            "organic": settings.organic,
            "detail": settings.detail,
            "chef_name": self.chef,
            "wishes": str(self.options.get(CONF_WISHES) or ""),
            "next_wishes": self.next_wishes,
            "auto_consume": bool(self.options.get(CONF_AUTO_CONSUME, True)),
            "bought_to_pantry": self.bought_to_pantry,
            "avoid": list(self.avoid),
            "allergies": self.allergy_state(),
            "freezer_day": self.options.get(CONF_BATCH_DAY) or "off",
            "freezer_meals": self.batch[1] if self.batch else 2,
            "lunch_people": [p.name for p in self.persons if p.id in self.lunch_people],
            "helpers": self.helpers_state(),
            "favorites": self.favorites,
            "seasoning": self.seasoning,
            "season": list(settings.season(dt_util.now().date())),
            "budget": self.budget,
            "expiry_days": self.expiry_days,
            "easy_minutes": self.easy_minutes,
            "own_count": self.own_count,
            "recipes": self.recipes_state(),
            "recipe_rev": self.recipe_rev,
            "recipe_job": self.recipe_job,
            "dinner_time": self.dinner_time.strftime("%H:%M") if self.dinner_time else "",
            "start_lead": self.start_lead,
            "learned_dislikes": self.learned_state(),
            "cold_max": self.cold_max,
            "skip_dates": self.skip_dates_text,
            "meat_packs": format_packs(self.meat_packs),
            "busy_calendars": self.busy_calendars,
            "approve_first": self.approve_first,
            "cooks": self.cooks_state(),
            "thaw": self.thaw_on,
            **self.kitchen_state(),
            "feedback": self.feedback_state(),
            "phones": self.phones(),
            "store_notice": self.store_notice_state(),
            "rema_accounts": [a["name"] for a in self.rema_accounts],
        }

    def household_summary(self) -> list[dict[str, Any]]:
        today = dt_util.now().date()
        result = household_portions(self.persons, today)
        return [
            {
                "id": p.person_id,
                "name": p.name,
                "age": p.age,
                "adult": p.is_adult,
                "portion": p.factor,
                "share_percent": round(p.share * 100),
            }
            for p in result.people
        ]
