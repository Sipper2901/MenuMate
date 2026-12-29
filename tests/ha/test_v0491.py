"""0.49.1: et nej til brugeren er ikke en fejl i loggen."""

from __future__ import annotations

from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.setup import async_setup_component

from .test_v0150 import menu  # noqa: F401


async def test_a_no_to_the_user_is_not_logged(hass, hass_ws_client, menu, caplog):  # noqa: F811
    assert await async_setup_component(hass, "websocket_api", {})
    seen = []

    async def handler(call):
        seen.append(call)
        if call.data.get("say") == "no":
            raise ServiceValidationError("Vælg en AI først")
        if call.data.get("say") == "broken":
            raise HomeAssistantError("Billedet kunne ikke gemmes")
        return {"ok": 1} if call.return_response else None

    hass.services.async_register(
        "menumate", "prove", handler, supports_response=SupportsResponse.OPTIONAL
    )
    client = await hass_ws_client(hass)

    async def ask(**more):
        await client.send_json_auto_id({"type": "menumate/call", "service": "prove", **more})
        return await client.receive_json()

    assert (await ask(answer=True))["result"] == {"response": {"ok": 1}}
    assert (await ask())["result"] == {"response": None}
    assert seen[0].context.user_id  # den, der trykker, er stadig den, der gør det

    caplog.clear()
    no = await ask(data={"say": "no"})
    assert no["error"]["message"] == "Vælg en AI først" and "Vælg en AI" not in caplog.text
    broken = await ask(data={"say": "broken"})
    assert broken["error"]["message"] == "Billedet kunne ikke gemmes"
    assert "Billedet kunne ikke gemmes" in caplog.text
