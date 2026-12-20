from datetime import date

import pytest
from homeassistant.components.todo import TodoItemStatus
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.menumate.const import DOMAIN


def today(hass: HomeAssistant) -> date:
    return dt_util.now().date()


def entity_id(hass: HomeAssistant, entry: MockConfigEntry, key: str) -> str:
    registry = er.async_get(hass)
    found = registry.async_get_entity_id(
        {
            "menu": "sensor",
            "today": "sensor",
            "shopping_total": "sensor",
            "pantry": "sensor",
            "generate": "button",
            "shopping": "todo",
        }[key],
        DOMAIN,
        f"{entry.entry_id}_{key}",
    )
    assert found, key
    return found


async def test_setup_creates_entities(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    for key in ("menu", "today", "shopping_total", "pantry", "generate", "shopping"):
        assert hass.states.get(entity_id(hass, setup, key)) is not None
    assert hass.states.get(entity_id(hass, setup, "menu")).state == "0"
    for service in ("generate_plan", "rate_dish", "add_pantry_item", "remove_pantry_item"):
        assert hass.services.has_service(DOMAIN, service)


async def test_generate_plan_fills_sensors_and_shopping_list(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass)}, blocking=True
    )
    await hass.async_block_till_done()

    assert len(ai_calls) == 1
    prompt = ai_calls[0].data["instructions"]
    assert "2 voksne og 1 barn i alderen 7 år" in prompt
    assert "Simon" not in prompt and "Emil" not in prompt

    menu = hass.states.get(entity_id(hass, setup, "menu"))
    assert menu.state == "3"
    dinners = menu.attributes["dinners"]
    assert [d["dish"] for d in dinners] == [
        d["dish"] for d in sorted(dinners, key=lambda d: d["date"])
    ]
    assert dinners[0]["steps"] and dinners[0]["ingredients"]
    assert menu.attributes["stores"] == ["REMA 1000", "365discount"] or set(
        menu.attributes["stores"]
    ) == {"REMA 1000", "365discount"}
    assert {h["name"] for h in menu.attributes["household"]} == {"Simon", "Simone", "Emil"}

    price = hass.states.get(entity_id(hass, setup, "shopping_total"))
    assert float(price.state) > 0

    todo = hass.states.get(entity_id(hass, setup, "shopping"))
    assert int(todo.state) >= 3  # antal åbne varer

    today_state = hass.states.get(entity_id(hass, setup, "today"))
    assert today_state.state not in ("unknown", "unavailable")


async def test_shopping_list_can_be_checked_off_and_extended(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    todo_id = entity_id(hass, setup, "shopping")
    before = int(hass.states.get(todo_id).state)

    await hass.services.async_call(
        "todo", "add_item", {"entity_id": todo_id, "item": "Havregryn"}, blocking=True
    )
    assert int(hass.states.get(todo_id).state) == before + 1

    result = await hass.services.async_call(
        "todo", "get_items", {"entity_id": todo_id}, blocking=True, return_response=True
    )
    items = result[todo_id]["items"]
    potatoes = next(i for i in items if "kartofler" in i["summary"])
    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": todo_id, "item": potatoes["uid"], "status": "completed"},
        blocking=True,
    )
    assert int(hass.states.get(todo_id).state) == before  # én afsluttet, én tilføjet

    await hass.services.async_call(
        "todo", "remove_item", {"entity_id": todo_id, "item": ["Havregryn"]}, blocking=True
    )
    result = await hass.services.async_call(
        "todo", "get_items", {"entity_id": todo_id}, blocking=True, return_response=True
    )
    statuses = {i["uid"]: i["status"] for i in result[todo_id]["items"]}
    assert statuses[potatoes["uid"]] == TodoItemStatus.COMPLETED
    assert not any("Havregryn" in i["summary"] for i in result[todo_id]["items"])


async def test_rate_dish_blocks_it_next_time(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    manager = setup.runtime_data
    first = manager.dinners[0].dish.name

    await hass.services.async_call(
        DOMAIN,
        "rate_dish",
        {"dish": first, "verdict": "dislike", "disliked_by": ["emil"]},
        blocking=True,
    )
    entry = manager.history.latest_for(first)
    assert entry.verdict.value == "dislike"
    assert entry.disliked_by == ("p3",)

    # Ny menu: AI'en foreslår den samme ret igen, men den afvises
    await hass.services.async_call(DOMAIN, "generate_plan", {"dinners": 2}, blocking=True)
    assert first not in [d.dish.name for d in manager.dinners]
    assert first in ai_calls[-1].data["instructions"]


async def test_rate_dish_validates_names(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass)}, blocking=True
    )
    with pytest.raises(ServiceValidationError, match="Kender ikke"):
        await hass.services.async_call(
            DOMAIN, "rate_dish", {"verdict": "dislike", "disliked_by": ["Hansen"]}, blocking=True
        )
    with pytest.raises(ServiceValidationError, match="Kun 'kan ikke lide'"):
        await hass.services.async_call(
            DOMAIN, "rate_dish", {"verdict": "hit", "disliked_by": ["Emil"]}, blocking=True
        )


