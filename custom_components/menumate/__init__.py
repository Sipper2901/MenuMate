"""MenuMate: ugentlig madplan og indkøbsliste med de billigste tilbud."""

from __future__ import annotations

import logging
from collections.abc import Awaitable
from datetime import datetime, timedelta
from http import HTTPStatus
from pathlib import Path
from typing import Any

import voluptuous as vol
from aiohttp import web
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import (
    Event,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.http import KEY_HASS, HomeAssistantView
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util

from . import calls, hub
from .const import (
    ACTION_APPROVE,
    ACTION_STOCK_GONE,
    ACTION_STOCK_LATER,
    ACTION_STOCK_YES,
    ACTION_SWAP_PRICIEST,
    CONF_AUTO,
    CONF_AUTO_HOUR,
    CONF_AUTO_WEEKDAY,
    CONF_EXPIRY_HOUR,
    CONF_SPICE,
    CONF_THAW_HOUR,
    DAY_KEYS,
    DEFAULT_AUTO_HOUR,
    DEFAULT_AUTO_WEEKDAY,
    DEFAULT_EXPIRY_HOUR,
    DEFAULT_THAW_HOUR,
    DOMAIN,
    LEFTOVERS_CHOICES,
    LIGHT_OPTIONS,
    MAX_BUDGET,
    MAX_RECIPE_IMAGES,
    MAX_RECIPES_FILE,
    PERIODS,
    RECIPES_URL,
    RESET_PARTS,
    SEASONINGS,
    SERVICE_ADD_AVOID,
    SERVICE_ADD_FAVORITE,
    SERVICE_ADD_KITCHEN,
    SERVICE_ADD_LINE,
    SERVICE_ADD_PANTRY,
    SERVICE_ADD_RECEIPT,
    SERVICE_ADD_RECIPE,
    SERVICE_ADD_SCANNED,
    SERVICE_ADD_SHOPPING,
    SERVICE_ADD_STAPLE,
    SERVICE_ADJUST,
    SERVICE_AI_LOG,
    SERVICE_ANSWER,
    SERVICE_ANSWER_MISSING,
    SERVICE_ANSWER_STOCK,
    SERVICE_APPROVE,
    SERVICE_ASK_VOTES,
    SERVICE_BUDGET,
    SERVICE_CANCEL,
    SERVICE_CHEAP_OVEN,
    SERVICE_CHECK,
    SERVICE_CHECK_BARGAINS,
    SERVICE_CHECK_EXPIRY,
    SERVICE_CHECK_REMA,
    SERVICE_CHECK_SALLING,
    SERVICE_CHECK_STOCK,
    SERVICE_CHECK_THAW,
    SERVICE_CHECK_WEEKS,
    SERVICE_CHEF_NAME,
    SERVICE_CLEAR_DRAFT,
    SERVICE_CLEAR_SHOPPING,
    SERVICE_COOK_OPTIONS,
    SERVICE_COOKED,
    SERVICE_DELETE_BINNED,
    SERVICE_DINNER_TIME,
    SERVICE_EASY_EVENING,
    SERVICE_EAT_OUT,
    SERVICE_FEEDBACK,
    SERVICE_FIND_BARCODE,
    SERVICE_FIND_OFFERS,
    SERVICE_FIX,
    SERVICE_FIXED_DAYS,
    SERVICE_FRIDGE,
    SERVICE_FRIDGE_DONE,
    SERVICE_FRIDGE_SAVE,
    SERVICE_FRIDGE_SHOP,
    SERVICE_GENERATE,
    SERVICE_GET_HISTORY,
    SERVICE_GET_PURCHASES,
    SERVICE_GET_RECEIPT,
    SERVICE_GET_RECIPES,
    SERVICE_GUESTS,
    SERVICE_GUESTS_TONIGHT,
    SERVICE_HISTORY_DAYS,
    SERVICE_IMPORT_RECIPE,
    SERVICE_LEFTOVERS,
    SERVICE_LOAD_RECIPES,
    SERVICE_MARK_RECIPE,
    SERVICE_MENU_DAYS,
    SERVICE_MILK,
    SERVICE_MILK_CHOICE,
    SERVICE_OWN_COUNT,
    SERVICE_OWN_PRICES,
    SERVICE_PLACE,
    SERVICE_PLAN_RECIPE,
    SERVICE_RATE,
    SERVICE_READ_RECEIPT,
    SERVICE_RECHECK,
    SERVICE_RECIPE_DONE,
    SERVICE_RECIPE_HAVE,
    SERVICE_REFRESH,
    SERVICE_REMOVE_AVOID,
    SERVICE_REMOVE_DISH,
    SERVICE_REMOVE_FAVORITE,
    SERVICE_REMOVE_KITCHEN,
    SERVICE_REMOVE_LINE,
    SERVICE_REMOVE_PANTRY,
    SERVICE_REMOVE_PREFERRED,
    SERVICE_REMOVE_RECEIPT,
    SERVICE_REMOVE_RECIPE,
    SERVICE_REMOVE_STAPLE,
    SERVICE_REMOVE_WEEK,
    SERVICE_REPLACE,
    SERVICE_RESET_MEMORY,
    SERVICE_RESTORE_RECIPE,
    SERVICE_REVIEW,
    SERVICE_SAVE_RECIPE,
    SERVICE_SAVE_WEEK,
    SERVICE_SEASONING,
    SERVICE_SEND_REMA,
    SERVICE_SET_AI_LOG,
    SERVICE_SET_COOK,
    SERVICE_SET_PAID,
    SERVICE_SET_PREFERRED,
    SERVICE_SHARE_RECIPE,
    SERVICE_SKIP,
    SERVICE_SPICE,
    SERVICE_STAPLE_MISSING,
    SERVICE_START_TIMER,
    SERVICE_STOCK_DATE,
    SERVICE_STOP_SHARING,
    SERVICE_STOP_TIMER,
    SERVICE_STORE_LINE,
    SERVICE_STORE_NOTICE,
    SERVICE_SWAP,
    SERVICE_TELL,
    SERVICE_TEST_STORE,
    SERVICE_THEME,
    SERVICE_TIME,
    SERVICE_TO_FIXMATE,
    SERVICE_UNDO_ADJUST,
    SERVICE_UNDO_BOTTLE,
    SERVICE_UNDO_SWAP,
    SERVICE_UNPLAN_RECIPE,
    SERVICE_UPDATE_LINE,
    SERVICE_UPDATE_PANTRY,
    SERVICE_UPDATE_RECEIPT,
    SERVICE_USE_ALTERNATIVE,
    SERVICE_USE_BOTTLE,
    SERVICE_USE_WEEK,
    SERVICE_VOICE,
    SERVICE_VOTE,
    SERVICE_WEEKLY,
    SERVICE_WISHES,
)
from .cookbook_ha import PICTURE_DIR, SITES, search_recipes
from .engine.archive import KEEP_CHOICES
from .engine.cookbook import DINNER, KINDS, MAX_PEOPLE
from .engine.diet import Diet, Spice
from .engine.feedback import MAX_COMMENT, TAGS
from .engine.fridge import SOURCES, valid_source
from .engine.i18n import msg
from .engine.milk import MILK_CHOICES
from .engine.models import Verdict
from .engine.pantry import PantryItem
from .engine.pictures import MAX_PICTURE, PICTURES_URL, TYPES, is_picture_name
from .engine.purchases import CATEGORIES
from .engine.service import PlanError
from .engine.stores import MAX_FAVORITES
from .home_services import register as register_home
from .manager import MenuMateManager, default_start
from .saved import async_remember, async_restore_data
from .share_ha import ShareView
from .smart_ha import REPORT_HOUR, WATCH_HOUR
from .undo_ha import regret
from .weeks_ha import MAX_NAME

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.BUTTON, Platform.CALENDAR, Platform.SENSOR, Platform.TEXT, Platform.TODO]

type MenuMateConfigEntry = ConfigEntry[MenuMateManager]

GENERATE_SCHEMA = vol.Schema(
    {
        vol.Optional("dinners"): vol.All(vol.Coerce(int), vol.Range(min=1, max=14)),
        vol.Optional("max_minutes"): vol.All(vol.Coerce(int), vol.Range(min=5, max=240)),
        vol.Optional("wishes"): cv.string,
        vol.Optional("theme"): vol.All(cv.string, vol.Length(max=60)),
        vol.Exclusive("start_date", "start"): cv.date,
        vol.Exclusive("period", "start"): vol.In(PERIODS),
        vol.Optional("diets"): vol.All(cv.ensure_list, [vol.In([d.value for d in Diet])]),
        vol.Optional("spice"): vol.In([s.value for s in Spice]),
        vol.Optional("saving"): cv.boolean,
        vol.Optional("max_stores"): vol.All(vol.Coerce(int), vol.Range(min=0, max=9)),
        vol.Optional("favorite_stores"): vol.All(
            cv.ensure_list, [cv.string], vol.Length(max=MAX_FAVORITES)
        ),
        vol.Optional("days"): vol.All(cv.ensure_list, [vol.In(DAY_KEYS)], vol.Length(min=1)),
        vol.Optional("leftovers"): vol.In(LEFTOVERS_CHOICES),
        vol.Optional("use_up", default=False): cv.boolean,
    }
)
DAYS_SCHEMA = vol.Schema(
    {
        vol.Optional("days"): vol.All(cv.ensure_list, [vol.In(DAY_KEYS)], vol.Length(min=1)),
        vol.Optional("leftovers"): vol.In(LEFTOVERS_CHOICES),
    }
)


