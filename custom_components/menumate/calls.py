"""Kortets kald til MenuMates tjenester.

Home Assistant skriver en fejl i loggen, hver gang en tjeneste siger nej til brugeren, fx "Vælg en
AI først". Det er en besked og ikke en fejl, så her får kun kortet den. Ægte fejl kommer stadig i
loggen."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError

from .const import DOMAIN


@callback
def async_setup(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_call)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/call",
        vol.Required("service"): str,
        vol.Optional("data", default=dict): dict,
        vol.Optional("answer", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_call(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    try:
        response = await hass.services.async_call(
            DOMAIN,
            msg["service"],
            msg["data"],
            blocking=True,
            context=connection.context(msg),
            return_response=msg["answer"],
        )
    except ServiceValidationError as err:
        connection.send_error(msg["id"], websocket_api.ERR_SERVICE_VALIDATION_ERROR, str(err))
    else:
        connection.send_result(msg["id"], {"response": response})
