"""MenuMate: ugentlig madplan og indkøbsliste med de billigste tilbud."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import (
    CONF_AUTO,
    CONF_AUTO_HOUR,
    CONF_AUTO_WEEKDAY,
    CONF_SPICE,
    DEFAULT_AUTO_HOUR,
    DEFAULT_AUTO_WEEKDAY,
    DOMAIN,
    SERVICE_ADD_PANTRY,
    SERVICE_GENERATE,
    SERVICE_GUESTS,
    SERVICE_LEFTOVERS,
    SERVICE_RATE,
    SERVICE_REFRESH,
    SERVICE_REMOVE_PANTRY,
    SERVICE_REPLACE,
    SERVICE_SPICE,
)
from .engine.diet import Diet, Spice
from .engine.i18n import msg
from .engine.models import Verdict
from .engine.pantry import PantryItem
from .engine.service import PlanError
from .engine.stores import MAX_FAVORITES
from .manager import MenuMateManager

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.BUTTON, Platform.CALENDAR, Platform.SENSOR, Platform.TODO]

type MenuMateConfigEntry = ConfigEntry[MenuMateManager]

GENERATE_SCHEMA = vol.Schema(
    {
        vol.Optional("dinners"): vol.All(vol.Coerce(int), vol.Range(min=1, max=14)),
        vol.Optional("max_minutes"): vol.All(vol.Coerce(int), vol.Range(min=5, max=240)),
        vol.Optional("wishes"): cv.string,
        vol.Optional("start_date"): cv.date,
        vol.Optional("diets"): vol.All(cv.ensure_list, [vol.In([d.value for d in Diet])]),
        vol.Optional("spice"): vol.In([s.value for s in Spice]),
        vol.Optional("saving"): cv.boolean,
        vol.Optional("max_stores"): vol.All(vol.Coerce(int), vol.Range(min=0, max=9)),
        vol.Optional("favorite_stores"): vol.All(
            cv.ensure_list, [cv.string], vol.Length(max=MAX_FAVORITES)
        ),
    }
)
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
        vol.Optional("amount"): vol.All(vol.Coerce(float), vol.Range(min=0)),
        vol.Optional("unit"): cv.string,
        vol.Optional("use_first", default=True): cv.boolean,
        vol.Optional("expires"): cv.date,
    }
)
REMOVE_PANTRY_SCHEMA = vol.Schema({vol.Required("name"): cv.string})
SPICE_SCHEMA = vol.Schema({vol.Required("spice"): vol.In([s.value for s in Spice])})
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

        await http.async_register_static_paths([StaticPathConfig(CARD_URL, str(CARD_FILE), False)])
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


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    async def generate(call: ServiceCall) -> None:
        await _manager(hass).async_generate(
            dinners=call.data.get("dinners"),
            max_minutes=call.data.get("max_minutes"),
            wishes=call.data.get("wishes"),
            start=call.data.get("start_date"),
            diets=call.data.get("diets"),
            spice=call.data.get("spice"),
            saving=call.data.get("saving"),
            max_stores=call.data.get("max_stores"),
            favorite_stores=call.data.get("favorite_stores"),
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
            )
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
    hass.services.async_register(
        DOMAIN, SERVICE_REMOVE_PANTRY, remove_pantry, schema=REMOVE_PANTRY_SCHEMA
    )
    hass.services.async_register(DOMAIN, SERVICE_LEFTOVERS, leftovers, schema=LEFTOVERS_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_SPICE, set_spice, schema=SPICE_SCHEMA)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: MenuMateConfigEntry) -> bool:
    manager = MenuMateManager(hass, entry)
    await manager.async_load()
    entry.runtime_data = manager

    if entry.options.get(CONF_AUTO, True):
        weekday = int(entry.options.get(CONF_AUTO_WEEKDAY, DEFAULT_AUTO_WEEKDAY))
        hour = int(entry.options.get(CONF_AUTO_HOUR, DEFAULT_AUTO_HOUR))

        @callback
        def _scheduled(now: datetime) -> None:
            if now.weekday() != weekday:
                return
            hass.async_create_task(_auto_generate(manager), name="menumate auto generate")

        entry.async_on_unload(
            async_track_time_change(hass, _scheduled, hour=hour, minute=0, second=0)
        )

    @callback
    def _new_day(now: datetime) -> None:
        # "Dagens ret" og bedømmelser følger datoen, så sensorerne skal opdateres ved midnat.
        manager.notify()

    entry.async_on_unload(async_track_time_change(hass, _new_day, hour=0, minute=0, second=1))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))

    # Den almindelige indkøbsliste (hvis der er valgt en) læses nu og hver gang den ændrer sig.
    # Er det slået til, skrives menuens varer også over på den liste.
    unsubscribe = manager.async_listen_external()
    if unsubscribe is not None:
        entry.async_on_unload(unsubscribe)
    entry.async_on_unload(manager.async_stop_sync)
    manager.schedule_sync(force=True)
    return True


async def _auto_generate(manager: MenuMateManager) -> None:
    try:
        await manager.async_generate(automatic=True)
    except (ServiceValidationError, PlanError) as err:
        _LOGGER.warning("Den automatiske menu kunne ikke laves: %s", err)
    except Exception:
        _LOGGER.exception("Uventet fejl, da den automatiske menu skulle laves")


async def _async_reload(hass: HomeAssistant, entry: MenuMateConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: MenuMateConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
