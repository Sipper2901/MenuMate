"""0.27.0 i Home Assistant: skriv en vare, og MenuMate vælger butikken."""

from __future__ import annotations

import asyncio
import json

import pytest
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.menumate import list_ha
from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine.mirror import ListItem

from ..fakes import CHAINS, StoreProvider
from .test_v0150 import _do

IDS = list(CHAINS)[:2]
MAIN, OTHER = (CHAINS[i][0] for i in IDS)


async def _favorites(hass, entry, stores) -> None:
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "favorite_stores": stores}
    )
    await hass.async_block_till_done()


@pytest.fixture
async def manager(hass, setup, monkeypatch):
    monkeypatch.setattr(list_ha, "PRICE_DELAY", 0)
    await _favorites(hass, setup, [MAIN, OTHER])
    manager = setup.runtime_data
    manager.main_store = MAIN
    manager._provider = StoreProvider({IDS[0]: {"løg": 9}, IDS[1]: {"kartofler": 9}})
    return manager


def _stores(manager) -> dict[str, str]:
    return {r.text: r.store for r in manager.rows()}


async def _settle(manager) -> None:
    for _ in range(4):
        for task in (manager._own_task, manager._spell_task):
            if task is not None:
                await task


async def test_items_find_their_own_store(hass, manager) -> None:
    await _do(hass, "add_shopping_item", item="kartofler", store="")
    await _do(hass, "add_shopping_item", item="løg")
    await _do(hass, "add_shopping_item", item=f"kaffe ({OTHER})")
    await _do(hass, "add_shopping_item", item="2 kg kartofler", store=MAIN)
    manager._set_external_items([ListItem("u1", "kartofler", False)])
    await _settle(manager)
    # De venter, til man siger, at det er alt
    assert _stores(manager)["kartofler"] == _stores(manager)["løg"] == ""
    waiting = next(x for x in manager.store_lists() if x["pending"])
    assert {i["text"] for i in waiting["items"]} == {"kartofler", "løg"}
    assert all(i["price"] is None and i["guess"] > 0 for i in waiting["items"])
    assert "" not in manager.store_names()
    answer = await hass.services.async_call(
        DOMAIN, "place_own_items", {}, blocking=True, return_response=True
    )
    assert answer == {"stores": {OTHER: 2, MAIN: 1}}
    assert _stores(manager) == {
        "kartofler": OTHER,
        "løg": MAIN,
        "kaffe": OTHER,
        "2 kg kartofler": MAIN,
    }
    # Overlever en genstart, og der slås ikke op igen
    await manager.async_load()
    assert _stores(manager)["kartofler"] == OTHER and manager._own_missing() == []
    # En ny vare venter igen, også én, der har været på listen før
    manager.remove_manual("manual:løg")
    manager.add_manual("løg")
    assert _stores(manager)["løg"] == "" and _stores(manager)["kartofler"] == OTHER


async def test_nothing_to_share_out(hass, manager) -> None:
    with pytest.raises(ServiceValidationError):
        await _do(hass, "place_own_items")


async def test_spelling_is_fixed_once_and_the_text_stays(hass, manager) -> None:
    calls = async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"conversation_id": "t", "data": json.dumps({"kartxfflr": "kartofler"})},
        supports_response=SupportsResponse.ONLY,
    )
    await _do(hass, "add_shopping_item", item="kartxfflr")
    await _do(hass, "place_own_items")
    await _settle(manager)
    assert _stores(manager) == {"kartxfflr": OTHER} and len(calls) == 1
    row = next(i for x in manager.store_lists() for i in x["items"])
    assert row["wrote"] == "kartxfflr" and row["text"] == "1 × 1 kg kartofler" and row["price"] > 0
    await manager.async_find_own_prices(force=True)
    await _settle(manager)
    assert _stores(manager) == {"kartxfflr": OTHER} and len(calls) == 1


async def test_without_an_ai_the_item_stays_in_the_main_store(hass, manager) -> None:
    async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        supports_response=SupportsResponse.ONLY,
        raise_exception=HomeAssistantError("væk"),
    )
    await _do(hass, "add_shopping_item", item="kartxfflr")
    await _do(hass, "place_own_items")
    await _settle(manager)
    assert _stores(manager) == {"kartxfflr": MAIN}


async def test_a_slow_ai_finds_the_store_later(hass, manager, monkeypatch) -> None:
    monkeypatch.setattr(list_ha, "SPELL_WAIT", 0)
    release = asyncio.Event()

    async def slow(prompt):
        await release.wait()
        return json.dumps({"kartxfflr": "kartofler"})

    monkeypatch.setattr(manager, "ask_ai", slow)
    await _do(hass, "add_shopping_item", item="kartxfflr")
    await _do(hass, "place_own_items")
    assert _stores(manager) == {"kartxfflr": MAIN}
    await _do(hass, "add_shopping_item", item="løg")  # skrevet bagefter: ikke bekræftet
    release.set()
    await _settle(manager)
    assert _stores(manager) == {"kartxfflr": OTHER, "løg": ""}


async def test_own_items_on_the_other_list_are_renamed_and_never_deleted(
    hass, manager, monkeypatch
) -> None:
    items = {"u1": ["kartofler", "needs_action"], "u2": ["batterier", "needs_action"]}
    writes = []

    async def read(call):
        rows = [{"uid": u, "summary": s, "status": x} for u, (s, x) in items.items()]
        return {"todo.min": {"items": rows}}

    async def update(call):
        writes.append(dict(call.data))
        items[call.data["item"]][0] = call.data.get("rename", items[call.data["item"]][0])

    async def remove(call):
        for uid in call.data["item"]:
            items.pop(uid)

    hass.services.async_register("todo", "get_items", read, supports_response=SupportsResponse.ONLY)
    hass.services.async_register("todo", "update_item", update)
    hass.services.async_register("todo", "remove_item", remove)
    monkeypatch.setattr(type(manager), "external_entity", "todo.min")
    monkeypatch.setattr(manager, "schedule_sync", lambda **_: None)
    monkeypatch.setattr(type(manager), "writes_external", True)
    await manager.async_refresh_external()
    await manager.async_find_own_prices()
    await manager.async_refresh_external()
    assert items["u1"][0] == "kartofler" and writes == []  # venter: teksten er jeres egen
    await manager.async_place_items()
    await manager.async_refresh_external()
    assert items["u1"][0].startswith(f"1 × 1 kg kartofler ({OTHER}, ")
    assert items["u2"][0] == "batterier"
    # Næste gang er der intet at rette, heller ikke efter en genstart, og varen bliver stående
    await manager.async_load()
    before = len(writes)
    await manager.async_refresh_external()
    assert len(writes) == before and set(items) == {"u1", "u2"}
    assert _stores(manager) == {"kartofler": OTHER, "batterier": MAIN}
    # Retter man selv teksten, er det den, der gælder
    items["u1"][0] = "løg"
    await manager.async_refresh_external()
    assert _stores(manager)["løg"] == "" and "kartofler" not in manager.placed
