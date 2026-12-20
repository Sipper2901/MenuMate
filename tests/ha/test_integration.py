import json
from datetime import date

import pytest
import voluptuous as vol
from homeassistant.components.todo import TodoItemStatus
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.menumate.const import DOMAIN

from ..fakes import FakeProvider, dish_json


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
    for service in (
        "generate_plan",
        "replace_dish",
        "set_day_guests",
        "rate_dish",
        "add_pantry_item",
        "remove_pantry_item",
    ):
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


async def test_dinner_attributes_have_price_offers_and_verdict(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass)}, blocking=True
    )
    dinners = hass.states.get(entity_id(hass, setup, "menu")).attributes["dinners"]
    soup = next(d for d in dinners if d["dish"] == "Kartoffelsuppe")
    assert soup["estimated_cost"] > 0
    assert "kartofler" in soup["on_offer"]
    assert soup["stores"] and soup["verdict"] is None
    await hass.services.async_call(
        DOMAIN, "rate_dish", {"dish": "Kartoffelsuppe", "verdict": "hit"}, blocking=True
    )
    dinners = hass.states.get(entity_id(hass, setup, "menu")).attributes["dinners"]
    assert next(d for d in dinners if d["dish"] == "Kartoffelsuppe")["verdict"] == "hit"


async def test_generate_with_diet_spice_and_saving_overrides(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    await hass.services.async_call(
        DOMAIN,
        "generate_plan",
        {
            "start_date": today(hass),
            "diets": ["kid_friendly", "high_protein"],
            "spice": "mild",
            "saving": False,
        },
        blocking=True,
    )
    prompt = ai_calls[0].data["instructions"]
    assert "børnevenlige" in prompt and "højt proteinindhold" in prompt
    assert "mild" in prompt
    prefs = hass.states.get(entity_id(hass, setup, "menu")).attributes["preferences"]
    # Kun for denne gang: indstillingerne er uændrede
    assert prefs["diets"] == [] and prefs["spice"] == "none"


async def test_saved_diet_is_used_and_meat_is_filtered(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    options = {**setup.options, "diets": ["vegetarian"], "spice": "none", "dinners": 2}
    hass.config_entries.async_update_entry(setup, options=options)
    await hass.async_block_till_done()
    setup.runtime_data._provider = FakeProvider()
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass)}, blocking=True
    )
    names = {d.dish.name for d in setup.runtime_data.dinners}
    # Frikadeller har svinekød, så kun retter uden kød kommer med.
    assert "Frikadeller med kartofler" not in names
    assert names == {"Kartoffelsuppe", "Pasta med tomatsauce"}


async def test_saving_mode_from_options_makes_a_pool(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    options = {**setup.options, "pool_factor": 2, "dinners": 2}
    hass.config_entries.async_update_entry(setup, options=options)
    await hass.async_block_till_done()
    setup.runtime_data._provider = FakeProvider()
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass)}, blocking=True
    )
    manager = setup.runtime_data
    assert len(manager.dinners) == 2
    assert any(n.startswith("Sparemodus") for n in manager.notes)
    assert "Det vigtigste er, at maden bliver billig" in ai_calls[0].data["instructions"]
    assert manager.preferences()["saving"] is True


async def test_store_choice_from_options_is_used(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    options = {**setup.options, "max_stores": 1, "favorite_stores": ["Rema"], "dinners": 2}
    hass.config_entries.async_update_entry(setup, options=options)
    await hass.async_block_till_done()
    setup.runtime_data._provider = FakeProvider()
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass)}, blocking=True
    )
    manager = setup.runtime_data
    assert any(n.startswith("Indkøb i 1 butik: REMA 1000 (fast)") for n in manager.notes)
    assert {i.store for i in manager.shopping.to_buy if i.store} <= {"REMA 1000"}
    assert "Husstanden handler altid i REMA 1000" in ai_calls[0].data["instructions"]
    prefs = hass.states.get(entity_id(hass, setup, "menu")).attributes["preferences"]
    assert prefs["max_stores"] == 1 and prefs["favorite_stores"] == ["Rema"]