BUDGET_SCHEMA = vol.Schema(
    {vol.Required("amount"): vol.All(vol.Coerce(float), vol.Range(min=0, max=MAX_BUDGET))}
)
RECEIPT_SCHEMA = vol.Schema(
    {
        vol.Required("amount"): vol.All(vol.Coerce(float), vol.Range(min=0.01, max=MAX_BUDGET)),
        vol.Optional("date"): cv.date,
        vol.Optional("store", default=""): vol.All(cv.string, vol.Length(max=60)),
        vol.Optional("note", default=""): vol.All(cv.string, vol.Length(max=120)),
    }
)
REMOVE_RECEIPT_SCHEMA = vol.Schema({vol.Required("id"): cv.string})
HISTORY_SCHEMA = vol.Schema(
    {vol.Optional("start_date"): cv.date, vol.Optional("end_date"): cv.date}
)
HISTORY_DAYS_SCHEMA = vol.Schema(
    {vol.Required("days"): vol.All(vol.Coerce(int), vol.In(KEEP_CHOICES))}
)
EASY_SCHEMA = vol.Schema({vol.Optional("date"): cv.date})
CHECK_REMA_SCHEMA = vol.Schema(
    {
        vol.Optional("items", default="hakket oksekød, kartofler, letmælk"): vol.All(
            cv.string, lambda text: [x.strip() for x in text.split(",") if x.strip()][:30]
        )
    }
)
FIXED_DAYS_SCHEMA = vol.Schema(
    {
        vol.Optional("enabled"): cv.boolean,
        vol.Optional("days"): vol.All(cv.ensure_list, [vol.In(DAY_KEYS)]),
        vol.Optional("text"): vol.All(cv.string, vol.Length(max=60)),
    }
)
WEEKLY_SCHEMA = vol.Schema(
    {
        vol.Required("name"): vol.All(cv.string, vol.Length(max=60)),
        vol.Optional("times", default=1): vol.All(vol.Coerce(int), vol.Range(min=0, max=7)),
    }
)
MISSING_SCHEMA = vol.Schema(
    {
        vol.Required("date"): cv.date,
        vol.Required("item"): cv.string,
        vol.Required("have"): cv.boolean,
    }
)
ADJUST_SCHEMA = vol.Schema(
    {
        vol.Required("date"): cv.date,
        vol.Required("change"): vol.All(cv.string, vol.Length(max=200)),
    }
)
THEME_SCHEMA = vol.Schema(
    {vol.Optional("theme", default=""): vol.All(cv.string, vol.Length(max=60))}
)
SEND_REMA_SCHEMA = vol.Schema(
    {vol.Optional("account"): cv.string, vol.Optional("everything", default=False): cv.boolean}
)
READ_RECEIPT_SCHEMA = vol.Schema(
    {
        # Et media-source-id, eller det, mediefeltet giver: {"media_content_id": ...}
        vol.Required("image"): vol.Any(cv.string, dict, [vol.Any(cv.string, dict)]),
        vol.Optional("store"): cv.string,
        vol.Optional("remove_image", default=True): cv.boolean,
    }
)
ALTERNATIVE_SCHEMA = vol.Schema({vol.Required("date"): cv.date, vol.Required("dish"): cv.string})
EAT_OUT_SCHEMA = vol.Schema(
    {
        vol.Required("date"): cv.date,
        vol.Optional("eating_out", default=True): cv.boolean,
        vol.Optional("every_week", default=False): cv.boolean,
    }
)
REMOVE_DISH_SCHEMA = vol.Schema(
    {vol.Required("date"): cv.date, vol.Optional("remove", default=True): cv.boolean}
)
FIX_SCHEMA = vol.Schema({vol.Required("id"): cv.string, vol.Optional("action"): cv.string})
TIMER_SCHEMA = vol.Schema(
    {
        vol.Required("minutes"): vol.All(vol.Coerce(float), vol.Range(min=0.1, max=1440)),
        vol.Optional("name", default=""): cv.string,
    }
)
VOTE_SCHEMA = vol.Schema(
    {
        vol.Required("date"): cv.date,
        vol.Required("dish"): cv.string,
        vol.Required("person"): cv.string,
        vol.Required("vote"): vol.In(("up", "down", "none")),
    }
)
ASK_VOTES_SCHEMA = vol.Schema(
    {
        vol.Required("phones"): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional("path", default=""): cv.string,
    }
)
USE_BOTTLE_SCHEMA = vol.Schema(
    {
        vol.Required("date"): cv.date,
        vol.Required("bottle"): cv.string,
        vol.Optional("cl"): vol.All(vol.Coerce(float), vol.Range(0.1, 1000)),
    }
)
UNDO_BOTTLE_SCHEMA = vol.Schema({vol.Required("date"): cv.date})
FIND_OFFERS_SCHEMA = vol.Schema(
    {
        vol.Required("items"): vol.All(
            cv.ensure_list, [vol.All(cv.string, vol.Length(1, 80))], vol.Length(1, 20)
        ),
        vol.Optional("department"): vol.Match(r"^[a-z-]{1,40}\Z"),
    }
)
SCANNED_SCHEMA = vol.Schema(
    {
        vol.Required("code"): cv.string,
        vol.Required("name"): cv.string,
        vol.Optional("amount", default=""): cv.string,
        vol.Optional("frozen", default=False): cv.boolean,
    }
)
APPROVE_SCHEMA = vol.Schema({vol.Optional("approved", default=True): cv.boolean})
PAID_SCHEMA = vol.Schema(
    {
        vol.Required("key"): cv.string,
        vol.Optional("price"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0))),
    }
)
# En opskrift kan have flere typer. Én type som tekst virker også, som før.
KINDS_SCHEMA = vol.All(cv.ensure_list, vol.Length(min=1), [vol.In(KINDS)])
RECIPE_SCHEMA = vol.Schema(
    {
        vol.Required("name"): cv.string,
        vol.Required("minutes"): vol.All(vol.Coerce(int), vol.Range(min=1, max=600)),
        vol.Required("ingredients"): cv.string,
        vol.Optional("steps", default=""): cv.string,
        vol.Optional("description", default=""): cv.string,
        vol.Optional("overwrite", default=False): cv.boolean,
        vol.Optional("servings"): vol.All(vol.Coerce(float), vol.Range(min=0.5, max=MAX_PEOPLE)),
        vol.Optional("makes", default=""): cv.string,
        vol.Optional("kind", default=DINNER): KINDS_SCHEMA,
        vol.Optional("tags"): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional("favorite"): cv.boolean,
        vol.Optional("source", default=""): cv.string,
        vol.Optional("picture"): cv.string,
        vol.Optional("replaces", default=""): cv.string,
    }
)
IMPORT_RECIPE_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Exclusive("url", "from"): cv.string,
            vol.Optional("structured_only"): cv.boolean,
            vol.Exclusive("image", "from"): vol.All(
                cv.ensure_list, vol.Length(min=1, max=MAX_RECIPE_IMAGES), [vol.Any(cv.string, dict)]
            ),
            vol.Exclusive("text", "from"): vol.All(cv.string, vol.Length(min=1, max=14_000)),
        }
    ),
    cv.has_at_least_one_key("url", "image", "text"),
)
MARK_RECIPE_SCHEMA = vol.Schema(
    {
        vol.Required("name"): cv.string,
        vol.Optional("favorite"): cv.boolean,
        vol.Optional("kind"): KINDS_SCHEMA,
        vol.Optional("tags"): vol.All(cv.ensure_list, [cv.string]),
    }
)
PLAN_RECIPE_SCHEMA = vol.Schema(
    {
        vol.Optional("preview"): vol.All(cv.string, vol.Length(min=32, max=32)),
        vol.Optional("week"): vol.All(
            [{vol.Required("name"): cv.string, vol.Required("date"): cv.date}], vol.Length(max=6)
        ),
        vol.Required("name"): cv.string,
        vol.Required("date"): cv.date,
        vol.Required("people"): vol.All(vol.Coerce(float), vol.Range(min=0.5, max=MAX_PEOPLE)),
        vol.Optional("replace_dinner", default=False): cv.boolean,
        vol.Optional("kind"): vol.In(KINDS),
    }
)
EXTRA_SCHEMA = vol.Schema({vol.Required("id"): cv.string})
EXTRA_DONE_SCHEMA = EXTRA_SCHEMA.extend({vol.Optional("done", default=True): cv.boolean})
EXTRA_HAVE_SCHEMA = EXTRA_SCHEMA.extend(
    {vol.Required("have"): cv.boolean, vol.Optional("item"): cv.string}
)
SAVE_WEEK_SCHEMA = vol.Schema(
    {
        vol.Optional("name", default=""): vol.All(cv.string, vol.Length(max=MAX_NAME)),
        vol.Optional("dates"): vol.All(cv.ensure_list, [cv.date], vol.Length(min=1)),
    }
)
USE_WEEK_SCHEMA = EXTRA_SCHEMA.extend({vol.Optional("period", default=""): vol.In(("", *PERIODS))})
SAVE_RECIPE_SCHEMA = vol.Schema({vol.Required("date"): cv.date})
OWN_COUNT_SCHEMA = vol.Schema({vol.Required("count"): vol.All(vol.Coerce(int), vol.Range(0, 7))})
DINNER_TIME_SCHEMA = vol.Schema(
    {
        vol.Optional("time", default=""): cv.string,
        vol.Optional("lead"): vol.All(vol.Coerce(int), vol.Range(0, 120)),
    }
)
CLEAR_SCHEMA = vol.Schema({vol.Optional("only_checked", default=False): cv.boolean})
LINE_PRICE = vol.All(vol.Coerce(float), vol.Range(min=0, max=100000))
UPDATE_LINE_SCHEMA = vol.Schema(
    {
        vol.Required("id"): cv.string,
        vol.Required("line"): vol.All(vol.Coerce(int), vol.Range(min=0)),
        vol.Required("name"): cv.string,
        vol.Optional("amount"): cv.string,
        vol.Optional("category"): vol.In([*CATEGORIES, "produce"]),
        vol.Optional("price"): LINE_PRICE,
        vol.Optional("text"): cv.string,
    }
)
ADD_LINE_SCHEMA = vol.Schema(
    {
        vol.Required("id"): cv.string,
        vol.Required("name"): cv.string,
        vol.Optional("price", default=0): LINE_PRICE,
        vol.Optional("amount"): cv.string,
        vol.Optional("category"): vol.In([*CATEGORIES, "produce"]),
    }
)
REMOVE_LINE_SCHEMA = vol.Schema(
    {
        vol.Required("id"): cv.string,
        vol.Required("line"): vol.All(vol.Coerce(int), vol.Range(min=0)),
        vol.Optional("text"): cv.string,
    }
)
UPDATE_RECEIPT_SCHEMA = vol.Schema(
    {
        vol.Required("id"): cv.string,
        vol.Optional("date"): cv.date,
        vol.Optional("store"): cv.string,
        vol.Optional("amount"): vol.All(vol.Coerce(float), vol.Range(min=0.01, max=100000)),
    }
)
RESET_SCHEMA = vol.Schema(
    {vol.Required("what"): vol.All(cv.ensure_list, [vol.In(RESET_PARTS)], vol.Length(min=1))}
)


