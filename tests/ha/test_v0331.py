"""0.33.1 i Home Assistant: et skift af model ses, også når AI-opgaven er den samme."""

from __future__ import annotations

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.menumate.const import CONF_AI_ENTITY

from .test_v0150 import _do, menu  # noqa: F401


async def test_a_new_model_on_the_same_ai_task(hass, menu) -> None:  # noqa: F811
    ollama = MockConfigEntry(domain="ollama")
    ollama.add_to_hass(hass)
    devices = dr.async_get(hass)
    device = devices.async_get_or_create(
        config_entry_id=ollama.entry_id, identifiers={("ollama", "x")}, model="gemma"
    )
    entity = er.async_get(hass).async_get_or_create(
        "ai_task", "ollama", "x", config_entry=ollama, device_id=device.id
    )
    menu.runtime_data._set_options(**{CONF_AI_ENTITY: entity.entity_id})
    await hass.async_block_till_done()  # valget genindlæser MenuMate
    manager = menu.runtime_data
    await _do(hass, "generate_plan")
    source, pace = manager.tracker.source, manager.tracker.pace
    assert source.startswith(f"{entity.entity_id}|gemma") and pace
    manager.tracker.source = manager.tracker.pace = None
    await manager.async_load()
    assert (manager.tracker.source, manager.tracker.pace) == (source, pace)

    devices.async_update_device(device.id, model="qwen")
    manager.tracker.pace = 3000.0
    seen = []
    real = manager._generate

    async def watching(data, entity_id):
        seen.append(manager.progress_view())
        return await real(data, entity_id)

    manager._generate = watching
    await _do(hass, "generate_plan")
    assert seen[0]["left"] is None  # den gamle models tid vises ikke
    assert "qwen" in manager.tracker.source and manager.tracker.pace < 3000
