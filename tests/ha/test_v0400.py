"""0.40.0: tjek af AI'en, en valgfri reserve-AI og en fejlrapport uden noget privat."""

from __future__ import annotations

import json

import aiohttp
import pytest
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.menumate.const import CONF_AI_ENTITY, CONF_AI_SPARE
from custom_components.menumate.diagnostics import async_get_config_entry_diagnostics

from ..fakes import FakeProvider
from .conftest import sample_dishes
from .test_v0150 import _do

URL = "http://10.0.0.5:11434"
PING = f"{URL}/api/version"
SPARE = "ai_task.reserve"


@pytest.fixture
def asked(hass, setup):
    """Hvem blev spurgt? ``bad`` er dem, der går ned midt i svaret."""
    seen: list[str] = []
    bad: set[str] = set()

    async def answer(call):
        entity = call.data.get("entity_id")
        seen.append(entity)
        if entity in bad:
            raise HomeAssistantError("unexpected EOF")
        return {"conversation_id": "x", "data": json.dumps({"dishes": sample_dishes()})}

    hass.services.async_register(
        "ai_task", "generate_data", answer, supports_response=SupportsResponse.ONLY
    )
    return seen, bad


@pytest.fixture
def ollama(hass, setup) -> str:
    entry = MockConfigEntry(domain="ollama", data={"url": URL})
    entry.add_to_hass(hass)
    known = er.async_get(hass).async_get_or_create("ai_task", "ollama", "x", config_entry=entry)
    hass.states.async_set(known.entity_id, "unknown", {"friendly_name": "Ollama"})
    return known.entity_id


async def _choose(hass, setup, main: str, spare: str = ""):
    hass.config_entries.async_update_entry(
        setup, options={**setup.options, CONF_AI_ENTITY: main, CONF_AI_SPARE: spare}
    )
    await hass.async_block_till_done()
    setup.runtime_data._provider = FakeProvider()
    return setup.runtime_data


async def test_a_dead_server_is_noticed_at_once(hass, setup, asked, ollama, aioclient_mock):
    manager = await _choose(hass, setup, ollama)
    aioclient_mock.get(PING, exc=aiohttp.ClientError())
    with pytest.raises(ServiceValidationError, match="Ollama svarer ikke"):
        await _do(hass, "generate_plan")
    assert asked[0] == [] and manager.dinners == []


async def test_it_works_without_a_spare(hass, setup, asked, ollama, aioclient_mock):
    manager = await _choose(hass, setup, ollama)
    aioclient_mock.get(PING, json={"version": "0.9"})
    await _do(hass, "generate_plan")
    assert manager.dinners and set(asked[0]) == {ollama}
    assert not any("reserve" in n for n in manager.notes)


async def test_the_spare_takes_over_for_a_dead_server(hass, setup, asked, ollama, aioclient_mock):
    manager = await _choose(hass, setup, ollama, SPARE)
    aioclient_mock.get(PING, exc=TimeoutError())
    await _do(hass, "generate_plan")
    assert manager.dinners and set(asked[0]) == {SPARE}
    assert any("reserve-AI" in n for n in manager.notes)
    # Næste gang prøves den almindelige først igen
    aioclient_mock.clear_requests()
    aioclient_mock.get(PING, json={"version": "0.9"})
    asked[0].clear()
    await _do(hass, "generate_plan")
    assert set(asked[0]) == {ollama}
    assert not any("reserve-AI" in n for n in manager.notes)


async def test_the_spare_takes_over_after_a_crash(hass, setup, asked, ollama, aioclient_mock):
    manager = await _choose(hass, setup, ollama, SPARE)
    aioclient_mock.get(PING, json={"version": "0.9"})
    asked[1].add(ollama)
    await _do(hass, "generate_plan")
    assert manager.dinners and asked[0][:2] == [ollama, SPARE]
    assert asked[0].count(ollama) == 1  # resten af menuen spørger kun reserven


async def test_both_down_is_a_clear_message(hass, setup, asked, ollama, aioclient_mock):
    await _choose(hass, setup, ollama, SPARE)
    hass.states.async_set(SPARE, "unavailable")
    aioclient_mock.get(PING, status=502)
    with pytest.raises(ServiceValidationError, match="svarer ikke"):
        await _do(hass, "generate_plan")
    assert asked[0] == []


async def test_the_spare_is_not_picked_as_the_usual(hass, setup, asked, ollama, aioclient_mock):
    """Kun Ollama og reserven findes, og ingen er valgt som den almindelige."""
    hass.states.async_set(SPARE, "unknown")
    manager = await _choose(hass, setup, "", SPARE)
    assert manager._ai_entity() == ollama


async def test_the_report_has_nothing_private(hass, setup, asked, ollama, aioclient_mock):
    aioclient_mock.get(PING, exc=aiohttp.ClientError())
    manager = await _choose(hass, setup, ollama)
    secrets = {
        "salling_key": "hemmelig-nøgle",
        "town": "8260 Viby",
        "wishes": "Emil kan ikke lide løg",
        "monthly_budget": 4321,
        "notify_target": ["notify.mobile_app_simons_telefon"],
        "rema_accounts": [
            {"id": "a", "name": "Mor", "email": "mor@example.com", "password": "kodeord1"}
        ],
    }
    manager._set_options(**secrets)
    await hass.async_block_till_done()
    manager = setup.runtime_data
    manager.last_error = f"Simon: {URL} svarede ikke, mor@example.com"
    report = await async_get_config_entry_diagnostics(hass, setup)
    text = json.dumps(report, ensure_ascii=False)
    for private in ("hemmelig", "Viby", "Emil", "løg", "4321", "simons_telefon", "Simon"):
        assert private not in text
    for private in ("mor@example.com", "kodeord1", "10.0.0.5", '"Mor"'):
        assert private not in text
    assert report["ai"]["answers"] is False
    assert report["options"]["dinners"] == 3
    assert report["options"][CONF_AI_ENTITY] == ollama
    assert "svarede ikke" in report["menu"]["last_error"]
