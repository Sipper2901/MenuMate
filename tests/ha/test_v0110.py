"""0.11.0 i Home Assistant: historik, hvor længe den gemmes, kalender og nulstil."""

from datetime import timedelta

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine.archive import ArchivedDinner

from .test_integration import today
from .test_new_features import make_menu


async def get_history(hass: HomeAssistant, **data) -> dict:
    return await hass.services.async_call(
        DOMAIN, "get_history", data, blocking=True, return_response=True
    )


async def test_history_shows_the_menu_archive_and_old_names(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    now = today(hass)
    manager.archive.record(
        ArchivedDinner(now - timedelta(days=3), "Gammel lasagne", status="cooked", meal_cost=90.0)
    )
    manager.history.record_served("Meget gammel suppe", now - timedelta(days=5))
    await hass.services.async_call(
        DOMAIN, "rate_dish", {"dish": "Gammel lasagne", "verdict": "hit"}, blocking=True
    )

    result = await get_history(
        hass, start_date=now - timedelta(days=6), end_date=now + timedelta(days=6)
    )
    by_dish = {d["dish"]: d for d in result["days"]}
    assert by_dish["Gammel lasagne"]["source"] == "archive"
    assert by_dish["Gammel lasagne"]["verdict"] == "hit"
    assert by_dish["Gammel lasagne"]["meal_cost"] == 90.0
    assert by_dish["Meget gammel suppe"]["source"] == "names"
    first = manager.dinners[0]
    assert by_dish[first.dish.name]["source"] == "menu"
    assert by_dish[first.dish.name]["ingredients"]
    assert result["keep_days"] == 365
    assert [d["day"] for d in result["days"]] == sorted(d["day"] for d in result["days"])

    with pytest.raises(ServiceValidationError):
        await get_history(hass, start_date=now, end_date=now - timedelta(days=1))
    with pytest.raises(ServiceValidationError):
        await get_history(hass, start_date=now - timedelta(days=500), end_date=now)


async def test_past_days_are_archived_and_a_new_menu_keeps_them(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    first = manager.dinners[0]
    await manager.async_mark_cooked(first.day)
    # En ny menu erstatter den gamle: den lavede ret kommer i historikken
    await make_menu(hass)
    kept = manager.archive.get(first.day)
    assert kept is not None and kept.dish == first.dish.name and kept.status == "cooked"
    assert kept.meal_cost is not None and kept.ingredients and kept.steps

    # Efter midnat: gårsdagens ret lægges i historikken
    tomorrow = today(hass) + timedelta(days=1)
    await manager.async_archive_past(tomorrow)
    assert manager.archive.get(today(hass)) is not None


async def test_keep_days_setting_prunes_and_limits(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    manager = setup.runtime_data
    now = today(hass)
    for back in (30, 120, 300):
        manager.archive.record(ArchivedDinner(now - timedelta(days=back), f"Ret {back}"))
    result = await get_history(hass, start_date=now - timedelta(days=364), end_date=now)
    assert len(result["days"]) == 3

    await hass.services.async_call(DOMAIN, "set_history_days", {"days": 90}, blocking=True)
    await hass.async_block_till_done()
    assert manager.history_days == 90
    assert sorted(d.dish for d in manager.archive.days.values()) == ["Ret 30"]
    result = await get_history(hass, start_date=now - timedelta(days=364), end_date=now)
    assert [d["dish"] for d in result["days"]] == ["Ret 30"]
    with pytest.raises(Exception):  # noqa: B017 (kun 90, 182, 365 eller 730)
        await hass.services.async_call(DOMAIN, "set_history_days", {"days": 5}, blocking=True)


async def test_calendar_shows_earlier_weeks(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    old = today(hass) - timedelta(days=20)
    manager.archive.record(ArchivedDinner(old, "Gammel karry", minutes=30, steps=["Kog"]))
    calendar = next(
        e for e in hass.states.async_all("calendar") if e.entity_id.startswith("calendar.")
    )
    start = dt_util.start_of_local_day(old - timedelta(days=1))
    end = dt_util.start_of_local_day(today(hass) + timedelta(days=10))
    response = await hass.services.async_call(
        "calendar",
        "get_events",
        {"entity_id": calendar.entity_id, "start_date_time": start, "end_date_time": end},
        blocking=True,
        return_response=True,
    )
    summaries = [e["summary"] for e in response[calendar.entity_id]["events"]]
    assert "Gammel karry" in summaries
    assert manager.dinners[0].dish.name in summaries


async def test_reset_dishes_also_clears_the_archive(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    manager = setup.runtime_data
    manager.archive.record(ArchivedDinner(today(hass) - timedelta(days=4), "Gammel ret"))
    await hass.services.async_call(DOMAIN, "reset_memory", {"what": ["dishes"]}, blocking=True)
    assert manager.archive.days == {}