def _leftovers(value: str | None) -> str | None:
    """ "mon" -> "0", så det kan gemmes som ugedagens nummer. "off" og "random" er som de er."""
    if value is None or value in ("off", "random"):
        return value
    return str(DAY_KEYS.index(value))


GUESTS_SCHEMA = vol.Schema(
    {
        vol.Required("date"): cv.date,
        vol.Optional("extra_adults"): vol.All(vol.Coerce(int), vol.Range(min=0, max=20)),
        vol.Optional("extra_children"): vol.All(vol.Coerce(int), vol.Range(min=0, max=20)),
        vol.Optional("absent"): vol.All(cv.ensure_list, [cv.string]),
    }
)
REPLACE_SCHEMA = vol.Schema(
    {
        vol.Optional("dishes"): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional("dates"): vol.All(cv.ensure_list, [cv.date]),
        vol.Optional("wishes"): cv.string,
    }
)
RATE_SCHEMA = vol.Schema(
    {
        vol.Optional("dish"): cv.string,
        vol.Required("verdict"): vol.In([v.value for v in Verdict]),
        vol.Optional("disliked_by"): vol.All(cv.ensure_list, [cv.string]),
    }
)
ADD_PANTRY_SCHEMA = vol.Schema(
    {
        vol.Required("name"): cv.string,
        vol.Optional("amount"): vol.All(vol.Coerce(float), vol.Range(min=0, min_included=False)),
        vol.Optional("unit"): cv.string,
        vol.Optional("use_first", default=True): cv.boolean,
        vol.Optional("expires"): cv.date,
        vol.Optional("frozen", default=False): cv.boolean,
    }
)
ANSWER_STOCK_SCHEMA = vol.Schema(
    {
        vol.Required("answer"): vol.In(["yes", "gone", "later"]),
        vol.Optional("names"): vol.All(cv.ensure_list, [cv.string]),
    }
)
STOCK_DATE_SCHEMA = vol.Schema(
    {vol.Required("name"): cv.string, vol.Optional("date"): vol.Any(None, cv.date)}
)
REMOVE_PANTRY_SCHEMA = vol.Schema({vol.Required("name"): cv.string})
SPICE_SCHEMA = vol.Schema({vol.Required("spice"): vol.In([s.value for s in Spice])})
UPDATE_PANTRY_SCHEMA = vol.Schema(
    {
        vol.Required("name"): cv.string,
        vol.Optional("amount"): vol.All(vol.Coerce(float), vol.Range(min=0)),
        vol.Optional("unit"): cv.string,
        vol.Optional("change"): vol.Coerce(float),
        vol.Optional("use_first"): cv.boolean,
        vol.Optional("expires"): vol.Any(None, cv.date),
        vol.Optional("frozen"): cv.boolean,
    }
)
ANSWER_SCHEMA = vol.Schema(
    {vol.Required("id"): cv.string, vol.Optional("accept", default=True): cv.boolean}
)
SET_COOK_SCHEMA = vol.Schema(
    {
        vol.Required("date"): cv.date,
        vol.Optional("person", default=""): cv.string,
        vol.Optional("every_week", default=False): cv.boolean,
    }
)
COOK_OPTIONS_SCHEMA = vol.Schema(
    {
        vol.Optional("enabled"): cv.boolean,
        vol.Optional("person"): cv.string,
        vol.Optional("phone", default=""): cv.string,
    }
)
FRIDGE_SCHEMA = vol.Schema(
    {
        vol.Optional("items", default=""): cv.string,
        vol.Optional("source"): vol.In(SOURCES),
        vol.Optional("use_pantry", default=True): cv.boolean,  # det gamle valg
        vol.Optional("max_minutes"): vol.All(vol.Coerce(int), vol.Range(min=5, max=240)),
        vol.Optional("wishes", default=""): cv.string,
    }
)
FRIDGE_SHOP_SCHEMA = vol.Schema({vol.Optional("store"): cv.string})
FRIDGE_DONE_SCHEMA = vol.Schema({vol.Optional("cooked", default=True): cv.boolean})
COOKED_SCHEMA = vol.Schema(
    {
        vol.Optional("date"): cv.date,
        vol.Optional("cooked", default=True): cv.boolean,
    }
)
FAVORITE_SCHEMA = vol.Schema(
    {vol.Required("name"): cv.string, vol.Optional("always", default=False): cv.boolean}
)
SEASONING_SCHEMA = vol.Schema({vol.Required("level"): vol.In(SEASONINGS)})
TIME_SCHEMA = vol.Schema(
    {
        vol.Required("minutes"): vol.All(vol.Coerce(int), vol.Range(min=0, max=240)),
        vol.Optional("days"): vol.All(cv.ensure_list, [vol.In(DAY_KEYS)]),
    }
)
SWAP_SCHEMA = vol.Schema({vol.Required("date"): cv.date, vol.Required("other_date"): cv.date})
SKIP_SCHEMA = vol.Schema(
    {
        vol.Optional("date"): cv.date,
        vol.Optional("skipped", default=True): cv.boolean,
    }
)
MILK_SCHEMA = vol.Schema({vol.Required("milk"): vol.In(MILK_CHOICES)})
MILK_CHOICE_SCHEMA = vol.Schema(
    {
        vol.Required("date"): cv.date,
        vol.Required("item"): cv.string,
        vol.Optional("use_usual", default=True): cv.boolean,
    }
)
CHEF_SCHEMA = vol.Schema({vol.Required("name", default=""): vol.Any(None, cv.string)})
NAME_SCHEMA = vol.Schema({vol.Required("name"): cv.string})
STAPLE_MISSING_SCHEMA = vol.Schema(
    {
        vol.Required("name"): cv.string,
        vol.Optional("missing", default=True): cv.boolean,
    }
)
SET_PREFERRED_SCHEMA = vol.Schema(
    {vol.Required("item"): cv.string, vol.Required("preferred"): cv.string}
)
REMOVE_PREFERRED_SCHEMA = vol.Schema({vol.Required("item"): cv.string})
ADD_SHOPPING_SCHEMA = vol.Schema(
    {vol.Required("item"): cv.string, vol.Optional("store"): cv.string}
)
GUESTS_TONIGHT_SCHEMA = vol.Schema(
    {vol.Optional(k): vol.All(vol.Coerce(int), vol.Range(0, 20)) for k in ("adults", "children")}
)
TO_FIXMATE_SCHEMA = vol.Schema(
    {
        vol.Required("id"): cv.string,
        vol.Required("line"): vol.All(vol.Coerce(int), vol.Range(min=0)),
    }
)
WISHES_SCHEMA = vol.Schema(
    {vol.Optional("next_menu"): cv.string, vol.Optional("always"): cv.string}
)
LEFTOVERS_SCHEMA = vol.Schema(
    {
        vol.Required("date"): cv.date,
        vol.Optional("leftovers", default=True): cv.boolean,
    }
)


CARD_URL = "/menumate_static/menumate-card.js"
CARD_FILE = Path(__file__).parent / "frontend" / "menumate-card.js"


async def _register_card(hass: HomeAssistant) -> None:
    """Gør MenuMate-kortet tilgængeligt i alle dashboards, uden at man skal tilføje en ressource."""
    http = getattr(hass, "http", None)
    if http is None:
        return  # ingen webserver (fx i tests)
    try:
        from homeassistant.components.http import StaticPathConfig

        files = [
            CARD_FILE,
            *(
                CARD_FILE.with_name(x)
                for x in ("look.js", "hub.js", "qr.js", "offline.js", "planner.js", "planner-ui.js")
            ),
        ]
        await http.async_register_static_paths(
            [StaticPathConfig(f"/menumate_static/{x.name}", str(x), False) for x in files]
        )
        if "frontend" in hass.config.components:
            from homeassistant.components.frontend import add_extra_js_url

            version = (await async_get_integration(hass, DOMAIN)).version
            add_extra_js_url(hass, f"{CARD_URL}?v={version}")
    except (ImportError, RuntimeError, ValueError) as err:
        _LOGGER.warning("Kortet kunne ikke registreres, men resten virker: %s", err)


def _manager(hass: HomeAssistant) -> MenuMateManager:
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        language = "da" if hass.config.language.startswith("da") else "en"
        raise ServiceValidationError(msg(language, "not_set_up"))
    return entries[0].runtime_data