async def test_service_can_override_the_store_choice_for_one_run(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await hass.services.async_call(
        DOMAIN,
        "generate_plan",
        {"start_date": today(hass), "max_stores": 1, "favorite_stores": ["365discount"]},
        blocking=True,
    )
    manager = setup.runtime_data
    assert any("365discount (fast)" in n for n in manager.notes)
    assert manager.settings.max_stores == 0  # kun for denne gang
    with pytest.raises(vol.Invalid):
        await hass.services.async_call(
            DOMAIN,
            "generate_plan",
            {"favorite_stores": ["Netto", "Lidl", "Rema"]},
            blocking=True,
        )


async def test_replace_dish_service(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass)}, blocking=True
    )
    manager = setup.runtime_data
    before = [d.dish.name for d in manager.dinners]
    gone = before[1]
    ai_calls.clear()

    # AI'en får en frisk ret, som ikke er på menuen
    body = json.dumps({"dishes": [dish_json("Wok med grønt", 20)]}, ensure_ascii=False)
    hass.services.async_remove("ai_task", "generate_data")
    new_calls = async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"conversation_id": "t", "data": body},
        supports_response=SupportsResponse.ONLY,
    )
    await hass.services.async_call(
        DOMAIN, "replace_dish", {"dishes": [gone], "wishes": "uden fisk"}, blocking=True
    )
    after = [d.dish.name for d in manager.dinners]
    assert after[0] == before[0] and after[2] == before[2]
    assert after[1] == "Wok med grønt"
    assert "uden fisk" in new_calls[0].data["instructions"]
    assert gone in new_calls[0].data["instructions"]  # den gamle foreslås ikke igen
    assert hass.states.get(entity_id(hass, setup, "menu")).attributes["dinners"][1]["dish"] == (
        "Wok med grønt"
    )
    # Indkøbslisten følger med
    assert any(i.name for i in manager.shopping.items)


async def test_replace_dish_by_date_and_errors(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    with pytest.raises(ServiceValidationError, match="ingen menu"):
        await hass.services.async_call(DOMAIN, "replace_dish", {"dishes": ["x"]}, blocking=True)
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass)}, blocking=True
    )
    with pytest.raises(ServiceValidationError, match="står ikke på menuen"):
        await hass.services.async_call(
            DOMAIN, "replace_dish", {"dishes": ["Noget helt andet"]}, blocking=True
        )
    with pytest.raises(ServiceValidationError, match="Angiv"):
        await hass.services.async_call(DOMAIN, "replace_dish", {}, blocking=True)
    with pytest.raises(ServiceValidationError, match="Ingen af de valgte dage"):
        await hass.services.async_call(
            DOMAIN, "replace_dish", {"dates": ["2030-01-01"]}, blocking=True
        )


async def test_progress_is_shown_while_the_menu_is_made(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    manager = setup.runtime_data
    seen: list[str | None] = []
    original = manager.notify

    def spy() -> None:
        seen.append(manager.progress)
        original()

    manager.notify = spy  # type: ignore[method-assign]
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass)}, blocking=True
    )
    assert any(p and p.startswith("Kokken kokkerer") and "svar nr." in p for p in seen)
    assert manager.progress is None
    assert manager.started_at is None
    # Tiden, menuen tog, huskes og vises bagefter
    assert manager.last_duration is not None and manager.last_duration >= 0
    await hass.async_block_till_done()
    attrs = hass.states.get(entity_id(hass, setup, "menu")).attributes
    assert attrs["duration_seconds"] == manager.last_duration
    assert attrs["started_at"] is None


async def test_card_is_served_and_added_to_the_frontend(
    hass: HomeAssistant, hass_client_no_auth, entry
) -> None:
    from homeassistant.setup import async_setup_component

    assert await async_setup_component(hass, "http", {})
    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()
    client = await hass_client_no_auth()
    response = await client.get("/menumate_static/menumate-card.js")
    assert response.status == 200
    body = await response.text()
    assert 'customElements.define("menumate-card"' in body