async def test_rate_without_plan_fails(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    with pytest.raises(ServiceValidationError, match="ingen ret"):
        await hass.services.async_call(DOMAIN, "rate_dish", {"verdict": "hit"}, blocking=True)


async def test_rate_defaults_to_current_dish(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass)}, blocking=True
    )
    manager = setup.runtime_data
    await hass.services.async_call(DOMAIN, "rate_dish", {"verdict": "hit"}, blocking=True)
    today_dish = manager.current_dinner().dish.name
    assert manager.history.latest_for(today_dish).verdict.value == "hit"


async def test_pantry_services(hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list) -> None:
    await hass.services.async_call(
        DOMAIN, "add_pantry_item", {"name": "rødkål", "amount": 1, "unit": "stk"}, blocking=True
    )
    await hass.services.async_call(DOMAIN, "add_pantry_item", {"name": "Kartofler"}, blocking=True)
    pantry = hass.states.get(entity_id(hass, setup, "pantry"))
    assert pantry.state == "2"

    with pytest.raises(ServiceValidationError, match="enhed"):
        await hass.services.async_call(
            DOMAIN, "add_pantry_item", {"name": "ris", "amount": 2}, blocking=True
        )

    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    assert "rødkål" in ai_calls[0].data["instructions"]
    # Kartofler på lager (mængde ukendt) står ikke på indkøbslisten
    todo = await hass.services.async_call(
        "todo",
        "get_items",
        {"entity_id": entity_id(hass, setup, "shopping")},
        blocking=True,
        return_response=True,
    )
    assert not any(
        "kartofler" in i["summary"] for i in todo[entity_id(hass, setup, "shopping")]["items"]
    )

    await hass.services.async_call(DOMAIN, "remove_pantry_item", {"name": "rødkål"}, blocking=True)
    assert hass.states.get(entity_id(hass, setup, "pantry")).state == "1"
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "remove_pantry_item", {"name": "rødkål"}, blocking=True
        )


async def test_button_generates(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await hass.services.async_call(
        "button", "press", {"entity_id": entity_id(hass, setup, "generate")}, blocking=True
    )
    assert hass.states.get(entity_id(hass, setup, "menu")).state == "3"


async def test_ai_failure_is_reported_not_crashing(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    from homeassistant.core import SupportsResponse
    from pytest_homeassistant_custom_component.common import async_mock_service

    async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"conversation_id": "x", "data": "Beklager, det kan jeg ikke."},
        supports_response=SupportsResponse.ONLY,
    )
    with pytest.raises(ServiceValidationError, match="Kunne ikke lave en menu"):
        await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    menu = hass.states.get(entity_id(hass, setup, "menu"))
    assert menu.attributes["last_error"]
    assert menu.attributes["generating"] is False


async def test_single_ai_task_entity_is_used_automatically(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    hass.states.async_set("ai_task.ollama_ai_task", "unknown")
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    assert ai_calls[0].data["entity_id"] == "ai_task.ollama_ai_task"


async def test_chosen_ai_task_entity_wins(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    hass.states.async_set("ai_task.ollama_ai_task", "unknown")
    hass.states.async_set("ai_task.andet", "unknown")
    hass.config_entries.async_update_entry(
        setup, options={**setup.options, "ai_task_entity": "ai_task.andet"}
    )
    await hass.async_block_till_done()
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    assert ai_calls[0].data["entity_id"] == "ai_task.andet"


async def test_missing_ai_task_gives_a_clear_message(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    from homeassistant.core import SupportsResponse
    from homeassistant.exceptions import HomeAssistantError

    async def no_preferred_entity(call):
        raise HomeAssistantError("No entity_id provided and no preferred entity set")

    hass.services.async_register(
        "ai_task", "generate_data", no_preferred_entity, supports_response=SupportsResponse.ONLY
    )
    with pytest.raises(ServiceValidationError, match="AI og basisvarer"):
        await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    error = hass.states.get(entity_id(hass, setup, "menu")).attributes["last_error"]
    assert "AI og basisvarer" in error


async def test_state_survives_reload(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    await hass.services.async_call(DOMAIN, "add_pantry_item", {"name": "ris"}, blocking=True)
    names = [d.dish.name for d in setup.runtime_data.dinners]

    assert await hass.config_entries.async_reload(setup.entry_id)
    await hass.async_block_till_done()

    assert [d.dish.name for d in setup.runtime_data.dinners] == names
    assert hass.states.get(entity_id(hass, setup, "menu")).state == "3"
    assert hass.states.get(entity_id(hass, setup, "pantry")).state == "1"


async def test_unload(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    assert await hass.config_entries.async_unload(setup.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(entity_id(hass, setup, "menu")).state == "unavailable"
