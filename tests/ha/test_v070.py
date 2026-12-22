"""Version 0.7.0 i Home Assistant: lager, basisvarer, egne varer, kokken, ønsker, dage og rester."""

import asyncio
from datetime import timedelta

import pytest
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.menumate.const import DOMAIN

from .test_integration import entity_id, today
from .test_new_features import dinners, make_menu


async def call(hass: HomeAssistant, service: str, data: dict | None = None) -> None:
    await hass.services.async_call(DOMAIN, service, data or {}, blocking=True)
    await hass.async_block_till_done()


def pantry(entry: MockConfigEntry) -> dict:
    return {i.name: i for i in entry.runtime_data.pantry.items}


# --- lager ------------------------------------------------------------------------


async def test_pantry_amount_can_be_changed(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await call(hass, "add_pantry_item", {"name": "10 æg"})
    await call(hass, "update_pantry_item", {"name": "æg", "change": -1})
    assert pantry(setup)["æg"].amount == 9
    await call(hass, "update_pantry_item", {"name": "æg", "amount": 6})
    assert pantry(setup)["æg"].amount == 6
    await call(hass, "update_pantry_item", {"name": "æg", "change": -6})
    assert "æg" not in pantry(setup)
    with pytest.raises(ServiceValidationError):
        await call(hass, "update_pantry_item", {"name": "æg", "change": -1})


async def test_cooked_dish_uses_the_pantry_and_can_be_undone(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await call(hass, "add_pantry_item", {"name": "2 kg kartofler, 6 løg"})
    await make_menu(hass)
    first = dinners(hass, setup)[0]
    await call(hass, "mark_cooked", {"date": first["date"]})
    left = pantry(setup)
    assert left["kartofler"].amount < 2
    assert dinners(hass, setup)[0]["cooked"] is True
    # Fortryd: varerne lægges tilbage
    await call(hass, "mark_cooked", {"date": first["date"], "cooked": False})
    assert pantry(setup)["kartofler"].amount == pytest.approx(2)
    assert dinners(hass, setup)[0]["cooked"] is False


async def test_days_that_have_passed_are_used_automatically(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    manager = setup.runtime_data
    await call(hass, "add_pantry_item", {"name": "5 kg kartofler"})
    await make_menu(hass)
    first, second = dinners(hass, setup)[:2]
    await call(hass, "mark_cooked", {"date": first["date"]})  # allerede markeret selv
    before = pantry(setup)["kartofler"].amount
    tomorrow = today(hass) + timedelta(days=2)
    done = await manager.async_auto_consume(tomorrow)
    assert done == [second["date"]]  # kun den dag, der ikke var markeret
    assert pantry(setup)["kartofler"].amount < before
    assert await manager.async_auto_consume(tomorrow) == []  # ikke to gange


async def test_ticked_items_go_to_the_pantry(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    row = next(r for r in manager.rows() if r.item and "kartofler" in r.text)
    await manager.async_set_done([row.key], True)
    # Hele posen kommer på lageret, ikke kun det, menuen bruger.
    bought = row.item.bought_amount or row.item.amount
    assert pantry(setup)["kartofler"].amount == pytest.approx(bought)
    assert not manager.list_stale  # det købte er til den menu, listen er lavet til
    await manager.async_set_done([row.key], False)
    assert "kartofler" not in pantry(setup)


# --- basisvarer og egne varer --------------------------------------------------------


async def test_staples_can_be_added_and_marked_missing(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    manager = setup.runtime_data
    await make_menu(hass)
    await call(hass, "add_staple", {"name": "Mælk"})
    assert manager is setup.runtime_data  # ingen genindlæsning
    assert "Mælk" in manager.staples
    with pytest.raises(ServiceValidationError):
        await call(hass, "add_staple", {"name": "mælk"})

    await call(hass, "staple_missing", {"name": "mælk"})
    row = next(r for r in manager.rows() if r.text == "Mælk")
    assert row.store == manager.staple_store()
    attrs = hass.states.get(entity_id(hass, setup, "pantry")).attributes
    assert {"name": "Mælk", "missing": True} in attrs["staples"]

    await call(hass, "staple_missing", {"name": "mælk", "missing": False})
    assert not any(r.text == "Mælk" for r in manager.rows())
    await call(hass, "remove_staple", {"name": "mælk"})
    assert "Mælk" not in manager.staples


async def test_own_items_stay_until_bought(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    manager = setup.runtime_data
    await make_menu(hass)
    store = manager.store_names()[0]
    await call(hass, "add_shopping_item", {"item": "Kaffe", "store": store.lower()})
    await call(hass, "add_shopping_item", {"item": "Tandpasta"})
    kaffe = next(r for r in manager.rows() if r.text == "Kaffe")
    assert kaffe.store == store  # "rema 1000" bliver til butikkens rigtige navn
    await manager.async_set_done([kaffe.key], True)
    await make_menu(hass)
    texts = [r.text for r in manager.rows()]
    assert "Tandpasta" in texts and "Kaffe" in texts and kaffe.key in manager.checked
    await call(hass, "clear_shopping_list", {"only_checked": True})
    texts = [r.text for r in manager.rows()]
    assert "Tandpasta" in texts and "Kaffe" not in texts


async def test_preferred_item_replaces_the_ordinary_one(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    manager = setup.runtime_data
    await call(hass, "set_preferred_product", {"item": "kartofler", "preferred": "bagekartofler"})
    assert manager is setup.runtime_data
    await make_menu(hass)
    assert "bagekartofler" in ai_calls[-1].data["instructions"]
    names = {i.name for d in manager.dinners for i in d.dish.ingredients}
    assert "bagekartofler" in names and "kartofler" not in names
    await call(hass, "remove_preferred_product", {"item": "kartofler"})
    assert manager.preferred == ()


# --- kokken, ønsker, dage og rester ----------------------------------------------------


async def test_chef_can_be_stopped(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    manager = setup.runtime_data
    await make_menu(hass)
    old = [d.dish.name for d in manager.dinners]
    started = asyncio.Event()

    async def slow(call: ServiceCall) -> dict:
        started.set()
        await asyncio.sleep(3600)
        return {}

    hass.services.async_register(
        "ai_task", "generate_data", slow, supports_response=SupportsResponse.ONLY
    )
    task = hass.async_create_task(
        hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    )
    await asyncio.wait_for(started.wait(), 5)
    assert "·" in manager.progress  # fx "Kokken hakker løg og tænker · beder AI'en om 4 retter"
    await call(hass, "stop_generation")
    with pytest.raises(ServiceValidationError, match="stoppet"):
        await task
    assert [d.dish.name for d in manager.dinners] == old
    assert not manager.generating and manager.last_error is None
    with pytest.raises(ServiceValidationError):
        await call(hass, "stop_generation")


async def test_wishes_for_the_next_menu_are_used_once(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    manager = setup.runtime_data
    text_id = next(
        s.entity_id for s in hass.states.async_all("text") if s.entity_id.endswith("menu")
    )
    await hass.services.async_call(
        "text", "set_value", {"entity_id": text_id, "value": "noget med laks"}, blocking=True
    )
    assert manager.next_wishes == "noget med laks"
    await make_menu(hass)
    assert "noget med laks" in ai_calls[-1].data["instructions"]
    assert manager.next_wishes == ""


async def test_chef_name_is_used_without_reloading(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    manager = setup.runtime_data
    hass.config_entries.async_update_entry(setup, options={**setup.options, "chef_name": "Bent"})
    await hass.async_block_till_done()
    assert manager is setup.runtime_data
    assert manager.chef == "Bent"
    attrs = hass.states.get(entity_id(hass, setup, "menu")).attributes
    assert attrs["preferences"]["chef_name"] == "Bent"


async def test_menu_only_on_chosen_days(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await call(hass, "set_menu_days", {"days": ["mon", "wed", "fri"]})
    await make_menu(hass)
    days = [d["date"] for d in dinners(hass, setup)]
    from datetime import date

    assert len(days) == 3
    assert {date.fromisoformat(d).weekday() for d in days} == {0, 2, 4}


async def test_big_dish_with_leftovers(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    await call(hass, "set_menu_days", {"leftovers": "random"})
    await make_menu(hass)
    menu = dinners(hass, setup)
    assert len(menu) == 3
    rest = [d for d in menu if d["leftovers_from"]]
    assert len(rest) == 1
    source = next(d for d in menu if d["date"] == rest[0]["leftovers_from"])
    assert source["dish"] == rest[0]["dish"]
    assert source["cook_portions"] == pytest.approx(source["portions"] * 2, abs=0.02)
    assert "rester" in ai_calls[-1].data["instructions"]


async def test_leftovers_are_off_by_default(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await make_menu(hass)
    assert not any(d["leftovers_from"] for d in dinners(hass, setup))


async def test_skipped_dish_does_not_use_the_pantry(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    manager = setup.runtime_data
    await call(hass, "add_pantry_item", {"name": "5 kg kartofler"})
    await make_menu(hass)
    first, second = dinners(hass, setup)[:2]
    await call(hass, "mark_cooked", {"date": first["date"]})
    await call(hass, "skip_dish", {"date": first["date"]})  # alligevel ikke lavet
    assert pantry(setup)["kartofler"].amount == pytest.approx(5)
    await call(hass, "skip_dish", {"date": second["date"]})
    assert dinners(hass, setup)[1]["skipped"] is True
    assert await manager.async_auto_consume(today(hass) + timedelta(days=2)) == []
    assert pantry(setup)["kartofler"].amount == pytest.approx(5)
    assert not any(e.served_on.isoformat() == second["date"] for e in manager.history.entries)


async def test_milk_choice_and_notice(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    import json as _json

    from homeassistant.core import SupportsResponse as _SR
    from pytest_homeassistant_custom_component.common import async_mock_service

    from ..fakes import dish_json

    body = _json.dumps(
        {
            "dishes": [
                dish_json("Grød", 15, [{"name": "mælk", "amount": 5, "unit": "dl"}]),
                dish_json("Pandekager", 25, [{"name": "sødmælk", "amount": 5, "unit": "dl"}]),
                dish_json("Kokossuppe", 30, [{"name": "kokosmælk", "amount": 4, "unit": "dl"}]),
            ]
        }
    )
    async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"conversation_id": "x", "data": body},
        supports_response=_SR.ONLY,
    )
    manager = setup.runtime_data
    await call(hass, "set_milk", {"milk": "letmaelk"})
    assert manager is setup.runtime_data
    await make_menu(hass)
    menu = {d["dish"]: d for d in dinners(hass, setup)}
    assert "letmælk" in menu["Grød"]["ingredients"][0]
    assert menu["Kokossuppe"]["milk_notice"] == []
    assert menu["Pandekager"]["milk_notice"] == [{"recipe": "sødmælk", "usual": "letmælk"}]
    notes = hass.states.get(entity_id(hass, setup, "menu")).attributes["notes"]
    assert any("sødmælk" in n and "letmælk" in n for n in notes)

    pancakes = menu["Pandekager"]["date"]
    await call(hass, "milk_choice", {"date": pancakes, "item": "sødmælk"})
    menu = {d["dish"]: d for d in dinners(hass, setup)}
    assert menu["Pandekager"]["milk_notice"] == []
    assert "letmælk" in menu["Pandekager"]["ingredients"][0]


async def test_keeping_the_recipes_milk_removes_the_notice(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    import json as _json

    from homeassistant.core import SupportsResponse as _SR
    from pytest_homeassistant_custom_component.common import async_mock_service

    from ..fakes import dish_json

    body = _json.dumps(
        {"dishes": [dish_json("Pandekager", 25, [{"name": "sødmælk", "amount": 5, "unit": "dl"}])]}
    )
    async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"conversation_id": "x", "data": body},
        supports_response=_SR.ONLY,
    )
    await call(hass, "set_milk", {"milk": "skummaelk"})
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass), "dinners": 1}, blocking=True
    )
    first = dinners(hass, setup)[0]
    assert first["milk_notice"]
    await call(hass, "milk_choice", {"date": first["date"], "item": "sødmælk", "use_usual": False})
    first = dinners(hass, setup)[0]
    assert first["milk_notice"] == [] and "sødmælk" in first["ingredients"][0]


async def test_avoid_list_and_chef_name_from_the_card(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    manager = setup.runtime_data
    await call(hass, "add_avoid_item", {"name": "svampe, koriander"})
    assert manager is setup.runtime_data
    assert manager.avoid == ("svampe", "koriander")
    with pytest.raises(ServiceValidationError):
        await call(hass, "add_avoid_item", {"name": "Svampe"})
    await make_menu(hass)
    assert "svampe, koriander" in ai_calls[-1].data["instructions"]
    await call(hass, "remove_avoid_item", {"name": "koriander"})
    assert manager.avoid == ("svampe",)
    prefs = hass.states.get(entity_id(hass, setup, "menu")).attributes["preferences"]
    assert prefs["avoid"] == ["svampe"]

    await call(hass, "set_chef_name", {"name": "  Svend  "})
    assert manager.chef == "Svend"
    from homeassistant.helpers import entity_registry as er

    chef_text = er.async_get(hass).async_get_entity_id(
        "text", DOMAIN, f"{setup.entry_id}_chef_name"
    )
    await hass.services.async_call(
        "text", "set_value", {"entity_id": chef_text, "value": "Bent"}, blocking=True
    )
    assert manager.chef == "Bent"


async def test_saving_mode_is_explained_in_the_status(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    manager = setup.runtime_data
    hass.config_entries.async_update_entry(setup, options={**setup.options, "pool_factor": 3})
    await hass.async_block_till_done()
    manager = setup.runtime_data
    manager._provider = __import__("tests.fakes", fromlist=["FakeProvider"]).FakeProvider()
    seen: list[str | None] = []
    original = manager._push

    def spy() -> None:
        seen.append(manager.progress)
        original()

    manager._push = spy  # type: ignore[method-assign]
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass), "dinners": 1}, blocking=True
    )
    shown = [p for p in seen if p]
    assert any("forslag" in p and "sparemodus vælger det billigste til 1 ret" in p for p in shown)
