"""0.39.0: den automatiske menu prøver igen, til den lykkes, og siger til, når den fejler."""

from __future__ import annotations

from datetime import timedelta

import pytest
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.menumate import _auto_generate

from ..fakes import FakeProvider
from .test_v0150 import _do

PHONE = "notify.mobile_app_telefon"
SUNDAY = "2026-12-20 07:00:00+01:00"  # tilbuddene i testene gælder her


@pytest.fixture(autouse=True)
def sunday(freezer, monkeypatch):
    from ..fakes import Clock

    monkeypatch.setattr(Clock, "shift", timedelta(0))
    freezer.move_to(SUNDAY)
    return freezer


@pytest.fixture
def options(options):
    return {**options, "auto_generate": True, "fail_target": [PHONE]}


@pytest.fixture
async def phone(hass, setup):
    await hass.config.async_set_time_zone("Europe/Copenhagen")
    return async_mock_service(hass, "notify", "mobile_app_telefon")


@pytest.fixture
def ai(hass, ai_calls, setup):
    """AI'en, der kan gå ned og komme op igen."""
    good = ai_calls

    class Ai:
        asked = 0

        def down(self) -> None:
            async def crash(_call):
                self.asked += 1
                raise HomeAssistantError("unexpected EOF (status code: -1)")

            hass.services.async_register(
                "ai_task", "generate_data", crash, supports_response=SupportsResponse.ONLY
            )

        def up(self) -> None:
            import json

            from .conftest import sample_dishes

            body = json.dumps({"dishes": sample_dishes()}, ensure_ascii=False)
            async_mock_service(
                hass,
                "ai_task",
                "generate_data",
                response={"conversation_id": "x", "data": body},
                supports_response=SupportsResponse.ONLY,
            )

    assert good == []
    return Ai()


async def _wait(hass, freezer, minutes: float) -> None:
    freezer.tick(timedelta(minutes=minutes))
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_it_tries_again_until_it_works(hass, setup, phone, ai, freezer) -> None:
    manager = setup.runtime_data
    ai.down()
    await _auto_generate(manager)
    assert len(phone) == 1 and "Prøver igen kl. 07:15" in phone[0].data["message"]
    assert "unexpected EOF" in phone[0].data["message"]
    assert "Prøver igen kl. 07:15" in manager.last_error
    asked = ai.asked
    await _wait(hass, freezer, 10)
    assert ai.asked == asked  # ikke for tidligt
    for minutes in (6, 31, 61, 61):
        await _wait(hass, freezer, minutes)
        assert ai.asked > asked
        asked = ai.asked
    assert len(phone) == 1  # ikke en besked for hvert forsøg
    ai.up()
    await _wait(hass, freezer, 61)
    assert manager.dinners and manager.dinners[0].day.isoformat() == "2026-12-21"
    assert manager.retry is None and manager.last_error is None
    assert [c.data["title"] for c in phone] == ["Ugens menu kunne ikke laves", "Ugens menu er klar"]


async def test_it_goes_on_after_a_restart(hass, setup, phone, ai, freezer) -> None:
    ai.down()
    await _auto_generate(setup.runtime_data)
    assert await hass.config_entries.async_reload(setup.entry_id)
    manager = setup.runtime_data
    manager._provider = FakeProvider()
    assert manager.retry["tries"] == 1
    ai.up()
    await _wait(hass, freezer, 16)
    assert manager.dinners and manager.retry is None


async def test_a_restart_in_the_middle_is_not_a_failure(hass, setup, phone, ai, freezer) -> None:
    manager = setup.runtime_data
    manager.retry = {"start": "2026-12-21", "before": None, "tries": 0, "told": None}
    await manager.async_save()
    assert await hass.config_entries.async_reload(setup.entry_id)
    manager = setup.runtime_data
    manager._provider = FakeProvider()
    ai.up()
    await _wait(hass, freezer, 4)
    assert manager.dinners and manager.retry is None and phone == []


async def test_stop_and_own_menu_end_the_attempts(hass, setup, phone, ai, freezer) -> None:
    manager = setup.runtime_data
    ai.down()
    await _auto_generate(manager)
    await _do(hass, "stop_generation")
    assert manager.retry is None and manager.last_error is None
    asked = ai.asked
    await _wait(hass, freezer, 61)
    assert ai.asked == asked

    await _auto_generate(manager)
    ai.up()
    await _do(hass, "generate_plan")
    made = manager.generated_at
    ai.down()
    asked = ai.asked
    await _wait(hass, freezer, 61)
    assert ai.asked == asked and manager.generated_at == made and manager.retry is None


async def test_a_late_menu_stays_in_its_own_week(hass, setup, phone, ai, freezer) -> None:
    manager = setup.runtime_data
    ai.down()
    await _auto_generate(manager)
    seen = {}

    async def generate(**kwargs):
        seen.update(kwargs)

    manager.async_generate = generate
    await _wait(hass, freezer, 60 * 48)
    assert seen == {"automatic": True, "period": "rest_of_week"}


async def test_without_a_chosen_phone_it_is_shown_in_home_assistant(hass, setup, ai) -> None:
    created = async_mock_service(hass, "persistent_notification", "create")
    hass.config_entries.async_update_entry(setup, options={**setup.options, "fail_target": []})
    await hass.async_block_till_done()
    ai.down()
    await _auto_generate(setup.runtime_data)
    assert len(created) == 1
    await setup.runtime_data.async_drop_retry()
