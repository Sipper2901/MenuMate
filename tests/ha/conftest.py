"""Opsætning til tests af selve Home Assistant-integrationen."""

from __future__ import annotations

import json
from collections.abc import Generator
from datetime import date
from typing import Any

import pytest
from homeassistant.core import HomeAssistant, SupportsResponse
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.menumate.const import DOMAIN

from ..fakes import Clock, FakeProvider, dish_json


@pytest.fixture(autouse=True)
def _enable_custom_integrations(enable_custom_integrations: None) -> Generator[None]:
    yield


def sample_dishes() -> list[dict[str, Any]]:
    return [
        dish_json(
            "Frikadeller med kartofler",
            ingredients=[
                {"name": "hakket svinekød", "amount": 500, "unit": "g"},
                {"name": "kartofler", "amount": 800, "unit": "g"},
                {"name": "løg", "amount": 2, "unit": "stk"},
            ],
        ),
        dish_json("Kyllingegryde", 40),
        dish_json("Kartoffelsuppe", 25),
        dish_json("Pasta med tomatsauce", 20),
    ]


@pytest.fixture(autouse=True)
def _offers_are_valid_today(monkeypatch: pytest.MonkeyPatch) -> None:
    """De optagede tilbud gælder 20.12.2026. Uden flytningen fejler testene, når de udløber."""
    monkeypatch.setattr(Clock, "shift", date.today() - date(2026, 12, 20))


@pytest.fixture
def options() -> dict[str, Any]:
    today = date.today().isoformat()
    return {
        "persons": [
            {"id": "p1", "name": "Simon", "sex": "male", "age": 35, "age_as_of": today},
            {"id": "p2", "name": "Simone", "sex": "female", "age": 33, "age_as_of": today},
            {"id": "p3", "name": "Emil", "sex": "male", "age": 7, "age_as_of": today},
        ],
        "town": "",
        "radius_km": 5.0,
        "dinners": 3,
        "pool_factor": 1,
        "auto_generate": False,
        "language": "da",
        "skip_dates": "",  # ellers fejler testene op til jul, når juleaften springes over
        "change_notice": False,  # venter et minut i baggrunden; se test_v0230
        "rema_prices": False,  # testene må ikke kontakte REMA; se test_v0140
    }


@pytest.fixture
def entry(hass: HomeAssistant, options: dict[str, Any]) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="MenuMate", data={}, options=options)
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
def ai_calls(hass: HomeAssistant) -> list:
    """Falsk AI-opgave, der svarer med nogle retter."""
    body = json.dumps({"dishes": sample_dishes()}, ensure_ascii=False)
    return async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"conversation_id": "test", "data": body},
        supports_response=SupportsResponse.ONLY,
    )


@pytest.fixture
async def setup(hass: HomeAssistant, entry: MockConfigEntry, ai_calls: list) -> MockConfigEntry:
    hass.config.latitude = 55.3959
    hass.config.longitude = 10.3883
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    entry.runtime_data._provider = FakeProvider()
    return entry
