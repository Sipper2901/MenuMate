"""0.15.0: tø op-besked, ret fra køleskabet og hvem der laver mad."""

from __future__ import annotations

import json
from datetime import timedelta

import pytest
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine.pantry import PantryItem

from ..fakes import FakeProvider, dish_json


async def _do(hass: HomeAssistant, service: str, **data) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)


@pytest.fixture
async def menu(hass: HomeAssistant, setup: MockConfigEntry) -> MockConfigEntry:
    await _do(hass, "generate_plan", start_date=dt_util.now().date().isoformat())
    return setup


def _day(manager, dish: str) -> str:
    return next(d.day.isoformat() for d in manager.dinners if d.dish.name.startswith(dish))


async def _tomorrow_is(hass, manager, dish: str) -> str:
    tomorrow = (dt_util.now().date() + timedelta(days=1)).isoformat()
    if _day(manager, dish) != tomorrow:
        await _do(hass, "swap_dishes", date=_day(manager, dish), other_date=tomorrow)
    return tomorrow


# --- tø op ------------------------------------------------------------------------------------


async def test_thaw_reminder_the_evening_before(hass, menu) -> None:
    manager = menu.runtime_data
    phone = async_mock_service(hass, "notify", "phone")
    hass.config_entries.async_update_entry(
        menu, options={**menu.options, "notify_target": ["notify.phone"]}
    )
    await hass.async_block_till_done()
    manager = menu.runtime_data
    tomorrow = await _tomorrow_is_after_reload(hass, manager)

    assert await manager.async_check_thaw() == []  # intet i fryseren
    await _do(hass, "add_pantry_item", name="2 kg hakket svinekød (frost), 1 kg kartofler på frost")
    item = manager.pantry.get("hakket svinekød")
    assert item.frozen and item.amount == 2
    thaw = next(d for d in _attrs(hass)["dinners"] if d["date"] == tomorrow)["thaw"]
    assert len(thaw) == 1 and thaw[0].endswith("hakket svinekød")  # grønt skal ikke tø op

    assert len(await manager.async_check_thaw()) == 1
    assert "hakket svinekød til i morgen: Frikadeller" in phone[0].data["message"]
    assert await manager.async_check_thaw() == [] and len(phone) == 1  # kun én gang om dagen
    [row] = manager.mate_night()  # og på godnat-siden i ✨-menuen
    assert row["note"].startswith("Frikadeller") and "hakket svinekød op af" in row["text"]
    await _do(hass, "check_thaw")
    assert len(phone) == 2


async def _tomorrow_is_after_reload(hass, manager) -> str:
    manager._provider = FakeProvider()
    return await _tomorrow_is(hass, manager, "Frikadeller")


def _attrs(hass) -> dict:
    return next(
        s.attributes for s in hass.states.async_all("sensor") if "preferences" in s.attributes
    )


async def test_freezing_removes_the_short_expiry_and_keeps_through_saving(hass, setup) -> None:
    manager = setup.runtime_data
    soon = dt_util.now().date() + timedelta(days=3)
    await _do(hass, "add_pantry_item", name="hakket oksekød", amount=300, unit="g", expires=soon)
    await _do(hass, "update_pantry_item", name="hakket oksekød", frozen=True)
    item = manager.pantry.get("hakket oksekød")
    assert item.frozen and item.expires is None
    # Køb mere: det friske køds korte holdbarhed gælder ikke det, der ligger i fryseren
    manager.pantry.add(PantryItem("hakket oksekød", 0.5, "kg", expires=soon))
    item = manager.pantry.get("hakket oksekød")
    assert item.frozen and item.expires is None and item.amount == pytest.approx(0.8)
    assert PantryItem.from_dict(item.to_dict()) == item


async def test_thaw_can_be_switched_off(hass, menu) -> None:
    manager = menu.runtime_data
    await _tomorrow_is(hass, manager, "Frikadeller")
    await _do(hass, "add_pantry_item", name="1 kg hakket svinekød", frozen=True)
    manager.entry.runtime_data = manager
    hass.config_entries.async_update_entry(menu, options={**menu.options, "thaw_reminder": False})
    await hass.async_block_till_done()
    assert await menu.runtime_data.async_check_thaw() == []


