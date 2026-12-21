"""0.10.0 i Home Assistant: økonomi, kvitteringer, nem aften, ryd liste, nulstil og påmindelser."""

import json
from datetime import timedelta

import pytest
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine.pantry import PantryItem

from ..fakes import dish_json
from .test_integration import entity_id, today
from .test_new_features import make_menu


def economy_id(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    found = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_spent_month"
    )
    assert found
    return found


async def test_economy_sensor_receipts_and_budget(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    sensor = economy_id(hass, setup)
    state = hass.states.get(sensor)
    assert float(state.state) == 0
    assert state.attributes["budget"] is None

    await hass.services.async_call(DOMAIN, "set_budget", {"amount": 3400}, blocking=True)
    await hass.services.async_call(
        DOMAIN, "add_receipt", {"amount": 412.5, "store": "REMA 1000"}, blocking=True
    )
    await hass.async_block_till_done()
    state = hass.states.get(sensor)
    assert float(state.state) == 412.5
    assert state.attributes["budget"] == 3400
    assert state.attributes["remaining"] == pytest.approx(2987.5)
    receipt = state.attributes["receipts"][0]
    assert receipt["store"] == "REMA 1000"

    await hass.services.async_call(DOMAIN, "remove_receipt", {"id": receipt["id"]}, blocking=True)
    await hass.async_block_till_done()
    assert float(hass.states.get(sensor).state) == 0
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "remove_receipt", {"id": receipt["id"]}, blocking=True
        )
    with pytest.raises(Exception):  # noqa: B017 (voluptuous afviser beløbet)
        await hass.services.async_call(DOMAIN, "add_receipt", {"amount": 0}, blocking=True)
    # Budgettet gemmes uden at genstarte MenuMate
    assert setup.runtime_data is hass.config_entries.async_get_entry(setup.entry_id).runtime_data


