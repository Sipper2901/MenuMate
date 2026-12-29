"""MenuMate skriver menuens varer på den almindelige indkøbsliste (valgfrit)."""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.core import HomeAssistant, ServiceRegistry
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine.mirror import mirror_text
from custom_components.menumate.engine.shopping import offer_end_text

from ..fakes import FakeProvider
from .test_integration import entity_id

REGULAR = "todo.shopping_list"


async def _items(hass: HomeAssistant, entity: str = REGULAR) -> list[dict[str, Any]]:
    result = await hass.services.async_call(
        "todo", "get_items", {"entity_id": entity}, blocking=True, return_response=True
    )
    return result[entity]["items"]


async def _settle(hass: HomeAssistant, manager: Any) -> None:
    for _ in range(3):
        await hass.async_block_till_done()
        if manager._sync_task is not None:
            await manager._sync_task
    await hass.async_block_till_done()


@pytest.fixture
async def regular(hass: HomeAssistant, tmp_path) -> str:
    # Den almindelige liste gemmer i en fil i konfigurationsmappen; brug en tom mappe
    hass.config.config_dir = str(tmp_path)
    MockConfigEntry(domain="shopping_list", data={}).add_to_hass(hass)
    assert await async_setup_component(hass, "shopping_list", {})
    await hass.async_block_till_done()
    await hass.services.async_call(
        "todo", "add_item", {"entity_id": REGULAR, "item": "Toiletpapir"}, blocking=True
    )
    return REGULAR


async def _turn_on(hass: HomeAssistant, entry: MockConfigEntry, write: bool = True) -> Any:
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "external_list": REGULAR, "external_write": write}
    )
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    manager = entry.runtime_data
    manager._provider = FakeProvider()
    await _settle(hass, manager)
    return manager


async def test_menu_items_are_written_and_kept_in_step(
    hass: HomeAssistant, setup: MockConfigEntry, regular: str
) -> None:
    manager = await _turn_on(hass, setup)
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    await _settle(hass, manager)

    items = await _items(hass)
    summaries = {i["summary"] for i in items}
    menu_rows = [r for r in manager.rows() if not r.is_external]
    assert menu_rows
    for row in menu_rows:
        # Butikken og, for avisvarer, hvornår tilbuddet slutter
        ends = offer_end_text(row.item.offer_ends if row.item else None, None, "da", short=True)
        assert mirror_text(row.text, row.store, ends) in summaries
        if row.item and row.item.on_offer:
            assert "tilbud t.o.m." in mirror_text(row.text, row.store, ends)
    assert "Toiletpapir" in summaries
    # Brugerens egen vare står én gang på MenuMates lister, MenuMates egne ikke to gange
    texts = [r.text for r in manager.rows()]
    assert texts.count("Toiletpapir") == 1
    assert len(manager.rows()) == len(menu_rows) + 1

    # Flueben i appen (på den almindelige liste) kommer over i MenuMate
    first = menu_rows[0]
    uid = manager.mirror[first.key].uid
    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": REGULAR, "item": uid, "status": "completed"},
        blocking=True,
    )
    await _settle(hass, manager)
    assert first.key in manager.checked

    # Flueben i MenuMate kommer over på den almindelige liste
    second = menu_rows[1]
    await manager.async_set_done([second.key], True)
    await _settle(hass, manager)
    status = {i["uid"]: i["status"] for i in await _items(hass)}
    assert status[manager.mirror[second.key].uid] == "completed"
    assert status[uid] == "completed"

    # Slettes en vare i appen, forsvinder den også fra MenuMate og kommer ikke igen
    third = menu_rows[2]
    gone = manager.mirror[third.key].uid
    await hass.services.async_call(
        "todo", "remove_item", {"entity_id": REGULAR, "item": [gone]}, blocking=True
    )
    await _settle(hass, manager)
    assert third.key in manager.removed and third.key not in manager.mirror
    assert gone not in {i["uid"] for i in await _items(hass)}

    # En ny menu fjerner de gamle varer og skriver de nye, brugerens egen vare bliver
    old_uids = {m.uid for m in manager.mirror.values()}
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    await _settle(hass, manager)
    after = await _items(hass)
    assert "Toiletpapir" in {i["summary"] for i in after}
    assert not old_uids & {i["uid"] for i in after} - {m.uid for m in manager.mirror.values()}
    assert all(i["status"] == "needs_action" for i in after)
    assert len(after) == len(manager.mirror) + 1

    # Slås det fra igen, tager MenuMate sine varer af listen
    await _turn_on(hass, setup, write=False)
    left = await _items(hass)
    assert [i["summary"] for i in left] == ["Toiletpapir"]
    assert setup.runtime_data.mirror == {}