# --- hvem laver mad ----------------------------------------------------------------------------


async def test_cook_is_off_by_default(hass, menu) -> None:
    manager = menu.runtime_data
    today = dt_util.now().date()
    assert _attrs(hass)["preferences"]["cooks"] == {"on": False}
    with pytest.raises(ServiceValidationError):
        await _do(hass, "set_cook", date=today.isoformat(), person="Simon")
    assert manager.cook_name(today) is None


async def test_cook_for_a_day_and_every_week(hass, menu) -> None:
    manager = menu.runtime_data
    today = dt_util.now().date()
    await _do(hass, "set_cook_options", enabled=True)
    await _do(hass, "set_cook", date=today.isoformat(), person="Emil", every_week=True)
    assert manager.cook_name(today) == "Emil"
    assert manager.cook_name(today + timedelta(days=7)) == "Emil"
    assert manager.cook_name(today + timedelta(days=1)) is None
    await _do(hass, "set_cook", date=today.isoformat(), person="simone")
    assert manager.cook_name(today) == "Simone"
    assert _attrs(hass)["dinners"][0]["cook"] == "Simone"
    await _do(hass, "set_cook", date=today.isoformat(), person="")
    assert manager.cook_name(today) is None  # ingen i dag, men stadig Emil i næste uge
    assert manager.cook_name(today + timedelta(days=7)) == "Emil"
    with pytest.raises(ServiceValidationError):
        await _do(hass, "set_cook", date=today.isoformat(), person="Ukendt")
    await _do(hass, "set_cook_options", enabled=False)
    assert manager.cook_name(today + timedelta(days=7)) is None


async def test_start_message_goes_to_the_cook(hass, menu) -> None:
    manager = menu.runtime_data
    usual = async_mock_service(hass, "persistent_notification", "create")
    phone = async_mock_service(hass, "notify", "mobile_app_emil")
    today = dt_util.now().date()
    await _do(hass, "set_cook_options", enabled=True, person="Emil", phone="mobile_app_emil")
    await _do(hass, "set_cook", date=today.isoformat(), person="Emil")
    await _do(hass, "set_dinner_time", time="18:00")
    at = dt_util.now().replace(hour=17, minute=45)
    assert await manager.async_check_start(at)
    assert len(phone) == 1 and phone[0].data["message"].startswith("Emil laver mad.")
    assert usual == []


async def test_cook_survives_restart(hass, menu) -> None:
    today = dt_util.now().date()
    await _do(hass, "set_cook_options", enabled=True)
    await _do(hass, "set_cook", date=today.isoformat(), person="Simon")
    await hass.config_entries.async_reload(menu.entry_id)
    await hass.async_block_till_done()
    assert menu.runtime_data.cook_name(today) == "Simon"


# --- ret fra køleskabet --------------------------------------------------------------------------


def _ai(hass: HomeAssistant, *dishes: dict) -> list:
    return async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"conversation_id": "x", "data": json.dumps({"dishes": list(dishes)})},
        supports_response=SupportsResponse.ONLY,
    )


def _row(name: str, amount: float, unit: str) -> dict:
    return {"name": name, "amount": amount, "unit": unit}


PASTA = dish_json(
    "Pasta med kylling",
    25,
    [_row("kyllingebryst", 400, "g"), _row("pasta", 400, "g"), _row("fløde", 2, "dl")],
)
STEW = dish_json(
    "Kyllingegryde med porre",
    30,
    [_row("kyllingebryst", 400, "g"), _row("porre", 2, "stk"), _row("salt", 1, "tsk")],
)


