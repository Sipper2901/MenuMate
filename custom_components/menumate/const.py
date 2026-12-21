"""Konstanter for MenuMate."""

from __future__ import annotations

DOMAIN = "menumate"

CONF_PERSONS = "persons"
CONF_TOWN = "town"
CONF_RADIUS = "radius_km"
CONF_INCLUDE_ONLINE = "include_online"
CONF_USE_APP_PRICE = "use_app_price"
CONF_DINNERS = "dinners"
CONF_MAX_MINUTES = "max_minutes"
CONF_REPEAT_WEEKS = "repeat_weeks"
CONF_DISLIKE_WEEKS = "dislike_block_weeks"
CONF_DISLIKE_FOREVER = "dislike_forever"
CONF_WISHES = "wishes"
CONF_AI_ENTITY = "ai_task_entity"
CONF_STAPLES = "staples"
CONF_AUTO = "auto_generate"
CONF_AUTO_WEEKDAY = "auto_weekday"
CONF_AUTO_HOUR = "auto_hour"
CONF_POOL_FACTOR = "pool_factor"
CONF_DIETS = "diets"
CONF_SPICE = "spice"
CONF_MAX_STORES = "max_stores"
CONF_FAVORITE_STORES = "favorite_stores"
CONF_LANGUAGE = "language"  # "auto" (som Home Assistant), "da" eller "en"
CONF_ORGANIC = "organic"  # "off" | "prefer" | "only"
CONF_DETAIL = "detail"  # "normal" | "detailed"
CONF_STORE_ORDER = "store_order"  # gangrækkefølge i butikken, kommasepareret
CONF_EXTERNAL_LIST = "external_list"  # en to-do-liste, MenuMate læser og kan afkrydse
CONF_EXTERNAL_WRITE = "external_write"  # skriv også menuens varer på den liste
CONF_NOTIFY = "notify"  # besked, når den automatiske menu er klar eller fejlede
CONF_NOTIFY_TARGET = "notify_target"  # fx notify.mobile_app_telefon; tom = notifikation i HA

DEFAULT_RADIUS_KM = 5
DEFAULT_DINNERS = 7
DEFAULT_MAX_MINUTES = 45
DEFAULT_REPEAT_WEEKS = 3
DEFAULT_DISLIKE_WEEKS = 12
DEFAULT_AUTO_WEEKDAY = 6  # søndag
DEFAULT_AUTO_HOUR = 7
DEFAULT_POOL_FACTOR = 2  # sparemodus: lav dobbelt så mange retter og vælg de billigste

STORAGE_VERSION = 1
SERVICE_GENERATE = "generate_plan"
SERVICE_RATE = "rate_dish"
SERVICE_REPLACE = "replace_dish"
SERVICE_GUESTS = "set_day_guests"
SERVICE_REFRESH = "recalculate_shopping_list"
SERVICE_ADD_PANTRY = "add_pantry_item"
SERVICE_REMOVE_PANTRY = "remove_pantry_item"
SERVICE_LEFTOVERS = "set_leftovers"
SERVICE_SPICE = "set_spice"

EVENT_PLAN_READY = "menumate_plan_ready"
EVENT_PLAN_FAILED = "menumate_plan_failed"

WEEKDAYS = {
    "da": ["mandag", "tirsdag", "onsdag", "torsdag", "fredag", "lørdag", "søndag"],
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
}