async def test_nothing_is_written_when_it_is_off(
    hass: HomeAssistant, setup: MockConfigEntry, regular: str
) -> None:
    manager = await _turn_on(hass, setup, write=False)
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    await _settle(hass, manager)
    assert [i["summary"] for i in await _items(hass)] == ["Toiletpapir"]
    assert manager.mirror == {}


async def test_the_setting_is_in_the_options_form(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    result = await hass.config_entries.options.async_init(setup.entry_id)
    schema = result["data_schema"].schema
    lists = next(v for k, v in schema.items() if str(k) == "lists")
    assert "external_write" in {str(k) for k in lists.schema.schema}
    assert entity_id(hass, setup, "shopping")


async def test_choosing_another_list_cleans_up_the_old_one(
    hass: HomeAssistant, setup: MockConfigEntry, regular: str
) -> None:
    manager = await _turn_on(hass, setup)
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    await _settle(hass, manager)
    rows_before = len([r for r in manager.rows() if not r.is_external])
    assert len(await _items(hass)) == rows_before + 1

    # Ingen liste valgt længere: MenuMates varer tages af den gamle, og menuen er urørt
    hass.config_entries.async_update_entry(
        setup, options={**setup.options, "external_list": "", "external_write": True}
    )
    await hass.config_entries.async_reload(setup.entry_id)
    await hass.async_block_till_done()
    manager = setup.runtime_data
    manager._provider = FakeProvider()
    await _settle(hass, manager)
    assert [i["summary"] for i in await _items(hass)] == ["Toiletpapir"]
    assert manager.mirror == {} and not manager.removed
    assert len(manager.rows()) == rows_before


async def test_lost_menumate_items_are_cleaned_up(
    hass: HomeAssistant, setup: MockConfigEntry, regular: str
) -> None:
    """Varer, MenuMate selv har skrevet, men mistet styr på (fx "3 stk tomater (føtex)" fra en
    gammel menu), fjernes fra listen i stedet for at dukke op igen med en forkert butik."""
    await hass.services.async_call(
        "todo", "add_item", {"entity_id": REGULAR, "item": "3 stk tomater (føtex)"}, blocking=True
    )
    await hass.services.async_call(
        "todo", "add_item", {"entity_id": REGULAR, "item": "tomater (føtex)"}, blocking=True
    )
    manager = await _turn_on(hass, setup)
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    await _settle(hass, manager)

    summaries = {i["summary"] for i in await _items(hass)}
    assert "3 stk tomater (føtex)" not in summaries
    # Noget, en person har skrevet (uden mængde), røres ikke
    assert "tomater (føtex)" in summaries
    assert "Toiletpapir" in summaries
    keys = [r.key for r in manager.rows()]
    assert len(keys) == len(set(keys))


async def test_a_list_that_times_out_halfway_gets_nothing_twice(
    hass: HomeAssistant, setup: MockConfigEntry, regular: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """En liste i skyen kan fejle på sin egen måde, og resten skal stadig passe sammen."""
    manager = await _turn_on(hass, setup)
    real, asked = ServiceRegistry.async_call, []

    async def shaky(self: ServiceRegistry, domain: str, service: str, *rest: Any, **more: Any):
        if (domain, service) == ("todo", "add_item"):
            asked.append(service)
            if len(asked) == 3:
                raise TimeoutError
        return await real(self, domain, service, *rest, **more)

    monkeypatch.setattr(ServiceRegistry, "async_call", shaky)
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    await _settle(hass, manager)
    await manager.async_refresh_external()
    await _settle(hass, manager)
    summaries = [i["summary"] for i in await _items(hass)]
    assert len(asked) > 3 and len(summaries) == len(set(summaries))
    assert len(summaries) == len(manager.mirror) + 1


async def test_the_list_is_cleaned_even_when_one_of_our_items_is_gone(
    hass: HomeAssistant, setup: MockConfigEntry, regular: str
) -> None:
    manager = await _turn_on(hass, setup)
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    await _settle(hass, manager)
    assert len(await _items(hass)) > 2
    key = next(iter(manager.mirror))
    manager.mirror[key].uid = "slettet i appen"  # mens Home Assistant var slukket
    await manager.async_save()
    await _turn_on(hass, setup, write=False)
    left = [i["summary"] for i in await _items(hass)]
    assert len(left) == 2 and "Toiletpapir" in left  # kun den, vi ikke længere kender