async def test_fridge_dish_picks_the_one_with_least_to_buy(hass, menu) -> None:
    manager = menu.runtime_data
    before = [d.dish.name for d in manager.dinners]
    calls = _ai(hass, PASTA, STEW)
    await _do(hass, "add_pantry_item", name="4 stk porre")
    await _do(hass, "fridge_dish", items="1 kg kyllingebryst")
    prompt = calls[0].data["instructions"]
    assert "kyllingebryst (1 kg)" in prompt and "porre" in prompt
    fridge = _attrs(hass)["fridge"]
    assert fridge["dish"] == "Kyllingegryde med porre" and fridge["missing"] == []
    assert not any(i["missing"] for i in fridge["ingredients"])
    assert [d.dish.name for d in manager.dinners] == before  # ugens menu er den samme

    await _do(hass, "fridge_dish_save")
    assert manager.find_recipe("Kyllingegryde med porre") is not None
    await _do(hass, "fridge_dish_done")
    assert _attrs(hass)["fridge"] is None
    left = manager.pantry.get("porre")
    assert left is None or left.amount < 4


async def test_fridge_dish_missing_items_go_on_the_list(hass, setup) -> None:
    manager = setup.runtime_data
    _ai(hass, PASTA)
    await _do(hass, "add_pantry_item", name="1 kg pasta")
    await _do(hass, "fridge_dish", items="kyllingebryst", use_pantry=False)
    texts = [m["text"] for m in _attrs(hass)["fridge"]["missing"]]
    assert any("pasta" in x for x in texts) and any("fløde" in x for x in texts)
    assert not any("kylling" in x for x in texts)
    assert all(m["price"] > 0 for m in _attrs(hass)["fridge"]["missing"])
    await _do(hass, "fridge_dish_to_list")
    assert manager.manual_items == texts
    # Gemt og læst ind igen
    await hass.config_entries.async_reload(setup.entry_id)
    await hass.async_block_till_done()
    assert _attrs(hass)["fridge"]["dish"] == "Pasta med kylling"


async def test_fridge_dish_another_suggestion_avoids_the_first(hass, setup) -> None:
    calls = _ai(hass, PASTA, STEW)
    await _do(hass, "fridge_dish", items="kyllingebryst, porre")
    first = _attrs(hass)["fridge"]["dish"]
    await _do(hass, "fridge_dish", items="kyllingebryst, porre")
    assert _attrs(hass)["fridge"]["dish"] != first
    assert first in calls[-1].data["instructions"]


async def test_fridge_dish_needs_something_to_use(hass, setup) -> None:
    with pytest.raises(ServiceValidationError):
        await _do(hass, "fridge_dish")
    with pytest.raises(ServiceValidationError):
        await _do(hass, "fridge_dish_to_list")


async def test_failed_suggestion_keeps_the_old_one(hass, setup) -> None:
    _ai(hass, PASTA)
    await _do(hass, "fridge_dish", items="kyllingebryst")
    _ai(hass)
    with pytest.raises(ServiceValidationError):
        await _do(hass, "fridge_dish", items="torsk")
    assert _attrs(hass)["fridge"]["dish"] == "Pasta med kylling"


@pytest.mark.parametrize(
    ("source", "inside", "outside"),
    [
        ("both", ["kyllingebryst", "porre"], []),
        ("fridge", ["porre"], ["kyllingebryst"]),
        ("freezer", ["kyllingebryst"], []),
    ],
)
async def test_fridge_dish_from_the_chosen_place(hass, setup, source, inside, outside) -> None:
    calls = _ai(hass, STEW)
    await _do(hass, "add_pantry_item", name="1 kg kyllingebryst (frost), 4 stk porre")
    await _do(hass, "fridge_dish", source=source)
    prompt = calls[0].data["instructions"]
    first = next(line for line in prompt.splitlines() if "skal bruges først" in line)
    assert all(x in first for x in inside) and not any(x in prompt for x in outside)
    fridge = _attrs(hass)["fridge"]
    assert fridge["source"] == source and fridge["missing"] == []
    assert fridge["thaw"][0]["text"].endswith("kyllingebryst")
    assert fridge["thaw"][0]["hours"] == 24  # skal tø op, før man går i gang
    if source == "freezer":
        assert "porre" not in first and "I skabet har vi også: porre" in prompt


async def test_empty_freezer_is_explained(hass, setup) -> None:
    await _do(hass, "add_pantry_item", name="4 stk porre")
    with pytest.raises(ServiceValidationError, match="fryseren"):
        await _do(hass, "fridge_dish", source="freezer")
