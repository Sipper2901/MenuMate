"""Rester, kalender og besked om den automatiske menu."""

import json
from datetime import timedelta

import pytest
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_mock_service,
)

from custom_components.menumate.const import DOMAIN

from ..fakes import dish_json
from .test_integration import entity_id, today


async def make_menu(hass: HomeAssistant) -> None:
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass)}, blocking=True
    )
    await hass.async_block_till_done()


def dinners(hass: HomeAssistant, entry: MockConfigEntry) -> list[dict]:
    return hass.states.get(entity_id(hass, entry, "menu")).attributes["dinners"]


# --- rester -------------------------------------------------------------------


async def test_leftovers_for_the_next_day(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    await make_menu(hass)
    first, second = dinners(hass, setup)[:2]
    shopping_before = {i.name: i.amount for i in setup.runtime_data.shopping.items}
    calls = len(ai_calls)

    await hass.services.async_call(DOMAIN, "set_leftovers", {"date": first["date"]}, blocking=True)
    await hass.async_block_till_done()
    assert len(ai_calls) == calls  # AI'en bruges ikke

    first2, second2 = dinners(hass, setup)[:2]
    assert second2["dish"] == first["dish"]
    assert second2["leftovers_from"] == first["date"]
    assert second2["ingredients"] == [] and second2["estimated_cost"] is None
    assert first2["leftovers_for"] == second["date"]
    assert first2["cook_portions"] == pytest.approx(first["portions"] * 2, abs=0.02)
    # Den oprindelige ret den dag tæller ikke som spist
    history = setup.runtime_data.history.entries
    assert not any(e.dish == second["dish"] for e in history)
    # Indkøbslisten er regnet om: mere til den første ret, intet til den, der udgik
    assert {i.name: i.amount for i in setup.runtime_data.shopping.items} != shopping_before

    # Det kan slås til igen uden at ændre noget
    await hass.services.async_call(DOMAIN, "set_leftovers", {"date": first["date"]}, blocking=True)


async def test_turning_leftovers_off_gets_a_new_dish(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    first = dinners(hass, setup)[0]
    await hass.services.async_call(DOMAIN, "set_leftovers", {"date": first["date"]}, blocking=True)
    body = json.dumps({"dishes": [dish_json("Pasta med pesto AAAA")]})
    async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"conversation_id": "x", "data": body},
        supports_response=SupportsResponse.ONLY,
    )
    await hass.services.async_call(
        DOMAIN, "set_leftovers", {"date": first["date"], "leftovers": False}, blocking=True
    )
    await hass.async_block_till_done()
    second = dinners(hass, setup)[1]
    assert second["dish"] == "Pasta med pesto AAAA"
    assert second["leftovers_from"] is None


async def test_leftovers_errors(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await make_menu(hass)
    days = [d["date"] for d in dinners(hass, setup)]
    with pytest.raises(ServiceValidationError, match="ingen dag efter"):
        await hass.services.async_call(DOMAIN, "set_leftovers", {"date": days[-1]}, blocking=True)
    await hass.services.async_call(DOMAIN, "set_leftovers", {"date": days[0]}, blocking=True)
    with pytest.raises(ServiceValidationError, match="restedag"):
        await hass.services.async_call(DOMAIN, "set_leftovers", {"date": days[1]}, blocking=True)
    with pytest.raises(ServiceValidationError, match="ingen ret"):
        await hass.services.async_call(
            DOMAIN, "set_leftovers", {"date": "2020-01-01"}, blocking=True
        )


async def test_leftovers_survive_a_restart(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await make_menu(hass)
    first = dinners(hass, setup)[0]
    await hass.services.async_call(DOMAIN, "set_leftovers", {"date": first["date"]}, blocking=True)
    await hass.config_entries.async_reload(setup.entry_id)
    await hass.async_block_till_done()
    assert setup.runtime_data.dinners[1].leftovers_from is not None


# --- kalender -----------------------------------------------------------------


async def test_calendar_shows_the_menu(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await make_menu(hass)
    first = dinners(hass, setup)[0]
    await hass.services.async_call(DOMAIN, "set_leftovers", {"date": first["date"]}, blocking=True)
    calendar = "calendar.menumate_menu"  # navnet, som README nævner
    state = hass.states.get(calendar)
    assert state.attributes["message"] == first["dish"]
    assert state.state == "on"  # en heldagsbegivenhed i dag

    start = dt_util.start_of_local_day()
    result = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": calendar,
            "start_date_time": start,
            "end_date_time": start + timedelta(days=7),
        },
        blocking=True,
        return_response=True,
    )
    events = result[calendar]["events"]
    assert len(events) == 3
    assert events[0]["summary"] == first["dish"]
    assert "Lav nok til i morgen" in events[0]["description"]
    assert events[1]["summary"] == f"Rester: {first['dish']}"

    # Kun dagens begivenhed, når der spørges om én dag
    result = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": calendar,
            "start_date_time": start,
            "end_date_time": start + timedelta(days=1),
        },
        blocking=True,
        return_response=True,
    )
    assert len(result[calendar]["events"]) == 1


# --- besked og hændelser ----------------------------------------------------------


async def test_automatic_menu_sends_a_notification(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    created = async_mock_service(hass, "persistent_notification", "create")
    events = async_capture_events(hass, "menumate_plan_ready")
    await setup.runtime_data.async_generate(start=today(hass), automatic=True)
    await hass.async_block_till_done()
    assert len(created) == 1
    assert created[0].data["title"] == "Ugens menu er klar"
    assert setup.runtime_data.dinners[0].dish.name in created[0].data["message"]
    assert len(events) == 1 and events[0].data["automatic"] is True
    assert len(events[0].data["dinners"]) == 3


async def test_manual_menu_fires_the_event_but_sends_nothing(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    created = async_mock_service(hass, "persistent_notification", "create")
    events = async_capture_events(hass, "menumate_plan_ready")
    await make_menu(hass)
    assert created == []
    assert len(events) == 1 and events[0].data["automatic"] is False


async def test_notification_to_a_phone(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    sent = async_mock_service(hass, "notify", "mobile_app_telefon")
    hass.config_entries.async_update_entry(
        setup, options={**setup.options, "notify_target": "notify.mobile_app_telefon"}
    )
    await hass.async_block_till_done()
    await setup.runtime_data.async_generate(start=today(hass), automatic=True)
    assert len(sent) == 1 and sent[0].data["title"] == "Ugens menu er klar"


async def test_failed_automatic_menu_is_reported(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    created = async_mock_service(hass, "persistent_notification", "create")
    failed = async_capture_events(hass, "menumate_plan_failed")
    async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"conversation_id": "x", "data": "Nej tak."},
        supports_response=SupportsResponse.ONLY,
    )
    with pytest.raises(ServiceValidationError):
        await setup.runtime_data.async_generate(start=today(hass), automatic=True)
    await hass.async_block_till_done()
    assert len(created) == 1 and created[0].data["title"] == "Ugens menu kunne ikke laves"
    assert len(failed) == 1 and failed[0].data["automatic"] is True


async def test_notifications_can_be_turned_off(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    created = async_mock_service(hass, "persistent_notification", "create")
    hass.config_entries.async_update_entry(setup, options={**setup.options, "notify": False})
    await hass.async_block_till_done()
    await setup.runtime_data.async_generate(start=today(hass), automatic=True)
    assert created == []
