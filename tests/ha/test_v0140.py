"""0.14.0: REMA 1000's egne priser i Home Assistant."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine.rema import REMA_URL

from ..test_rema import _page, _products


def _mock(aioclient_mock: AiohttpClientMocker) -> None:
    rows = _products()
    for page in range(1, 6):
        aioclient_mock.get(REMA_URL.format(page=page), json=_page(rows, page))


async def _check(hass: HomeAssistant, items: str) -> dict:
    return await hass.services.async_call(
        DOMAIN, "check_rema_prices", {"items": items}, blocking=True, return_response=True
    )


async def test_check_action_shows_products_and_prices(
    hass: HomeAssistant, setup: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    _mock(aioclient_mock)
    result = await _check(hass, "hakket oksekød, enhjørning")
    assert result["status"] == "ok" and result["products"] > 300
    beef, unicorn = result["items"]
    assert beef["matches"][0] == {
        "name": "Hk. oksekød 8-12%",
        "size": "400 GR.",
        "price": 42.0,
        "unit_price": 105.0,
        "unit": "kg",
        "campaign": False,
    }
    assert unicorn["matches"] == []


@pytest.mark.parametrize("kwargs", [{"status": 503}, {"text": "<html>"}, {"exc": TimeoutError()}])
async def test_check_action_reports_the_error(
    hass: HomeAssistant, setup: MockConfigEntry, aioclient_mock: AiohttpClientMocker, kwargs
) -> None:
    aioclient_mock.get(REMA_URL.format(page=1), **kwargs)
    result = await _check(hass, "løg")
    assert result["status"] == "none" and result["error"].startswith("REMA 1000")


async def test_menu_uses_rema_prices_when_switched_on(
    hass: HomeAssistant, setup: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    manager = setup.runtime_data
    assert manager.shelf is None  # slået fra i testenes indstillinger
    provider = manager._provider
    hass.config_entries.async_update_entry(setup, options={**setup.options, "rema_prices": True})
    await hass.async_block_till_done()
    manager = setup.runtime_data
    manager._provider = provider
    _mock(aioclient_mock)
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    items = [i for i in manager.shopping.to_buy if (i.offer_id or "").startswith("rema-")]
    assert items and all(i.store == "REMA 1000" and i.price for i in items)
    texts = [i["price_text"] for s in manager.store_lists() for i in s["items"]]
    assert any(t.startswith("REMA-pris: ") for t in texts)