async def test_ticking_items_counts_as_spent_and_unticking_undoes_it(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    rows = [r for r in manager.rows() if r.item and not r.item.covered_by_pantry]
    assert rows
    row = rows[0]
    expected = row.item.price if row.item.price is not None else row.item.guess
    await manager.async_set_done([row.key], True)
    await manager.async_set_done([row.key], True)  # to gange tæller én gang
    assert manager.economy()["spent"] == pytest.approx(expected)
    assert manager.economy()["planned"] == pytest.approx(manager.planned_left())
    await manager.async_set_done([row.key], False)
    assert manager.economy()["spent"] == 0


async def test_every_item_on_the_list_has_a_price_or_a_guess(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    for item in manager.shopping.to_buy:
        assert item.price is not None or item.guess is not None, item.name
    lists = hass.states.get(entity_id(hass, setup, "shopping_total")).attributes["lists"]
    items = [i for lst in lists for i in lst["items"]]
    assert all("offer_ends_text" in i and "guess" in i for i in items)
    for i in items:
        if i["on_offer"] and i["offer_ends"]:
            assert i["offer_ends_text"]


async def test_cooking_records_what_the_meal_cost(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    day = manager.dinners[0].day
    await hass.services.async_call(DOMAIN, "mark_cooked", {"date": day}, blocking=True)
    await hass.async_block_till_done()
    meal = manager.ledger.meal_on(day)
    assert meal is not None and meal.cost > 0
    first = hass.states.get(entity_id(hass, setup, "menu")).attributes["dinners"][0]
    assert first["meal_cost"] == meal.cost
    assert manager.economy()["meal_count"] == 1
    # Fortryd: prisen glemmes igen
    await hass.services.async_call(
        DOMAIN, "mark_cooked", {"date": day, "cooked": False}, blocking=True
    )
    assert manager.ledger.meal_on(day) is None
    # Sprunget over: heller ingen pris
    await hass.services.async_call(DOMAIN, "mark_cooked", {"date": day}, blocking=True)
    await hass.services.async_call(DOMAIN, "skip_dish", {"date": day}, blocking=True)
    assert manager.ledger.meal_on(day) is None


async def test_easy_evening_swaps_one_dish_with_a_short_time(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    before = [d.dish.name for d in manager.dinners]
    calls = len(ai_calls)
    await hass.services.async_call(DOMAIN, "easy_evening", {}, blocking=True)
    await hass.async_block_till_done()
    assert len(ai_calls) > calls
    prompt = str(ai_calls[-1].data)
    assert "Nem aften" in prompt and "20" in prompt
    after = [d.dish.name for d in manager.dinners]
    assert after[1:] == before[1:]  # kun dagens ret skiftes

    # En ret, der er lavet, skiftes ikke
    day = manager.dinners[0].day
    await manager.async_mark_cooked(day)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "easy_evening", {"date": day}, blocking=True)
    # Uden dato springes den lavede ret over, og den næste skiftes
    body = json.dumps({"dishes": [dish_json("Hurtig omelet", 10)]}, ensure_ascii=False)
    async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"conversation_id": "x", "data": body},
        supports_response=SupportsResponse.ONLY,
    )
    second = [d.dish.name for d in manager.dinners]
    await hass.services.async_call(DOMAIN, "easy_evening", {}, blocking=True)
    now = [d.dish.name for d in manager.dinners]
    assert now[0] == second[0] and now[2:] == second[2:]
    assert now[1] == "Hurtig omelet"


async def test_easy_evening_needs_a_menu(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "easy_evening", {}, blocking=True)


async def test_clear_shopping_list_keeps_menu_pantry_and_spending(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    await manager.async_add_shopping("Toiletpapir")
    row = next(r for r in manager.rows() if r.item and not r.item.covered_by_pantry)
    await manager.async_set_done([row.key], True)
    spent = manager.economy()["spent"]
    dinners = list(manager.dinners)

    await hass.services.async_call(DOMAIN, "clear_shopping_list", {}, blocking=True)
    await hass.async_block_till_done()
    assert manager.rows() == []
    assert manager.dinners == dinners
    assert manager.economy()["spent"] == spent
    assert manager.list_stale  # "Regn indkøbslisten om" vises
    assert hass.states.get(entity_id(hass, setup, "shopping")).state == "0"

    await hass.services.async_call(DOMAIN, "recalculate_shopping_list", {}, blocking=True)
    await hass.async_block_till_done()
    assert manager.rows() and not manager.list_stale


async def test_reset_memory(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    old_day = today(hass) - timedelta(days=30)
    manager.history.record_served("Gammel ret", old_day)
    await hass.services.async_call(
        DOMAIN, "rate_dish", {"dish": manager.dinners[0].dish.name, "verdict": "hit"}, blocking=True
    )
    await manager.async_add_receipt(100.0)
    assert manager.prices.seen

    await hass.services.async_call(DOMAIN, "reset_memory", {"what": ["dishes"]}, blocking=True)
    names = {e.dish for e in manager.history.entries}
    assert "Gammel ret" not in names
    # Ugens retter står stadig som på menuen, uden bedømmelser
    assert names == {d.dish.name for d in manager.dinners if not d.is_leftovers}
    assert all(e.verdict is None for e in manager.history.entries)
    assert manager.prices.seen and manager.ledger.receipts

    await hass.services.async_call(
        DOMAIN, "reset_memory", {"what": ["prices", "economy"]}, blocking=True
    )
    assert not manager.prices.seen and not manager.ledger.receipts
    assert manager.dinners  # menuen bliver

    with pytest.raises(Exception):  # noqa: B017 (voluptuous kender ikke "alt")
        await hass.services.async_call(DOMAIN, "reset_memory", {"what": ["alt"]}, blocking=True)


async def test_expiring_pantry_reminder_once_a_day(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    created = async_mock_service(hass, "persistent_notification", "create")
    manager = setup.runtime_data
    now = today(hass)
    await manager.async_add_pantry(PantryItem("mælk", 1, "l", expires=now + timedelta(days=1)))
    await manager.async_add_pantry(PantryItem("ost", 0.3, "kg", expires=now + timedelta(days=9)))
    pantry = hass.states.get(entity_id(hass, setup, "pantry")).attributes
    assert [i["name"] for i in pantry["expiring"]] == ["mælk"]

    await manager.async_check_expiring()
    await manager.async_check_expiring()  # samme dag: ingen ny besked
    assert len(created) == 1
    assert "mælk" in created[0].data["message"] and "i morgen" in created[0].data["message"]

    await hass.services.async_call(DOMAIN, "check_expiring", {}, blocking=True)  # tvungen
    assert len(created) == 2

    hass.config_entries.async_update_entry(setup, options={**setup.options, "expiry_days": -1})
    await hass.async_block_till_done()
    assert setup.runtime_data.expiring() == []


async def test_new_data_survives_a_restart(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    await manager.async_add_receipt(250.0, store="Netto")
    await manager.async_mark_cooked(manager.dinners[0].day)
    seen = dict(manager.prices.seen)
    assert seen

    await hass.config_entries.async_reload(setup.entry_id)
    await hass.async_block_till_done()
    again = setup.runtime_data
    assert again is not manager
    assert again.ledger.receipts[0].amount == 250.0
    assert again.ledger.meal_on(again.dinners[0].day) is not None
    assert set(again.prices.seen) == set(seen)


async def test_receipt_store_choices(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    manager = setup.runtime_data
    await manager.async_add_receipt(10.0, store="Bageren")
    stores = hass.states.get(economy_id(hass, setup)).attributes["stores"]
    # Tidligere butikker kommer før de almindelige kæder, og ingen står to gange
    assert stores.index("Bageren") < stores.index("Netto")
    assert len(stores) == len({s.casefold() for s in stores})
    assert "Aldi" not in stores  # lukket i Danmark
    hass.config_entries.async_update_entry(
        setup, options={**setup.options, "favorite_stores": ["Lidl"]}
    )
    await hass.async_block_till_done()
    assert setup.runtime_data.receipt_stores()[0] == "Lidl"