class RecipesView(HomeAssistantView):
    """Filen med alle opskrifter. Kortet henter den med en midlertidig, underskrevet adresse."""

    url = RECIPES_URL
    name = "api:menumate:recipes"

    async def get(self, request: web.Request) -> web.Response:
        hass = request.app[KEY_HASS]
        try:
            manager = _manager(hass)
        except HomeAssistantError:
            return self.json_message("MenuMate", HTTPStatus.SERVICE_UNAVAILABLE)
        what = "opskrifter" if manager.language == "da" else "recipes"
        name = f"menumate-{what}-{dt_util.now().date().isoformat()}.json"
        return web.Response(
            body=(await manager.async_recipes_file()).encode(),
            content_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{name}"'},
        )

    async def post(self, request: web.Request) -> web.Response:
        """Hent opskrifter fra filen. Med billeder er den for stor til en handling."""
        try:
            data = await _body(request, MAX_RECIPES_FILE)
            text = data.decode("utf-8-sig", errors="replace")
            return self.json(await _manager(request.app[KEY_HASS]).async_load_recipes(text))
        except HomeAssistantError as err:
            return self.json_message(str(err), HTTPStatus.BAD_REQUEST)


async def _body(request: web.Request, limit: int) -> bytes:
    """Det, der er sendt, læst lidt ad gangen, så noget for stort bliver stoppet undervejs."""
    data = bytearray()
    async for chunk in request.content.iter_chunked(65536):
        data += chunk
        if len(data) > limit:
            manager = _manager(request.app[KEY_HASS])
            raise ServiceValidationError(manager.tr("upload_big", mb=limit // 1_000_000))
    return bytes(data)


class PictureUploadView(HomeAssistantView):
    """Kortet lægger et billede til en opskrift op her og får adressen."""

    url = PICTURES_URL
    name = "api:menumate:pictures"

    async def post(self, request: web.Request) -> web.Response:
        try:
            manager = _manager(request.app[KEY_HASS])
            data = await _body(request, MAX_PICTURE)
            return self.json({"picture": await manager.async_add_picture(data)})
        except HomeAssistantError as err:
            return self.json_message(str(err), HTTPStatus.BAD_REQUEST)


class PictureView(HomeAssistantView):
    """Et billede. Browseren kan ikke sende et login med til et billede, så adressen er
    tilfældig og umulig at gætte, ligesom for Home Assistants egne uploadede billeder."""

    url = PICTURES_URL + "/{name}"
    name = "api:menumate:picture"
    requires_auth = False

    async def get(self, request: web.Request, name: str) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        if not is_picture_name(name):
            return web.Response(status=HTTPStatus.NOT_FOUND)
        path = Path(hass.config.path(*PICTURE_DIR, name))
        if not await hass.async_add_executor_job(path.is_file):
            return web.Response(status=HTTPStatus.NOT_FOUND)
        return web.FileResponse(
            path,
            headers={
                "Content-Type": TYPES[name.rpartition(".")[2]],
                "Cache-Control": "private, max-age=2678400, immutable",
                "X-Content-Type-Options": "nosniff",
            },
        )


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    if getattr(hass, "http", None) is not None:
        for view in (RecipesView(), PictureUploadView(), PictureView(), ShareView()):
            hass.http.register_view(view)
    calls.async_setup(hass)

    async def generate(call: ServiceCall) -> None:
        await _manager(hass).async_generate(
            dinners=call.data.get("dinners"),
            max_minutes=call.data.get("max_minutes"),
            wishes=call.data.get("wishes"),
            theme=call.data.get("theme"),
            start=call.data.get("start_date"),
            period=call.data.get("period"),
            diets=call.data.get("diets"),
            spice=call.data.get("spice"),
            saving=call.data.get("saving"),
            max_stores=call.data.get("max_stores"),
            favorite_stores=call.data.get("favorite_stores"),
            weekdays=[DAY_KEYS.index(d) for d in call.data["days"]]
            if "days" in call.data
            else None,
            leftovers=_leftovers(call.data.get("leftovers")),
            use_up=call.data["use_up"],
        )

    async def replace(call: ServiceCall) -> None:
        await _manager(hass).async_replace(
            dates=call.data.get("dates"),
            dishes=call.data.get("dishes"),
            wishes=call.data.get("wishes"),
        )

    async def guests(call: ServiceCall) -> None:
        await _manager(hass).async_set_guests(
            call.data["date"],
            extra_adults=call.data.get("extra_adults"),
            extra_children=call.data.get("extra_children"),
            absent=call.data.get("absent"),
        )

    async def rate(call: ServiceCall) -> None:
        await _manager(hass).async_rate(
            call.data.get("dish"),
            Verdict(call.data["verdict"]),
            call.data.get("disliked_by"),
        )

    async def refresh(call: ServiceCall) -> None:
        await _manager(hass).async_refresh_list()

    async def add_pantry(call: ServiceCall) -> None:
        manager = _manager(hass)
        amount = call.data.get("amount")
        unit = call.data.get("unit")
        if amount is None and not unit:
            # Ingen mængde givet: navnet må gerne være en hel tekst som "2 kg kartofler, 6 æg"
            await manager.async_add_pantry_text(
                call.data["name"].strip(),
                use_first=call.data["use_first"],
                expires=call.data.get("expires"),
                frozen=call.data["frozen"],
            )
            return
        if amount is not None and not unit:
            raise ServiceValidationError(manager.tr("need_unit"))
        await manager.async_add_pantry(
            PantryItem(
                name=call.data["name"].strip(),
                amount=amount,
                unit=unit,
                use_first=call.data["use_first"],
                expires=call.data.get("expires"),
                frozen=call.data["frozen"],
            ).measured()
        )

    async def leftovers(call: ServiceCall) -> None:
        await _manager(hass).async_set_leftovers(call.data["date"], call.data["leftovers"])

    async def set_spice(call: ServiceCall) -> None:
        """Gem, hvor stærk maden må være (chili). Gælder fra næste menu."""
        _manager(hass)  # fejl, hvis MenuMate ikke er sat op
        entry = hass.config_entries.async_loaded_entries(DOMAIN)[0]
        if entry.options.get(CONF_SPICE) != call.data["spice"]:
            hass.config_entries.async_update_entry(
                entry, options={**entry.options, CONF_SPICE: call.data["spice"]}
            )

    async def update_pantry(call: ServiceCall) -> None:
        manager = _manager(hass)
        data = call.data
        await manager.async_update_pantry(
            data["name"],
            amount=data.get("amount"),
            unit=data.get("unit"),
            delta=data.get("change"),
            use_first=data.get("use_first"),
            expires=data.get("expires"),
            frozen=data.get("frozen"),
            clear_expires="expires" in data and data["expires"] is None,
        )

    async def cooked(call: ServiceCall) -> None:
        manager = _manager(hass)
        day = call.data.get("date")
        if day is None:
            current = manager.current_dinner()
            if current is None:
                raise ServiceValidationError(manager.tr("no_dish_to_rate"))
            day = current.day
        await manager.async_mark_cooked(day, call.data["cooked"])

    async def skip(call: ServiceCall) -> None:
        manager = _manager(hass)
        day = call.data.get("date")
        if day is None:
            current = manager.current_dinner()
            if current is None:
                raise ServiceValidationError(manager.tr("no_dish_to_rate"))
            day = current.day
        await manager.async_skip(day, call.data["skipped"])

    async def add_favorite(call: ServiceCall) -> None:
        await _manager(hass).async_add_favorite(call.data["name"], call.data["always"])

    async def remove_favorite(call: ServiceCall) -> None:
        await _manager(hass).async_remove_favorite(call.data["name"])

    async def set_seasoning(call: ServiceCall) -> None:
        await _manager(hass).async_set_seasoning(call.data["level"])

    async def cooking_time(call: ServiceCall) -> None:
        days = call.data.get("days")
        await _manager(hass).async_set_cooking_time(
            call.data["minutes"], [DAY_KEYS.index(d) for d in days] if days else None
        )

    async def swap(call: ServiceCall) -> None:
        await _manager(hass).async_swap_days(call.data["date"], call.data["other_date"])

    async def set_milk(call: ServiceCall) -> None:
        await _manager(hass).async_set_milk(call.data["milk"])

    async def milk_choice(call: ServiceCall) -> None:
        await _manager(hass).async_milk_choice(
            call.data["date"], call.data["item"], call.data["use_usual"]
        )

    async def add_avoid(call: ServiceCall) -> None:
        await _manager(hass).async_add_avoid(call.data["name"])

    async def remove_avoid(call: ServiceCall) -> None:
        await _manager(hass).async_remove_avoid(call.data["name"])

    async def set_chef_name(call: ServiceCall) -> None:
        await _manager(hass).async_set_chef_name(call.data.get("name") or "")

    async def add_staple(call: ServiceCall) -> None:
        await _manager(hass).async_add_staple(call.data["name"])

    async def remove_staple(call: ServiceCall) -> None:
        await _manager(hass).async_remove_staple(call.data["name"])

    async def staple_missing(call: ServiceCall) -> None:
        await _manager(hass).async_staple_missing(call.data["name"], call.data["missing"])

    async def set_preferred(call: ServiceCall) -> None:
        await _manager(hass).async_set_preferred(call.data["item"], call.data["preferred"])

    async def remove_preferred(call: ServiceCall) -> None:
        await _manager(hass).async_remove_preferred(call.data["item"])

    async def add_shopping(call: ServiceCall) -> None:
        await _manager(hass).async_add_shopping(call.data["item"], call.data.get("store"))

    async def stop(call: ServiceCall) -> None:
        await _manager(hass).async_cancel()

    async def set_menu_days(call: ServiceCall) -> None:
        days = call.data.get("days")
        await _manager(hass).async_set_menu_days(
            [DAY_KEYS.index(d) for d in days] if days else None,
            _leftovers(call.data.get("leftovers")),
        )

    async def set_wishes(call: ServiceCall) -> None:
        await _manager(hass).async_set_wishes(
            next_menu=call.data.get("next_menu"), always=call.data.get("always")
        )

    async def set_budget(call: ServiceCall) -> None:
        await _manager(hass).async_set_budget(call.data["amount"])

    async def add_receipt(call: ServiceCall) -> None:
        await _manager(hass).async_add_receipt(
            call.data["amount"],
            day=call.data.get("date"),
            store=call.data["store"],
            note=call.data["note"],
        )

    async def remove_receipt(call: ServiceCall) -> None:
        await _manager(hass).async_remove_receipt(call.data["id"])

    async def set_paid(call: ServiceCall) -> None:
        await _manager(hass).async_set_paid(call.data["key"], call.data.get("price"))

    async def add_recipe(call: ServiceCall) -> None:
        await _manager(hass).async_add_recipe(
            call.data["name"],
            call.data["minutes"],
            call.data["ingredients"],
            call.data["steps"],
            call.data["description"],
            **{
                k: v
                for k, v in call.data.items()
                if k not in ("name", "minutes", "ingredients", "steps", "description")
            },
        )

    async def get_recipes(call: ServiceCall) -> ServiceResponse:
        manager = _manager(hass)
        if query := call.data.get("search"):
            result = await search_recipes(hass, query, call.data.get("sources"))
            if people := call.data.get("week_people"):
                result["preview"] = await manager.preview_web_week(
                    result["results"], people, call.data.get("budget", 0)
                )
            return result
        return manager.cookbook()

    async def import_recipe(call: ServiceCall) -> ServiceResponse:
        images = [
            str(x.get("media_content_id") or "") if isinstance(x, dict) else x
            for x in call.data.get("image", [])
        ]
        return await _manager(hass).async_import_recipe(
            url=call.data.get("url", ""),
            images=images or None,
            text=call.data.get("text", ""),
            structured_only=call.data.get("structured_only", False),
        )

    async def share_recipe(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_share_recipe(call.data["name"])

    async def stop_sharing(call: ServiceCall) -> None:
        await _manager(hass).async_stop_sharing(call.data["name"])

    async def clear_draft(call: ServiceCall) -> None:
        await _manager(hass).async_clear_draft()

    async def mark_recipe(call: ServiceCall) -> None:
        await _manager(hass).async_mark_recipe(**call.data)

    async def plan_recipe(call: ServiceCall) -> ServiceResponse:
        if "week" in call.data:
            first = {"name": call.data["name"], "date": call.data["date"]}
            ids = await _manager(hass).async_recipe_week(
                [first, *call.data["week"]], call.data["people"], call.data.get("preview", "")
            )
            return {"id": ids[0], "ids": ids}
        extra = await _manager(hass).async_plan_recipe(
            call.data["name"],
            call.data["date"],
            call.data["people"],
            replace_dinner=call.data["replace_dinner"],
            kind=call.data.get("kind"),
        )
        return {"id": extra}

    async def unplan_recipe(call: ServiceCall) -> None:
        await _manager(hass).async_unplan_recipe(call.data["id"])

    async def recipe_done(call: ServiceCall) -> None:
        await _manager(hass).async_extra_done(call.data["id"], call.data["done"])

    async def recipe_have(call: ServiceCall) -> None:
        await _manager(hass).async_answer_extra(
            call.data["id"], call.data["have"], call.data.get("item")
        )

    async def save_week(call: ServiceCall) -> None:
        await _manager(hass).async_save_week(call.data["name"], call.data.get("dates"))

    async def use_week(call: ServiceCall) -> None:
        await _manager(hass).async_use_week(call.data["id"], call.data["period"])

    async def remove_week(call: ServiceCall) -> None:
        await _manager(hass).async_remove_week(call.data["id"])

    async def remove_recipe(call: ServiceCall) -> None:
        await _manager(hass).async_remove_recipe(call.data["name"])

    async def restore_recipe(call: ServiceCall) -> None:
        await _manager(hass).async_restore_recipe(call.data["id"])

    async def load_recipes(call: ServiceCall) -> dict[str, int]:
        return await _manager(hass).async_load_recipes(call.data["text"])

    async def delete_binned(call: ServiceCall) -> None:
        await _manager(hass).async_delete_binned(call.data["id"])

    async def save_recipe(call: ServiceCall) -> None:
        await _manager(hass).async_save_as_recipe(call.data["date"])

    async def own_count(call: ServiceCall) -> None:
        await _manager(hass).async_set_own_count(call.data["count"])

    async def dinner_time(call: ServiceCall) -> None:
        await _manager(hass).async_set_dinner_time(call.data["time"], call.data.get("lead"))

    async def use_alternative(call: ServiceCall) -> None:
        await _manager(hass).async_use_alternative(call.data["date"], call.data["dish"])

    async def read_receipt(call: ServiceCall) -> ServiceResponse:
        given = call.data["image"]
        images = [
            str(x.get("media_content_id") or "") if isinstance(x, dict) else x
            for x in (given if isinstance(given, list) else [given])
        ]
        if not images or not all(images):
            raise ServiceValidationError(_manager(hass).tr("receipt_unreadable"))
        return await _manager(hass).async_read_receipt(
            images,
            store=call.data.get("store"),
            remove_image=call.data["remove_image"],
        )

    async def add_kitchen(call: ServiceCall) -> None:
        await _manager(hass).async_add_kitchen(call.data["name"])

    async def remove_kitchen(call: ServiceCall) -> None:
        await _manager(hass).async_remove_kitchen(call.data["name"])

    async def fixed_days(call: ServiceCall) -> None:
        await _manager(hass).async_set_fixed_days(
            enabled=call.data.get("enabled"),
            days=[DAY_KEYS.index(d) for d in call.data.get("days", [])],
            text=call.data.get("text"),
        )

    async def weekly(call: ServiceCall) -> None:
        await _manager(hass).async_set_weekly(call.data["name"], call.data["times"])

    async def adjust(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_adjust_dish(call.data["date"], call.data["change"])

    async def answer_missing(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_answer_missing(
            call.data["date"], call.data["item"], call.data["have"]
        )

    async def own_prices(call: ServiceCall) -> ServiceResponse:
        return {"priced": await _manager(hass).async_update_own_prices()}

    async def place(call: ServiceCall) -> ServiceResponse:
        return {"stores": await _manager(hass).async_place_items()}

    async def tell(call: ServiceCall) -> ServiceResponse:
        lines = await _manager(hass).async_tell_phones(call.data["phones"])
        return {"message": "\n".join(lines)}

    async def store_notice(call: ServiceCall) -> None:
        await _manager(hass).async_set_store_notice(
            enabled=call.data.get("enabled"),
            person=call.data.get("person"),
            phone=call.data.get("phone"),
        )

    async def test_store(call: ServiceCall) -> ServiceResponse:
        return {"message": await _manager(hass).async_test_store_notice()}

    async def feedback(call: ServiceCall) -> None:
        await _manager(hass).async_dish_feedback(
            call.data.get("dish"), call.data["feedback"], call.data.get("comment")
        )

    async def ai_log(call: ServiceCall) -> ServiceResponse:
        return _manager(hass).ai_log(call.data.get("rev"))

    async def start_timer(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_start_timer(call.data["minutes"], call.data["name"])

    async def stop_timer(call: ServiceCall) -> None:
        await _manager(hass).async_stop_timer(call.data["id"])

    async def vote(call: ServiceCall) -> None:
        value = {"up": 1, "down": -1, "none": 0}[call.data["vote"]]
        await _manager(hass).async_vote(
            call.data["date"], call.data["dish"], call.data["person"], value
        )

    async def ask_votes(call: ServiceCall) -> None:
        await _manager(hass).async_ask_votes(call.data["phones"], call.data["path"])

    async def use_bottle(call: ServiceCall) -> None:
        await _manager(hass).async_use_bottle(
            call.data["date"], call.data["bottle"], call.data.get("cl")
        )

    async def undo_bottle(call: ServiceCall) -> None:
        await _manager(hass).async_undo_bottle(call.data["date"])

    async def voice(call: ServiceCall) -> ServiceResponse:
        return {"reply": await _manager(hass).async_say(call.data["text"])}

    async def check_stock(call: ServiceCall) -> None:
        await _manager(hass).async_check_stock(force=True)

    async def answer_stock(call: ServiceCall) -> None:
        manager = _manager(hass)
        names = call.data.get("names") or [i.name for i in manager.stock_due()]
        await manager.async_answer_stock(call.data["answer"], names)

    async def stock_date(call: ServiceCall) -> None:
        await _manager(hass).async_set_check_date(call.data["name"], call.data.get("date"))

    async def find_barcode(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_find_barcode(call.data["code"])

    async def add_scanned(call: ServiceCall) -> None:
        data = call.data
        await _manager(hass).async_add_scanned(
            data["code"], data["name"], data["amount"], data["frozen"]
        )

    async def check_weeks(call: ServiceCall) -> ServiceResponse:
        return {"weeks": await _manager(hass).async_check_weeks(tell=False)}

    async def check_bargains(call: ServiceCall) -> ServiceResponse:
        return {"bargains": await _manager(hass).async_check_bargains()}

    async def find_offers(call: ServiceCall) -> ServiceResponse:
        return {
            "offers": await _manager(hass).async_find_offers(
                call.data["items"], call.data.get("department")
            )
        }

    async def set_ai_log(call: ServiceCall) -> None:
        await _manager(hass).async_set_ai_log(call.data["enabled"])

    async def undo_adjust(call: ServiceCall) -> None:
        await _manager(hass).async_undo_adjust(call.data["date"])

    async def set_theme(call: ServiceCall) -> None:
        await _manager(hass).async_set_theme(call.data["theme"])

    async def send_rema(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_send_to_rema(
            call.data.get("account"), call.data["everything"]
        )

    async def set_cook(call: ServiceCall) -> None:
        await _manager(hass).async_set_cook(
            call.data["date"], call.data["person"], call.data["every_week"]
        )

    async def cook_options(call: ServiceCall) -> None:
        await _manager(hass).async_set_cook_options(
            enabled=call.data.get("enabled"),
            person=call.data.get("person"),
            phone=call.data["phone"],
        )

    async def fridge(call: ServiceCall) -> None:
        await _manager(hass).async_fridge_dish(
            call.data["items"],
            source=valid_source(call.data.get("source"), call.data["use_pantry"]),
            minutes=call.data.get("max_minutes"),
            wishes=call.data["wishes"],
        )

    async def fridge_shop(call: ServiceCall) -> None:
        await _manager(hass).async_fridge_shop(call.data.get("store"))

    async def fridge_save(call: ServiceCall) -> None:
        await _manager(hass).async_fridge_save()

    async def fridge_done(call: ServiceCall) -> None:
        await _manager(hass).async_fridge_done(call.data["cooked"])

    async def check_thaw(call: ServiceCall) -> None:
        await _manager(hass).async_check_thaw(force=True)

    async def check_rema(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_check_rema(call.data["items"])

    async def review(call: ServiceCall) -> None:
        await _manager(hass).async_review_list()

    async def answer(call: ServiceCall) -> None:
        await _manager(hass).async_answer_suggestion(call.data["id"], call.data["accept"])

    async def undo_item(call: ServiceCall) -> None:
        await _manager(hass).async_undo_swap(call.data["item"])

    async def check_salling(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_check_salling(call.data["items"])

    async def eat_out(call: ServiceCall) -> None:
        await _manager(hass).async_eat_out(
            call.data["date"], call.data["eating_out"], every_week=call.data["every_week"]
        )

    async def remove_dish(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_remove_dish(call.data["date"], call.data["remove"])

    async def check_economy(_call: ServiceCall) -> ServiceResponse:
        return _manager(hass).check_state()

    async def fix_economy(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_fix(call.data["id"], call.data.get("action", ""))

    async def approve(call: ServiceCall) -> None:
        await _manager(hass).async_approve(call.data["approved"])

    async def easy_evening(call: ServiceCall) -> None:
        await _manager(hass).async_easy_evening(call.data.get("date"))

    async def clear_shopping(call: ServiceCall) -> None:
        if call.data["only_checked"]:
            await _manager(hass).async_clear_checked()
        else:
            await _manager(hass).async_clear_shopping()

    async def update_receipt(call: ServiceCall) -> None:
        await _manager(hass).async_update_receipt(
            call.data["id"],
            day=call.data.get("date"),
            store=call.data.get("store"),
            amount=call.data.get("amount"),
        )

    async def get_receipt(call: ServiceCall) -> ServiceResponse:
        return _manager(hass).receipt_lines(call.data["id"])

    async def guests_tonight(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_guests_tonight(dict(call.data))

    async def save_to_fixmate(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_save_to_fixmate(call.data["id"], call.data["line"])

    async def cheap_oven(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_cheap_oven(call.data["date"])

    async def update_line(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_update_line(
            call.data["id"],
            call.data["line"],
            name=call.data["name"],
            amount=call.data.get("amount"),
            category=call.data.get("category"),
            price=call.data.get("price"),
            text=call.data.get("text"),
        )

    async def add_line(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_add_line(
            call.data["id"],
            name=call.data["name"],
            price=call.data["price"],
            amount=call.data.get("amount"),
            category=call.data.get("category"),
        )

    async def remove_line(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_remove_line(
            call.data["id"], call.data["line"], text=call.data.get("text")
        )

    async def store_line(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_store_line(
            call.data["id"], call.data["line"], text=call.data.get("text")
        )

    async def recheck_receipt(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_recheck_receipt(call.data["id"])

    async def get_purchases(call: ServiceCall) -> ServiceResponse:
        manager = _manager(hass)
        end = call.data.get("end_date") or dt_util.now().date()
        start = call.data.get("start_date") or end.replace(day=1)
        if start > end:
            raise ServiceValidationError(manager.tr("history_order"))
        return manager.purchases_state(start, end)

    async def reset_memory(call: ServiceCall) -> None:
        await _manager(hass).async_reset_memory(call.data["what"])

    async def get_history(call: ServiceCall) -> ServiceResponse:
        manager = _manager(hass)
        today = dt_util.now().date()
        end = call.data.get("end_date") or today
        start = call.data.get("start_date") or end - timedelta(days=6)
        if start > end:
            raise ServiceValidationError(manager.tr("history_order"))
        if (end - start).days > 400:
            raise ServiceValidationError(manager.tr("history_span"))
        return manager.history_between(start, end)

    async def set_history_days(call: ServiceCall) -> None:
        await _manager(hass).async_set_history_days(call.data["days"])

    async def check_expiring(call: ServiceCall) -> None:
        await _manager(hass).async_check_expiring(force=True)

    async def remove_pantry(call: ServiceCall) -> None:
        manager = _manager(hass)
        if not await manager.async_remove_pantry(call.data["name"]):
            raise ServiceValidationError(manager.tr("not_in_pantry", name=call.data["name"]))

    await _register_card(hass)
    hass.services.async_register(DOMAIN, SERVICE_GENERATE, generate, schema=GENERATE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_RATE, rate, schema=RATE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_REPLACE, replace, schema=REPLACE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_GUESTS, guests, schema=GUESTS_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_REFRESH, refresh, schema=vol.Schema({}))
    hass.services.async_register(DOMAIN, SERVICE_ADD_PANTRY, add_pantry, schema=ADD_PANTRY_SCHEMA)
    for name, handler, schema in (
        (SERVICE_REMOVE_PANTRY, remove_pantry, REMOVE_PANTRY_SCHEMA),
        (SERVICE_REMOVE_FAVORITE, remove_favorite, NAME_SCHEMA),
        (SERVICE_REMOVE_STAPLE, remove_staple, NAME_SCHEMA),
        (SERVICE_REMOVE_PREFERRED, remove_preferred, REMOVE_PREFERRED_SCHEMA),
        (SERVICE_REMOVE_KITCHEN, remove_kitchen, NAME_SCHEMA),
        (SERVICE_REMOVE_AVOID, remove_avoid, NAME_SCHEMA),
        (SERVICE_REMOVE_RECEIPT, remove_receipt, REMOVE_RECEIPT_SCHEMA),
        (SERVICE_REMOVE_RECIPE, remove_recipe, NAME_SCHEMA),
        (SERVICE_REMOVE_WEEK, remove_week, EXTRA_SCHEMA),
        (SERVICE_REMOVE_LINE, remove_line, REMOVE_LINE_SCHEMA),
    ):
        hass.services.async_register(
            DOMAIN,
            name,
            regret(_manager, handler),
            schema=schema,
            supports_response=SupportsResponse.OPTIONAL,
        )
    hass.services.async_register(DOMAIN, SERVICE_LEFTOVERS, leftovers, schema=LEFTOVERS_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_SPICE, set_spice, schema=SPICE_SCHEMA)
    for name, handler, schema in (
        (SERVICE_UPDATE_PANTRY, update_pantry, UPDATE_PANTRY_SCHEMA),
        (SERVICE_COOKED, cooked, COOKED_SCHEMA),
        (SERVICE_SAVE_WEEK, save_week, SAVE_WEEK_SCHEMA),
        (SERVICE_USE_WEEK, use_week, USE_WEEK_SCHEMA),
        (SERVICE_SKIP, skip, SKIP_SCHEMA),
        (SERVICE_SWAP, swap, SWAP_SCHEMA),
        (SERVICE_TIME, cooking_time, TIME_SCHEMA),
        (SERVICE_ADD_FAVORITE, add_favorite, FAVORITE_SCHEMA),
        (SERVICE_SEASONING, set_seasoning, SEASONING_SCHEMA),
        (SERVICE_ADD_STAPLE, add_staple, NAME_SCHEMA),
        (SERVICE_STAPLE_MISSING, staple_missing, STAPLE_MISSING_SCHEMA),
        (SERVICE_SET_PREFERRED, set_preferred, SET_PREFERRED_SCHEMA),
        (SERVICE_ADD_SHOPPING, add_shopping, ADD_SHOPPING_SCHEMA),
        (SERVICE_CANCEL, stop, vol.Schema({})),
        (SERVICE_WISHES, set_wishes, WISHES_SCHEMA),
        (SERVICE_MENU_DAYS, set_menu_days, DAYS_SCHEMA),
        (SERVICE_MILK, set_milk, MILK_SCHEMA),
        (SERVICE_ADD_AVOID, add_avoid, NAME_SCHEMA),
        (SERVICE_ADD_KITCHEN, add_kitchen, NAME_SCHEMA),
        (SERVICE_FIXED_DAYS, fixed_days, FIXED_DAYS_SCHEMA),
        (SERVICE_WEEKLY, weekly, WEEKLY_SCHEMA),
        (SERVICE_THEME, set_theme, THEME_SCHEMA),
        (SERVICE_SET_AI_LOG, set_ai_log, vol.Schema({vol.Required("enabled"): cv.boolean})),
        (
            SERVICE_FEEDBACK,
            feedback,
            vol.Schema(
                {
                    vol.Optional("dish"): cv.string,
                    vol.Optional("feedback", default=[]): vol.All(cv.ensure_list, [vol.In(TAGS)]),
                    vol.Optional("comment"): vol.All(cv.string, vol.Length(max=MAX_COMMENT)),
                }
            ),
        ),
        (
            SERVICE_STORE_NOTICE,
            store_notice,
            vol.Schema(
                {
                    vol.Optional("enabled"): cv.boolean,
                    vol.Optional("person"): cv.string,
                    vol.Optional("phone"): cv.string,
                }
            ),
        ),
        (SERVICE_STOP_TIMER, stop_timer, vol.Schema({vol.Required("id"): cv.string})),
        (SERVICE_VOTE, vote, VOTE_SCHEMA),
        (SERVICE_ASK_VOTES, ask_votes, ASK_VOTES_SCHEMA),
        (SERVICE_USE_BOTTLE, use_bottle, USE_BOTTLE_SCHEMA),
        (SERVICE_UNDO_BOTTLE, undo_bottle, UNDO_BOTTLE_SCHEMA),
        (SERVICE_ADD_SCANNED, add_scanned, SCANNED_SCHEMA),
        (SERVICE_UNDO_ADJUST, undo_adjust, vol.Schema({vol.Required("date"): cv.date})),
        (SERVICE_CHEF_NAME, set_chef_name, CHEF_SCHEMA),
        (SERVICE_MILK_CHOICE, milk_choice, MILK_CHOICE_SCHEMA),
        (SERVICE_BUDGET, set_budget, BUDGET_SCHEMA),
        (SERVICE_ADD_RECEIPT, add_receipt, RECEIPT_SCHEMA),
        (SERVICE_EASY_EVENING, easy_evening, EASY_SCHEMA),
        (SERVICE_USE_ALTERNATIVE, use_alternative, ALTERNATIVE_SCHEMA),
        (SERVICE_APPROVE, approve, APPROVE_SCHEMA),
        (SERVICE_EAT_OUT, eat_out, EAT_OUT_SCHEMA),
        (SERVICE_SET_COOK, set_cook, SET_COOK_SCHEMA),
        (SERVICE_COOK_OPTIONS, cook_options, COOK_OPTIONS_SCHEMA),
        (SERVICE_FRIDGE, fridge, FRIDGE_SCHEMA),
        (SERVICE_FRIDGE_SHOP, fridge_shop, FRIDGE_SHOP_SCHEMA),
        (SERVICE_FRIDGE_SAVE, fridge_save, vol.Schema({})),
        (SERVICE_FRIDGE_DONE, fridge_done, FRIDGE_DONE_SCHEMA),
        (SERVICE_CHECK_THAW, check_thaw, vol.Schema({})),
        (SERVICE_REVIEW, review, vol.Schema({})),
        (SERVICE_ANSWER, answer, ANSWER_SCHEMA),
        (SERVICE_UNDO_SWAP, undo_item, vol.Schema({vol.Required("item"): cv.string})),
        (SERVICE_SET_PAID, set_paid, PAID_SCHEMA),
        (SERVICE_ADD_RECIPE, add_recipe, RECIPE_SCHEMA),
        (SERVICE_RESTORE_RECIPE, restore_recipe, EXTRA_SCHEMA),
        (SERVICE_DELETE_BINNED, delete_binned, EXTRA_SCHEMA),
        (SERVICE_CLEAR_DRAFT, clear_draft, vol.Schema({})),
        (SERVICE_MARK_RECIPE, mark_recipe, MARK_RECIPE_SCHEMA),
        (SERVICE_UNPLAN_RECIPE, unplan_recipe, EXTRA_SCHEMA),
        (SERVICE_RECIPE_DONE, recipe_done, EXTRA_DONE_SCHEMA),
        (SERVICE_RECIPE_HAVE, recipe_have, EXTRA_HAVE_SCHEMA),
        (SERVICE_SAVE_RECIPE, save_recipe, SAVE_RECIPE_SCHEMA),
        (SERVICE_OWN_COUNT, own_count, OWN_COUNT_SCHEMA),
        (SERVICE_DINNER_TIME, dinner_time, DINNER_TIME_SCHEMA),
        (SERVICE_CLEAR_SHOPPING, clear_shopping, CLEAR_SCHEMA),
        (SERVICE_UPDATE_RECEIPT, update_receipt, UPDATE_RECEIPT_SCHEMA),
        (SERVICE_RESET_MEMORY, reset_memory, RESET_SCHEMA),
        (SERVICE_CHECK_EXPIRY, check_expiring, vol.Schema({})),
        (SERVICE_CHECK_STOCK, check_stock, vol.Schema({})),
        (SERVICE_ANSWER_STOCK, answer_stock, ANSWER_STOCK_SCHEMA),
        (SERVICE_STOCK_DATE, stock_date, STOCK_DATE_SCHEMA),
        (SERVICE_HISTORY_DAYS, set_history_days, HISTORY_DAYS_SCHEMA),
    ):
        hass.services.async_register(DOMAIN, name, handler, schema=schema)
    hass.services.async_register(
        DOMAIN,
        SERVICE_CHECK_REMA,
        check_rema,
        schema=CHECK_REMA_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_CHECK_SALLING,
        check_salling,
        schema=CHECK_REMA_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_ANSWER_MISSING,
        answer_missing,
        schema=MISSING_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    for name, handler, schema in (
        (SERVICE_OWN_PRICES, own_prices, vol.Schema({})),
        (SERVICE_PLACE, place, vol.Schema({})),
        (SERVICE_UPDATE_LINE, update_line, UPDATE_LINE_SCHEMA),
        (SERVICE_ADD_LINE, add_line, ADD_LINE_SCHEMA),
        (SERVICE_RECHECK, recheck_receipt, REMOVE_RECEIPT_SCHEMA),
        (SERVICE_TEST_STORE, test_store, vol.Schema({})),
        (
            SERVICE_TELL,
            tell,
            vol.Schema({vol.Required("phones"): vol.All(cv.ensure_list, [cv.string])}),
        ),
    ):
        hass.services.async_register(
            DOMAIN, name, handler, schema=schema, supports_response=SupportsResponse.OPTIONAL
        )
    hass.services.async_register(
        DOMAIN,
        SERVICE_AI_LOG,
        ai_log,
        schema=vol.Schema({vol.Optional("rev"): vol.Coerce(int)}),
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_ADJUST,
        adjust,
        schema=ADJUST_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SEND_REMA,
        send_rema,
        schema=SEND_REMA_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_READ_RECEIPT,
        read_receipt,
        schema=READ_RECEIPT_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_HISTORY,
        get_history,
        schema=HISTORY_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_RECEIPT,
        get_receipt,
        schema=REMOVE_RECEIPT_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    for name, handler, schema, response in (
        (SERVICE_REMOVE_DISH, remove_dish, REMOVE_DISH_SCHEMA, SupportsResponse.OPTIONAL),
        (SERVICE_GUESTS_TONIGHT, guests_tonight, GUESTS_TONIGHT_SCHEMA, SupportsResponse.OPTIONAL),
        (SERVICE_TO_FIXMATE, save_to_fixmate, TO_FIXMATE_SCHEMA, SupportsResponse.OPTIONAL),
        (
            SERVICE_CHEAP_OVEN,
            cheap_oven,
            vol.Schema({vol.Required("date"): cv.date}),
            SupportsResponse.ONLY,
        ),
        (
            SERVICE_GET_RECIPES,
            get_recipes,
            vol.Schema(
                {
                    vol.Optional("search"): vol.All(
                        cv.string, str.strip, vol.Length(min=2, max=80)
                    ),
                    vol.Optional("sources"): vol.All(
                        [vol.In(tuple(SITES.values()))], vol.Length(min=1, max=5)
                    ),
                    vol.Optional("week_people"): vol.All(
                        vol.Coerce(int), vol.Range(min=1, max=MAX_PEOPLE)
                    ),
                    vol.Optional("budget"): vol.All(
                        vol.Coerce(float), vol.Range(min=0, max=1000000)
                    ),
                }
            ),
            SupportsResponse.ONLY,
        ),
        (
            SERVICE_SHARE_RECIPE,
            share_recipe,
            vol.Schema({vol.Required("name"): cv.string}),
            SupportsResponse.ONLY,
        ),
        (
            SERVICE_STOP_SHARING,
            stop_sharing,
            vol.Schema({vol.Required("name"): cv.string}),
            SupportsResponse.NONE,
        ),
        (
            SERVICE_LOAD_RECIPES,
            load_recipes,
            vol.Schema({vol.Required("text"): vol.All(cv.string, vol.Length(max=4_000_000))}),
            SupportsResponse.OPTIONAL,
        ),
        (SERVICE_IMPORT_RECIPE, import_recipe, IMPORT_RECIPE_SCHEMA, SupportsResponse.OPTIONAL),
        (SERVICE_PLAN_RECIPE, plan_recipe, PLAN_RECIPE_SCHEMA, SupportsResponse.OPTIONAL),
        (SERVICE_STORE_LINE, store_line, REMOVE_LINE_SCHEMA, SupportsResponse.OPTIONAL),
        (SERVICE_CHECK, check_economy, vol.Schema({}), SupportsResponse.ONLY),
        (SERVICE_FIX, fix_economy, FIX_SCHEMA, SupportsResponse.OPTIONAL),
        (SERVICE_START_TIMER, start_timer, TIMER_SCHEMA, SupportsResponse.OPTIONAL),
        (
            SERVICE_FIND_BARCODE,
            find_barcode,
            vol.Schema({vol.Required("code"): cv.string}),
            SupportsResponse.ONLY,
        ),
        (SERVICE_CHECK_BARGAINS, check_bargains, vol.Schema({}), SupportsResponse.OPTIONAL),
        (SERVICE_CHECK_WEEKS, check_weeks, vol.Schema({}), SupportsResponse.OPTIONAL),
        (SERVICE_FIND_OFFERS, find_offers, FIND_OFFERS_SCHEMA, SupportsResponse.ONLY),
        (
            SERVICE_VOICE,
            voice,
            vol.Schema({vol.Required("text"): vol.All(cv.string, vol.Length(min=1, max=500))}),
            SupportsResponse.OPTIONAL,
        ),
    ):
        hass.services.async_register(
            DOMAIN, name, handler, schema=schema, supports_response=response
        )
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_PURCHASES,
        get_purchases,
        schema=HISTORY_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    register_home(hass, _manager)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: MenuMateConfigEntry) -> bool:
    await async_restore_data(hass, entry)
    manager = MenuMateManager(hass, entry)
    await manager.async_load()
    await hub.attach(hass, entry)
    await manager.async_archive_past()  # dage, der er gået, mens Home Assistant var slukket
    await manager.async_new_day_extras(recount=False)
    entry.runtime_data = manager

    entry.async_on_unload(manager.async_stop_retry)
    await manager.async_resume_retry()
    if entry.options.get(CONF_AUTO, True):
        weekday = int(entry.options.get(CONF_AUTO_WEEKDAY, DEFAULT_AUTO_WEEKDAY))
        hour = int(entry.options.get(CONF_AUTO_HOUR, DEFAULT_AUTO_HOUR))

        @callback
        def _scheduled(now: datetime) -> None:
            if now.weekday() != weekday:
                return
            hass.async_create_background_task(
                _auto_generate(manager), name="menumate auto generate"
            )

        entry.async_on_unload(
            async_track_time_change(hass, _scheduled, hour=hour, minute=0, second=0)
        )

    @callback
    def _new_day(now: datetime) -> None:
        # "Dagens ret" og bedømmelser følger datoen, så sensorerne skal opdateres ved midnat.
        manager.notify()
        # Gårsdagens ret er spist: træk den fra lageret, hvis man ikke selv har gjort det.
        hass.async_create_task(_auto_consume(manager), name="menumate auto consume")

    entry.async_on_unload(async_track_time_change(hass, _new_day, hour=0, minute=0, second=1))

    @callback
    def _start_check(now: datetime) -> None:
        if manager.dinner_time is None or manager.start_notified == now.date():
            return
        hass.async_create_task(_check_start(manager), name="menumate start reminder")

    @callback
    def _party_check(now: datetime) -> None:
        if manager.parties:
            hass.async_create_task(_check_party(manager), name="menumate party lights")

    entry.async_on_unload(async_track_time_change(hass, _party_check, second=5))

    # Hvert minut: er det tid til at gå i gang med aftenens ret?
    entry.async_on_unload(async_track_time_change(hass, _start_check, second=20))

    @callback
    def _expiry_check(now: datetime) -> None:
        hass.async_create_task(_check_expiring(manager), name="menumate pantry reminder")

    expiry_hour = int(entry.options.get(CONF_EXPIRY_HOUR, DEFAULT_EXPIRY_HOUR))
    entry.async_on_unload(
        async_track_time_change(
            hass, _expiry_check, hour=max(0, min(expiry_hour, 23)), minute=0, second=5
        )
    )

    @callback
    def _thaw_check(now: datetime) -> None:
        hass.async_create_task(_check_thaw(manager), name="menumate thaw reminder")

    thaw_hour = int(entry.options.get(CONF_THAW_HOUR, DEFAULT_THAW_HOUR))
    entry.async_on_unload(
        async_track_time_change(
            hass, _thaw_check, hour=max(0, min(thaw_hour, 23)), minute=0, second=10
        )
    )

    @callback
    def _watch_prices(now: datetime) -> None:
        entry.async_create_background_task(
            hass, _smart(manager.async_check_bargains()), name="menumate price watch"
        )
        entry.async_create_background_task(
            hass, _smart(manager.async_check_weeks()), name="menumate saved weeks"
        )

    entry.async_on_unload(
        async_track_time_change(hass, _watch_prices, hour=WATCH_HOUR, minute=12, second=0)
    )

    @callback
    def _report(now: datetime) -> None:
        if now.weekday() == 6:
            hass.async_create_task(_smart(manager.async_send_report()), name="menumate report")

    entry.async_on_unload(
        async_track_time_change(hass, _report, hour=REPORT_HOUR, minute=0, second=15)
    )

    @callback
    def _budget(now: datetime) -> None:
        hass.async_create_task(_smart(manager.async_check_budget()), name="menumate budget")
        hass.async_create_task(_smart(manager.async_check_limits()), name="menumate limits")

    entry.async_on_unload(
        async_track_time_change(hass, _budget, hour=REPORT_HOUR, minute=2, second=15)
    )
    manager.watch_timers()
    entry.async_on_unload(manager.async_stop_timers)

    if manager.salling is not None:
        await manager.salling.load()

        @callback
        def _waste(now: datetime) -> None:
            if 7 <= now.hour <= 21:
                entry.async_create_background_task(
                    hass, _check_waste(manager), name="menumate food waste"
                )

        entry.async_on_unload(async_track_time_change(hass, _waste, minute=[5, 35], second=40))

    @callback
    def _phone_action(event: Event) -> None:
        # Knapperne på telefonbeskeden (Godkend / Byt dyreste ret).
        action = str(event.data.get("action") or "")
        if action in (
            ACTION_APPROVE,
            ACTION_SWAP_PRICIEST,
            ACTION_STOCK_YES,
            ACTION_STOCK_GONE,
            ACTION_STOCK_LATER,
        ):
            hass.async_create_task(_phone(manager, action), name="menumate phone action")

    entry.async_on_unload(hass.bus.async_listen("mobile_app_notification_action", _phone_action))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    manager.join_mates(entry)
    entry.async_on_unload(entry.add_update_listener(_async_reload))

    # Den almindelige indkøbsliste (hvis der er valgt en) læses nu og hver gang den ændrer sig.
    # Er det slået til, skrives menuens varer også over på den liste.
    unsubscribe = manager.async_listen_external()
    if unsubscribe is not None:
        entry.async_on_unload(unsubscribe)
    entry.async_on_unload(manager.async_stop_work)
    entry.async_on_unload(manager.async_stop_sync)
    entry.async_on_unload(manager.async_stop_lists)
    entry.async_on_unload(manager.async_stop_stores)
    entry.async_on_unload(manager.async_stop_voice)
    manager.listen_voice()
    manager.watch_stores()
    manager.schedule_sync(force=True)
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Integrationen slettes: husk valgene, så de kan hentes igen, hvis man fortryder."""
    await async_remember(hass, entry)


async def _phone(manager: MenuMateManager, action: str) -> None:
    try:
        await manager.async_notification_action(action)
    except (ServiceValidationError, PlanError) as err:
        _LOGGER.warning("Knappen på beskeden kunne ikke udføres: %s", err)
        await manager.async_send_notification(
            manager.tr("phone_action_failed"), str(err), level="now"
        )
    except Exception:
        _LOGGER.exception("Uventet fejl ved knappen på beskeden")


async def _auto_generate(manager: MenuMateManager) -> None:
    if await manager.async_auto_menu(default_start(dt_util.now().date())):
        await manager.async_auto_review()


async def _check_start(manager: MenuMateManager) -> None:
    try:
        await manager.async_check_start()
    except Exception:
        _LOGGER.exception("Beskeden om aftenens ret kunne ikke sendes")


async def _check_party(manager: MenuMateManager) -> None:
    try:
        await manager.async_check_party()
    except Exception:
        _LOGGER.exception("Lyset til aftenen med gæster kunne ikke tændes")


async def _check_expiring(manager: MenuMateManager) -> None:
    try:
        await manager.async_check_expiring()
        await manager.async_check_stock()
    except Exception:
        _LOGGER.exception("Påmindelsen om lager, der udløber, kunne ikke sendes")


async def _check_thaw(manager: MenuMateManager) -> None:
    try:
        await manager.async_check_thaw()
    except Exception:
        _LOGGER.exception("Beskeden om at tage kød op af fryseren kunne ikke sendes")


async def _smart(work: Awaitable[Any]) -> None:
    try:
        await work
    except Exception:
        _LOGGER.exception("Prisvagten eller ugens opgørelse fejlede")


async def _check_waste(manager: MenuMateManager) -> None:
    try:
        await manager.async_check_waste()
    except Exception:
        _LOGGER.exception("Madspild kunne ikke hentes")


async def _auto_consume(manager: MenuMateManager) -> None:
    try:
        await manager.async_auto_consume()
    except Exception:
        _LOGGER.exception("Lageret kunne ikke opdateres efter gårsdagens ret")
    try:
        await manager.async_archive_past()
    except Exception:
        _LOGGER.exception("Gårsdagens ret kunne ikke lægges i historikken")
    try:
        await manager.async_new_day_extras()
    except Exception:
        _LOGGER.exception("Gårsdagens opskrifter kunne ikke ryddes af vejen")


async def _async_reload(hass: HomeAssistant, entry: MenuMateConfigEntry) -> None:
    """Genindlæs, når indstillingerne ændres. Små ting som basisvarer, ønsker og kokkens navn
    gælder med det samme uden genindlæsning, så en menu, der er ved at blive lavet, ikke stoppes."""
    manager = getattr(entry, "runtime_data", None)
    if isinstance(manager, MenuMateManager):
        old, new = manager.options_snapshot, dict(entry.options)
        changed = {k for k in old.keys() | new.keys() if old.get(k) != new.get(k)}
        manager.options_snapshot = new
        if changed <= LIGHT_OPTIONS:
            manager.notify()
            return
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: MenuMateConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
