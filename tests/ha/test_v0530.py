"""0.53.0: besked, når madbudgettet er ved at være brugt."""

from datetime import datetime

import pytest
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_mock_service

PHONE = "notify.mobile_app_telefon"


@pytest.fixture
def phone(hass, setup):
    return async_mock_service(hass, "notify", "mobile_app_telefon")


async def test_besked_om_madbudgettet(hass, setup, phone, freezer):
    manager = setup.runtime_data
    freezer.move_to(datetime(2026, 12, 12, 19, 2, tzinfo=dt_util.get_default_time_zone()))
    manager._set_options(notify_target=[PHONE])
    await hass.async_block_till_done()
    manager = setup.runtime_data

    async def bought(amount):
        if amount:
            await manager.async_add_receipt(amount)
        await manager.async_check_budget()
        await hass.async_block_till_done()
        return [c.data["title"] for c in phone]

    assert await bought(700) == []  # intet budget, ingen besked
    manager._set_options(monthly_budget=1000)
    await hass.async_block_till_done()
    manager = setup.runtime_data
    assert await bought(99) == []
    near = ["Madbudgettet er snart brugt"]
    assert await bought(1) == near
    text = "Der er 200 kr. tilbage af 1000 kr. Det er ca. 10 kr. om dagen resten af måneden."
    assert phone[0].data["message"] == text
    assert await bought(100) == near  # kun én gang
    assert manager.dump()["budget_told"] == {"month": "2026-12", "level": 80}
    spent = [*near, "Madbudgettet er brugt"]
    assert await bought(150) == spent
    text = "I har brugt 50 kr. mere end budgettet på 1000 kr. Dage tilbage i måneden: 20."
    assert phone[1].data["message"] == text
    assert await bought(500) == spent
    # Et større budget begynder forfra, og det gør en ny måned også
    manager._set_options(monthly_budget=5000)
    await hass.async_block_till_done()
    manager = setup.runtime_data
    assert await bought(0) == spent and manager.budget_told["level"] == 0
    assert await bought(2450) == [*spent, *near]
    freezer.move_to(datetime(2027, 1, 3, 19, 2, tzinfo=dt_util.get_default_time_zone()))
    assert await bought(0) == [*spent, *near]
    assert manager.budget_told == {"month": "2026-12", "level": 80}
    assert await bought(4100) == [*spent, *near, *near]
