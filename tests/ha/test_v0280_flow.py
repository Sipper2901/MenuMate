"""0.28.0: fejl fundet ved at prøve skæve rækkefølger."""

from __future__ import annotations

import json

from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from ..fakes import FakeProvider
from .test_v0150 import _do, menu  # noqa: F401
from .test_v0280 import _read, _today

LIST = "todo.shopping_list"


async def test_ticked_cleared_and_then_scanned_counts_once(hass, menu, monkeypatch) -> None:  # noqa: F811
    manager = menu.runtime_data
    row = next(r for r in manager.rows() if r.item and r.item.name == "kartofler")
    await manager.async_set_done([row.key], True)
    before = manager.pantry.get("kartofler").amount
    await _do(hass, "clear_shopping_list", only_checked=True)
    lines = [{"text": "KARTOFLER 2 KG", "price": 20}]
    answers = [
        json.dumps({"store": "Andet Sted", "date": _today(), "total": 20, "items": lines}),
        json.dumps({"items": [{"n": 1, "name": "kartofler", "category": "produce"}]}),
    ]

    async def ask(prompt, attachments=None):
        return answers.pop(0)

    monkeypatch.setattr(manager, "ask_ai", ask)
    await _read(hass)
    assert manager.pantry.get("kartofler").amount == before
    assert manager.economy()["spent"] == 20


async def test_a_real_shopping_list_from_tick_to_clear(hass, setup, tmp_path) -> None:
    hass.config.config_dir = str(tmp_path)
    MockConfigEntry(domain="shopping_list", data={}).add_to_hass(hass)
    assert await async_setup_component(hass, "shopping_list", {})
    await hass.async_block_till_done()

    async def todo(service, **data):
        await hass.services.async_call("todo", service, {"entity_id": LIST, **data}, blocking=True)
        await hass.async_block_till_done(wait_background_tasks=True)

    async def items():
        found = await hass.services.async_call(
            "todo",
            "get_items",
            {"entity_id": LIST, "status": ["needs_action", "completed"]},
            blocking=True,
            return_response=True,
        )
        return {i["summary"]: i["status"] for i in found[LIST]["items"]}

    async def reload():
        await hass.config_entries.async_reload(setup.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        setup.runtime_data._provider = FakeProvider()
        return setup.runtime_data

    def shown():
        return {r.text: r.key in manager.checked for r in manager.rows()}

    await todo("add_item", item="Gammel")
    await todo("update_item", item="Gammel", status="completed")
    options = {**setup.options, "external_list": LIST, "external_write": True}
    hass.config_entries.async_update_entry(setup, options=options)
    manager = await reload()
    for name in ("Kaffe", "Ost", "Bananer"):
        await todo("add_item", item=name)
    await _do(hass, "add_shopping_item", item="Rugbrød", store="Netto")
    await manager.async_refresh_external()
    await todo("update_item", item="Kaffe", status="completed")
    await manager.async_refresh_external()
    cheese = next(r.key for r in manager.rows() if r.text == "Ost")
    await manager.async_set_done([cheese], True)
    await manager.async_refresh_external()
    assert shown() == {"Kaffe": True, "Ost": True, "Bananer": False, "Rugbrød": False}
    await manager.async_set_done([cheese], False)
    await manager.async_refresh_external()
    assert (await items())["Ost"] == "needs_action"
    manager = await reload()
    await manager.async_refresh_external()
    assert shown() == {"Kaffe": True, "Ost": False, "Bananer": False, "Rugbrød": False}
    await _do(hass, "clear_shopping_list", only_checked=True)
    await manager.async_refresh_external()
    left = await items()
    assert "Kaffe" not in left and len(left) == 4
    await _do(hass, "clear_shopping_list")
    await manager.async_refresh_external()
    # Det, der var krydset af før MenuMate, er ikke vores at slette
    assert await items() == {"Gammel": "completed"} and manager.rows() == []
