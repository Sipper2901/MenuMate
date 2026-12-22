"""0.26.0 i Home Assistant: hvor langt kokken er, hans samtale med AI'en, og flere mobiler."""

from __future__ import annotations

import pytest
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.menumate.const import DOMAIN

from .test_v0150 import _attrs, _do, menu  # noqa: F401
from .test_v0240 import BO, IDA, SHOP, _at, _wait, shopping  # noqa: F401


async def _log(hass, **data) -> dict:
    return await hass.services.async_call(
        DOMAIN, "get_ai_log", data, blocking=True, return_response=True
    )


async def test_the_conversation_is_off_until_you_turn_it_on(hass, menu, ai_calls) -> None:  # noqa: F811
    log = await _log(hass)
    assert log["on"] is False and log["calls"] == log["events"] == []
    await _do(hass, "set_ai_log", enabled=True)
    count = len(ai_calls)
    await _do(hass, "generate_plan")
    log = await _log(hass)
    first = log["calls"][0]
    assert first["prompt"] == ai_calls[count].data["instructions"]
    assert '"dishes"' in first["answer"] and first["seconds"] is not None and not first["error"]
    assert log["events"][-1]["text"] == "Færdig" and len(log["events"]) > 4
    # Intet nyt: teksten sendes ikke igen
    assert (await _log(hass, rev=log["rev"])) == {
        "on": True,
        "rev": log["rev"],
        "generating": False,
        "same": True,
    }
    # Samtalen ligger aldrig i sensorerne eller i det, der gemmes
    for state in hass.states.async_all():
        assert first["prompt"][:200] not in str(state.attributes)
    await _do(hass, "set_ai_log", enabled=False)
    assert (await _log(hass))["calls"] == []


async def test_errors_are_shown_in_the_conversation(hass, menu) -> None:  # noqa: F811
    await _do(hass, "set_ai_log", enabled=True)

    async def broken(call):
        raise HomeAssistantError("modellen svarer ikke")

    hass.services.async_register(
        "ai_task", "generate_data", broken, supports_response=SupportsResponse.ONLY
    )
    with pytest.raises(ServiceValidationError):
        await _do(hass, "generate_plan")
    log = await _log(hass)
    assert "modellen svarer ikke" in log["calls"][-1]["error"]
    assert "modellen svarer ikke" in log["events"][-1]["text"]


async def test_progress_is_shown_while_the_chef_works(hass, menu, ai_calls) -> None:  # noqa: F811
    manager = menu.runtime_data
    seen = []
    real = manager._generate

    async def watching(data, entity):
        view = _attrs(hass)["progress_view"]
        seen.append(view)
        return await real(data, entity)

    manager._generate = watching
    await _do(hass, "generate_plan")
    assert seen[0]["total"] >= len(manager.dinners) and seen[0]["end"] > seen[0]["start"]
    assert seen[0]["from"] and _attrs(hass)["progress_view"] is None
    pace = manager.tracker.pace
    assert pace
    manager.tracker.pace = None
    await manager.async_load()
    assert manager.tracker.pace == pace


async def test_a_person_can_have_several_phones(hass, shopping) -> None:  # noqa: F811
    manager, phones = shopping
    extra = async_mock_service(hass, "notify", "mobile_app_tablet")
    await _do(
        hass,
        "set_store_notice",
        person=IDA,
        phone="notify.mobile_app_ida,notify.mobile_app_tablet,notify.mobile_app_vaek",
    )
    people = {p["name"]: p["phones"] for p in _attrs(hass)["preferences"]["store_notice"]["people"]}
    assert len(people["Ida"]) == 3 and people["Bo"] == ["notify.mobile_app_bo"]
    _at(hass, IDA, SHOP.latitude)
    assert await _wait(hass, manager, IDA) is True
    assert len(phones[IDA]) == len(extra) == 1 and phones[BO] == []


async def test_the_choice_from_before_still_works(hass, shopping) -> None:  # noqa: F811
    manager, _ = shopping
    manager._set_options(store_people={IDA: "notify.mobile_app_ida"})
    assert manager.store_people == {IDA: ["notify.mobile_app_ida"]}
