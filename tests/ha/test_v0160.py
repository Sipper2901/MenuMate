"""0.16.0: Salling-nøglen, priser i baggrunden og madspild i Home Assistant."""

from __future__ import annotations

import logging
import re
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine import salling as engine

from ..fakes import StoreProvider
from ..test_salling import FEED, _waste

KEY = "hemmelig-noegle-123"
API = "https://api.sallinggroup.com"
FEED_FILE = "https://files.example.com/feed.json"


def _provider() -> StoreProvider:
    return StoreProvider({"n1": {"broccoli": 8}}, {"n1": ("Netto", 55.397, 10.391)})


def _mock(aioclient_mock: AiohttpClientMocker) -> None:
    aioclient_mock.get(
        re.compile(rf"{API}/v2/stores.*"),
        json=[{"id": "s1", "name": "Netto Storegade", "address": {"street": "Storegade 1"}}],
    )
    aioclient_mock.get(
        re.compile(rf"{API}/v1/recommendations/.*"), status=307, headers={"Location": FEED_FILE}
    )
    extra = [("150", "HAKKET SVINEKØD 8-12%", 500, "G", 33.0), ("151", "LØG", 1, "KG", 9.0)]
    aioclient_mock.get(
        FEED_FILE,
        json=[
            {"gtins": [e], "description": n, "contents": c, "contentsUnit": u}
            for e, n, c, u, _ in [*FEED, *extra]
        ],
    )
    for ean, _, size, unit, price in [*FEED, *extra]:
        aioclient_mock.get(
            re.compile(rf"{API}/v2/products/{ean}\?.*"),
            json={"instore": {"price": price, "contents": size, "contentsUnit": unit}},
        )
    aioclient_mock.get(
        re.compile(rf"{API}/v1/food-waste/.*"),
        json={"clearances": [_waste("HAKKET SVINEKØD 8-12%", 15, 33, ean="150")]},
    )


@pytest.fixture
async def salling(
    hass: HomeAssistant,
    setup: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    monkeypatch: pytest.MonkeyPatch,
) -> MockConfigEntry:
    monkeypatch.setattr(engine, "CALL_SPACING", 0)
    monkeypatch.setattr(engine, "WASTE_SPACING", 0)
    _mock(aioclient_mock)
    hass.config_entries.async_update_entry(setup, options={**setup.options, "salling_key": KEY})
    await hass.async_block_till_done()
    setup.runtime_data._provider = StoreProvider(
        {"n1": {"broccoli": 8}}, {"n1": ("Netto", 55.397, 10.391)}
    )
    return setup


def _attrs(hass: HomeAssistant, key: str) -> dict[str, Any]:
    return next(s.attributes for s in hass.states.async_all("sensor") if key in s.attributes)


async def _generate(hass: HomeAssistant) -> None:
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_without_a_key_nothing_happens(hass, setup, aioclient_mock) -> None:
    await _generate(hass)
    assert aioclient_mock.call_count == 0
    assert _attrs(hass, "food_waste")["food_waste"] == []
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "check_salling_prices", {}, blocking=True, return_response=True
        )


async def test_prices_are_fetched_in_the_background_and_the_list_updated(
    hass, salling, aioclient_mock
) -> None:
    manager = salling.runtime_data
    await _generate(hass)
    assert not manager.salling.queue and manager.salling._prices
    pork = next(i for i in manager.shopping.to_buy if i.name == "hakket svinekød")
    assert pork.offer_id == "salling-150" and pork.price == pork.packages * 33
    assert pork.store == "Netto"
    # Er I begyndt at handle, ændrer listen sig ikke af sig selv
    manager.checked.add("noget")
    manager.list_stale = False
    manager.salling._prices.clear()
    manager.salling.queue["150|s1"] = None
    manager.start_salling_fill()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert manager.list_stale and manager.salling._prices


