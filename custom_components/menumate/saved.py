"""Husk indstillingerne, når integrationen slettes, så de kan hentes igen ved en ny opsætning.

En opdatering rører aldrig indstillingerne. Men sletter man MenuMate og sætter den op igen, giver
Home Assistant den et nyt id, og så ville lager, menuer, økonomi og valg være væk."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import CONF_REMA_ACCOUNTS, CONF_SALLING_KEY, DOMAIN, STORAGE_VERSION

_LOGGER = logging.getLogger(__name__)
SECRETS = (CONF_REMA_ACCOUNTS, CONF_SALLING_KEY)  # adgangskoder og nøgler gemmes ikke
FROM = "restored_from"


def _store(hass: HomeAssistant, name: str) -> Store[dict[str, Any]]:
    return Store(hass, STORAGE_VERSION, f"{DOMAIN}.{name}")


async def async_remember(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Kaldes, når integrationen slettes."""
    await _store(hass, "saved_settings").async_save(
        {
            "entry_id": entry.entry_id,
            "saved_at": dt_util.now().date().isoformat(),
            "options": {k: v for k, v in entry.options.items() if k not in SECRETS},
        }
    )
    for name in ("rema", "salling"):  # priser, der kan hentes igen
        await _store(hass, f"{entry.entry_id}.{name}").async_remove()


async def async_saved(hass: HomeAssistant) -> dict[str, Any] | None:
    try:
        data = await _store(hass, "saved_settings").async_load()
    except Exception:  # en ødelagt fil må ikke stoppe en ny opsætning
        _LOGGER.exception("De gemte indstillinger kunne ikke læses")
        return None
    if not data or not data.get("options") or not data["options"].get("persons"):
        return None
    return data


async def async_restore_data(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Flyt lager, menuer og økonomi fra den gamle opsætning over til den nye. Kun én gang."""
    old = entry.data.get(FROM)
    if not old:
        return
    new_store, old_store = _store(hass, entry.entry_id), _store(hass, str(old))
    if await new_store.async_load() is None and (data := await old_store.async_load()):
        await new_store.async_save(data)
        await old_store.async_remove()
