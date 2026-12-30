"""Handlinger til allergier, fryseren, madpakker og aftener med gæster."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.helpers import config_validation as cv

from .const import (
    DAY_KEYS,
    DOMAIN,
    SERVICE_ALLERGIES,
    SERVICE_BATCH,
    SERVICE_CANCEL_PARTY,
    SERVICE_EAT_FROZEN,
    SERVICE_FREEZE,
    SERVICE_LIMIT,
    SERVICE_LUNCHES,
    SERVICE_PARTY,
    SERVICE_REMOVE_FROZEN,
    SERVICE_REMOVE_GUEST,
    SERVICE_SAVE_GUEST,
    SERVICE_THROW_OUT,
)
from .engine.allergy import MAX_NAME, MAX_PER_PERSON
from .engine.pantry import split_commas
from .engine.portions import MAX_GUESTS
from .engine.purchases import CATEGORIES
from .freezer_ha import MAX_FREEZE
from .guests_ha import MAX_CARDS, MAX_NOTE
from .spend_ha import MAX_LIMIT
from .undo_ha import regret

if TYPE_CHECKING:
    from .manager import MenuMateManager


def _names(value: object) -> list[str]:
    """ "nødder, kiwi" eller en liste."""
    rows = split_commas(value) if isinstance(value, str) else cv.ensure_list(value)
    return [cv.string(r) for r in rows]


_ITEMS = vol.All(_names, [vol.Length(max=MAX_NAME)], vol.Length(max=MAX_PER_PERSON))
_WISHES = vol.All(cv.string, vol.Length(max=300))
_COUNT = vol.All(vol.Coerce(int), vol.Range(min=0, max=MAX_GUESTS))
_DATE = vol.Schema({vol.Required("date"): cv.date})


def register(hass: HomeAssistant, manager: Callable[[HomeAssistant], MenuMateManager]) -> None:
    async def allergies(call: ServiceCall) -> None:
        await manager(hass).async_set_allergies(call.data["person"], call.data["items"])

    async def freeze(call: ServiceCall) -> None:
        await manager(hass).async_set_freeze(call.data["date"], call.data["meals"])

    async def batch(call: ServiceCall) -> None:
        await manager(hass).async_set_batch(call.data["day"], call.data["meals"])

    async def eat(call: ServiceCall) -> None:
        await manager(hass).async_eat_frozen(call.data["meal"], call.data["date"])

    async def remove(call: ServiceCall) -> None:
        await manager(hass).async_remove_frozen(call.data["meal"])

    async def throw_out(call: ServiceCall) -> None:
        await manager(hass).async_throw_out(call.data["name"])

    async def limit(call: ServiceCall) -> None:
        await manager(hass).async_set_limit(call.data["category"], call.data["amount"])

    async def lunches(call: ServiceCall) -> ServiceResponse:
        made = await manager(hass).async_make_lunches(
            call.data["dates"], call.data["people"], call.data["wishes"]
        )
        return {"lunches": made}

    async def party(call: ServiceCall) -> ServiceResponse:
        d = call.data
        return await manager(hass).async_plan_party(
            d["date"],
            adults=d["adults"],
            children=d["children"],
            wishes=d["wishes"],
            allergies=d["allergies"],
            starter=d["starter"],
            dessert=d["dessert"],
            drinks=d["drinks_per_guest"],
            at=d.get("time"),
            lights=d["lights"],
            keep_dish=d["keep_dish"],
            guests=d["guests"],
        )

    async def save_guest(call: ServiceCall) -> ServiceResponse:
        return await manager(hass).async_save_guest(dict(call.data))

    async def remove_guest(call: ServiceCall) -> None:
        await manager(hass).async_remove_guest(call.data["id"])

    async def cancel(call: ServiceCall) -> None:
        await manager(hass).async_cancel_party(call.data["date"])

    meals = vol.All(vol.Coerce(int), vol.Range(min=1, max=MAX_FREEZE))
    for name, handler, schema in (
        (
            SERVICE_ALLERGIES,
            allergies,
            vol.Schema(
                {vol.Required("person"): cv.string, vol.Optional("items", default=""): _ITEMS}
            ),
        ),
        (
            SERVICE_FREEZE,
            freeze,
            _DATE.extend(
                {
                    vol.Optional("meals", default=2): vol.All(
                        vol.Coerce(int), vol.Range(min=0, max=MAX_FREEZE)
                    )
                }
            ),
        ),
        (
            SERVICE_BATCH,
            batch,
            vol.Schema(
                {
                    vol.Required("day"): vol.In(("off", *DAY_KEYS)),
                    vol.Optional("meals", default=2): meals,
                }
            ),
        ),
        (SERVICE_EAT_FROZEN, eat, _DATE.extend({vol.Required("meal"): cv.string})),
        (SERVICE_CANCEL_PARTY, cancel, _DATE),
        (
            SERVICE_LIMIT,
            limit,
            vol.Schema(
                {
                    vol.Required("category"): vol.In(CATEGORIES),
                    vol.Required("amount"): vol.All(
                        vol.Coerce(float), vol.Range(min=0, max=MAX_LIMIT)
                    ),
                }
            ),
        ),
    ):
        hass.services.async_register(DOMAIN, name, handler, schema=schema)
    for name, handler, field in (
        (SERVICE_REMOVE_FROZEN, remove, "meal"),
        (SERVICE_THROW_OUT, throw_out, "name"),
        (SERVICE_REMOVE_GUEST, remove_guest, "id"),
    ):
        hass.services.async_register(
            DOMAIN,
            name,
            regret(manager, handler),
            schema=vol.Schema({vol.Required(field): cv.string}),
            supports_response=SupportsResponse.OPTIONAL,
        )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SAVE_GUEST,
        save_guest,
        schema=vol.Schema(
            {
                vol.Optional("id"): cv.string,
                vol.Optional("name"): cv.string,
                vol.Optional("adults"): _COUNT,
                vol.Optional("children"): _COUNT,
                vol.Optional("allergies"): _ITEMS,
                vol.Optional("avoid"): _ITEMS,
                vol.Optional("note"): vol.All(cv.string, vol.Length(max=MAX_NOTE)),
            }
        ),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_LUNCHES,
        lunches,
        schema=vol.Schema(
            {
                vol.Required("dates"): vol.All(cv.ensure_list, [cv.date], vol.Length(min=1)),
                vol.Optional("people", default=""): _names,
                vol.Optional("wishes", default=""): _WISHES,
            }
        ),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_PARTY,
        party,
        schema=_DATE.extend(
            {
                vol.Optional("adults", default=0): _COUNT,
                vol.Optional("children", default=0): _COUNT,
                vol.Optional("wishes", default=""): _WISHES,
                vol.Optional("allergies", default=""): _ITEMS,
                vol.Optional("guests", default=""): vol.All(_names, vol.Length(max=MAX_CARDS)),
                vol.Optional("starter", default=False): cv.boolean,
                vol.Optional("dessert", default=True): cv.boolean,
                vol.Optional("drinks_per_guest", default=2): vol.All(
                    vol.Coerce(int), vol.Range(min=0, max=8)
                ),
                vol.Optional("time"): cv.time,
                vol.Optional("lights", default=True): cv.boolean,
                vol.Optional("keep_dish", default=False): cv.boolean,
            }
        ),
        supports_response=SupportsResponse.OPTIONAL,
    )