async def test_guests_and_absence_on_one_day(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass)}, blocking=True
    )
    manager = setup.runtime_data
    menu = entity_id(hass, setup, "menu")
    day = manager.dinners[0].day
    calls = len(ai_calls)
    before = hass.states.get(menu).attributes["dinners"][0]
    units_before = before["portions"]
    assert before["extra_adults"] == 0 and before["absent"] == []

    await hass.services.async_call(
        DOMAIN,
        "set_day_guests",
        {"date": day.isoformat(), "extra_adults": 2, "extra_children": 1},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert len(ai_calls) == calls  # AI'en bruges ikke
    after = hass.states.get(menu).attributes["dinners"][0]
    assert after["extra_adults"] == 2 and after["extra_children"] == 1
    assert after["portions"] > units_before + 2
    assert after["dish"] == before["dish"]
    # Kortets mængder følger med: flere portioner giver flere gram
    assert after["ingredients"] != before["ingredients"]
    # De andre dage er urørte
    assert hass.states.get(menu).attributes["dinners"][1]["extra_adults"] == 0

    # Navne må skrives uden at tænke på store/små bogstaver; kun de givne felter ændres
    await hass.services.async_call(
        DOMAIN,
        "set_day_guests",
        {"date": day.isoformat(), "absent": ["simone"]},
        blocking=True,
    )
    again = hass.states.get(menu).attributes["dinners"][0]
    assert again["absent"] == ["Simone"] and again["extra_adults"] == 2
    assert again["portions"] < after["portions"]

    # Gæsterne huskes, når HA genstartes
    await manager.async_save()
    stored = [d.to_dict() for d in manager.dinners]
    assert stored[0]["extra_adults"] == 2 and stored[0]["absent"] == ["p2"]
    assert "extra_adults" not in stored[1]

    # Alt kan nulstilles igen
    await hass.services.async_call(
        DOMAIN,
        "set_day_guests",
        {"date": day.isoformat(), "extra_adults": 0, "extra_children": 0, "absent": []},
        blocking=True,
    )
    reset = hass.states.get(menu).attributes["dinners"][0]
    assert reset["portions"] == units_before and reset["ingredients"] == before["ingredients"]


async def test_guest_errors(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    with pytest.raises(ServiceValidationError, match="Der er ingen ret"):
        await hass.services.async_call(
            DOMAIN, "set_day_guests", {"date": "2030-01-01", "extra_adults": 1}, blocking=True
        )
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass)}, blocking=True
    )
    day = setup.runtime_data.dinners[0].day.isoformat()
    with pytest.raises(ServiceValidationError, match="Kender ikke"):
        await hass.services.async_call(
            DOMAIN, "set_day_guests", {"date": day, "absent": ["Ukendt"]}, blocking=True
        )
    with pytest.raises(ServiceValidationError, match="ingen spise"):
        await hass.services.async_call(
            DOMAIN,
            "set_day_guests",
            {"date": day, "absent": ["Simon", "Simone", "Emil"]},
            blocking=True,
        )
    with pytest.raises(vol.Invalid):
        await hass.services.async_call(
            DOMAIN, "set_day_guests", {"date": day, "extra_adults": 99}, blocking=True
        )


async def test_guests_survive_swapping_another_dish(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass)}, blocking=True
    )
    manager = setup.runtime_data
    day = manager.dinners[0].day
    await hass.services.async_call(
        DOMAIN, "set_day_guests", {"date": day.isoformat(), "extra_adults": 3}, blocking=True
    )
    body = json.dumps({"dishes": [dish_json("Wok med grønt", 20)]}, ensure_ascii=False)
    hass.services.async_remove("ai_task", "generate_data")
    async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"conversation_id": "t", "data": body},
        supports_response=SupportsResponse.ONLY,
    )
    # Retten på en anden dag skiftes; dagen med gæster røres ikke
    other = manager.dinners[1].dish.name
    await hass.services.async_call(DOMAIN, "replace_dish", {"dishes": [other]}, blocking=True)
    assert manager.dinners[0].extra_adults == 3
    # Skiftes selve retten med gæster, følger gæsterne med til den nye ret
    body = json.dumps({"dishes": [dish_json("Laks i ovn", 30)]}, ensure_ascii=False)
    hass.services.async_remove("ai_task", "generate_data")
    async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"conversation_id": "t", "data": body},
        supports_response=SupportsResponse.ONLY,
    )
    await hass.services.async_call(
        DOMAIN, "replace_dish", {"dates": [day.isoformat()]}, blocking=True
    )
    assert manager.dinners[0].extra_adults == 3
    assert manager.dinners[0].dish.name == "Laks i ovn"