async def test_key_goes_only_to_salling_and_never_shows(
    hass, salling, aioclient_mock, caplog
) -> None:
    caplog.set_level(logging.DEBUG)
    result = await hass.services.async_call(
        DOMAIN,
        "check_salling_prices",
        {"items": "hakket oksekød"},
        blocking=True,
        return_response=True,
    )
    assert result["status"] == "ok" and result["errors"] == {}
    assert result["stores"][0]["name"] == "Netto Storegade"
    assert result["items"][0]["matches"][0]["price"] == 41.0
    assert result["food_waste"] >= 1
    await _generate(hass)
    for _method, url, _data, headers in aioclient_mock.mock_calls:
        sent = KEY in str(headers)
        assert sent == str(url).startswith(API), url
    assert KEY not in str(result) and KEY not in caplog.text
    for state in hass.states.async_all():
        assert KEY not in str(state.as_dict())


async def test_bad_key_is_explained(hass, setup, aioclient_mock) -> None:
    aioclient_mock.get(re.compile(rf"{API}/.*"), status=401)
    hass.config_entries.async_update_entry(setup, options={**setup.options, "salling_key": KEY})
    await hass.async_block_till_done()
    setup.runtime_data._provider = StoreProvider(
        {"n1": {"broccoli": 8}}, {"n1": ("Netto", 55.397, 10.391)}
    )
    result = await hass.services.async_call(
        DOMAIN, "check_salling_prices", {}, blocking=True, return_response=True
    )
    assert result["status"] == "key" and result["errors"] == {"Stores": "key"}
    await _generate(hass)  # menuen laves alligevel
    assert setup.runtime_data.dinners
    assert any("ikke adgang til Stores" in n for n in _attrs(hass, "preferences")["notes"])


async def test_waste_also_for_chains_that_are_not_favourites(hass, salling) -> None:
    hass.config_entries.async_update_entry(
        salling, options={**salling.options, "favorite_stores": ["REMA 1000"]}
    )
    await hass.async_block_till_done()
    manager = salling.runtime_data
    manager._provider = _provider()
    await manager.async_check_waste()
    assert [w["store"] for w in _attrs(hass, "food_waste")["food_waste"]] == ["Netto Storegade"]


async def test_waste_is_shown_and_told_once_a_day(hass, salling) -> None:
    manager = salling.runtime_data
    sent = async_mock_service(hass, "persistent_notification", "create")
    await hass.services.async_call(
        DOMAIN, "check_salling_prices", {}, blocking=True, return_response=True
    )
    await hass.services.async_call(
        DOMAIN, "add_shopping_item", {"item": "500 g hakket svinekød"}, blocking=True
    )
    items = [i for s in _attrs(hass, "food_waste")["lists"] for i in s["items"]]
    assert any(i["waste"].startswith("Netto Storegade: Hakket svinekød 8-12% 15") for i in items)
    assert _attrs(hass, "food_waste")["food_waste"][0]["items"][0]["percent"] == 55
    assert await manager.async_check_waste() == [] and sent == []  # kun vis

    hass.config_entries.async_update_entry(
        salling, options={**salling.options, "food_waste": "notify"}
    )
    await hass.async_block_till_done()
    manager = salling.runtime_data
    manager._provider = _provider()
    assert len(await manager.async_check_waste()) == 1
    assert "Netto Storegade: Hakket svinekød" in sent[0].data["message"]
    assert await manager.async_check_waste() == [] and len(sent) == 1

    hass.config_entries.async_update_entry(
        salling, options={**salling.options, "food_waste": "off"}
    )
    await hass.async_block_till_done()
    assert _attrs(hass, "food_waste")["food_waste"] == []


async def test_stores_can_be_chosen_in_the_settings(hass, salling) -> None:
    await hass.services.async_call(
        DOMAIN, "check_salling_prices", {}, blocking=True, return_response=True
    )
    flow = await hass.config_entries.options.async_init(salling.entry_id)
    shop = next(v for k, v in flow["data_schema"].schema.items() if k == "shop")
    field = next(v for k, v in shop.schema.schema.items() if k == "salling_stores")
    assert {"value": "s1", "label": "Netto Storegade, Storegade 1"} in field.config["options"]
