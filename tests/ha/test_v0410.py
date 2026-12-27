"""0.41.0: ure, stemmer, stregkoder, prisvagt og ugens opgørelse i Home Assistant."""

from __future__ import annotations

from datetime import timedelta

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    async_capture_events,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.menumate.engine.pantry import PantryItem

from ..fakes import FakeProvider
from .test_integration import entity_id
from .test_v0150 import _do, menu  # noqa: F401

PHONE = "notify.mobile_app_telefon"
CODE = "3017620422003"
OFF = f"https://world.openfoodfacts.org/api/v2/product/{CODE}.json"


@pytest.fixture
def phone(hass, setup):
    return async_mock_service(hass, "notify", "mobile_app_telefon")


async def _ask(hass, service, **data):
    return await hass.services.async_call(
        "menumate", service, data, blocking=True, return_response=True
    )


async def test_a_timer_rings_flashes_and_tells(hass, setup, phone, monkeypatch):
    manager = setup.runtime_data
    monkeypatch.setattr("custom_components.menumate.smart_ha.LIGHTS_BACK", 0)
    manager._set_options(notify_target=[PHONE])
    await hass.async_block_till_done()
    manager = setup.runtime_data
    manager._set_options(timer_lights=["light.a", "light.b", "light.vaek"])
    await hass.async_block_till_done()
    assert setup.runtime_data is manager  # valget må ikke genindlæse MenuMate midt i maden
    hass.states.async_set("light.a", "on")
    hass.states.async_set("light.b", "off")
    on = async_mock_service(hass, "light", "turn_on")
    off = async_mock_service(hass, "light", "turn_off")
    events = async_capture_events(hass, "menumate_timer_finished")
    await _do(hass, "start_timer", minutes=10, name="Pasta")
    assert len(manager.timers) == 1
    assert hass.states.get(entity_id(hass, setup, "menu")).attributes["timers"]
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=9))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert events == []
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=10, seconds=2))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert [e.data["name"] for e in events] == ["Pasta"] and manager.timers == []
    assert on[0].data == {"entity_id": ["light.a", "light.b"], "flash": "long"}
    assert off[0].data == {"entity_id": ["light.b"]}
    assert phone[0].data["message"] == "Pasta"


async def test_a_timer_survives_a_restart_and_can_be_stopped(hass, setup, phone):
    await _do(hass, "start_timer", minutes=10, name="Ris")
    await _do(hass, "start_timer", minutes=20)
    await hass.config_entries.async_reload(setup.entry_id)
    await hass.async_block_till_done()
    manager = setup.runtime_data
    assert [t["name"] for t in manager.timers] == ["Ris", ""]
    events = async_capture_events(hass, "menumate_timer_finished")
    await _do(hass, "stop_timer", id=manager.timers[0]["id"])
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=21))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert [e.data["name"] for e in events] == [""]


async def test_the_family_votes(hass, setup, phone):
    hass.config_entries.async_update_entry(
        setup, options={**setup.options, "dinners": 2, "pool_factor": 2}
    )
    await hass.async_block_till_done()
    manager = setup.runtime_data
    manager._provider = FakeProvider()
    await _do(hass, "generate_plan")
    dinner = manager.dinners[0]
    other = manager.votes_state()["days"][dinner.day.isoformat()]["rows"][1]["dish"]
    day = dinner.day.isoformat()
    await _do(hass, "vote", date=day, dish=other, person="Emil", vote="up")
    await _do(hass, "vote", date=day, dish=other, person="p1", vote="up")
    await _do(hass, "vote", date=day, dish=dinner.dish.name, person="Emil", vote="down")
    state = manager.votes_state()["days"][day]
    assert state["winner"] == other and state["rows"][1]["up"] == ["Emil", "Simon"]
    await _do(hass, "vote", date=day, dish=other, person="Emil", vote="none")
    assert manager.votes_state()["days"][day]["rows"][1]["up"] == ["Simon"]
    with pytest.raises(ServiceValidationError):
        await _do(hass, "vote", date=day, dish=other, person="Naboen", vote="up")
    with pytest.raises(ServiceValidationError):
        await _do(hass, "vote", date=day, dish="Østers", person="Emil", vote="up")
    await _do(hass, "use_alternative", date=day, dish=other)
    assert manager.votes_state()["days"][day]["rows"][0]["dish"] == other


async def test_an_approved_menu_is_locked(hass, menu, phone):  # noqa: F811
    manager = menu.runtime_data
    manager._set_options(approve_first=True)
    await hass.async_block_till_done()
    manager = menu.runtime_data
    dinner = manager.dinners[0]
    await _do(hass, "approve_menu", approved=True)
    assert manager.votes_state()["closed"]
    with pytest.raises(ServiceValidationError, match="godkendt"):
        await _do(
            hass, "vote", date=dinner.day.isoformat(), dish=dinner.dish.name,
            person="Emil", vote="up",
        )  # fmt: skip


async def test_asking_for_votes_opens_the_dashboard(hass, menu, phone):  # noqa: F811
    await _do(hass, "ask_for_votes", phones=[PHONE], path="/lovelace/mad")
    assert phone[0].data["data"]["url"] == "/lovelace/mad"
    assert menu.runtime_data.dinners[0].dish.name in phone[0].data["message"]
    await _do(hass, "ask_for_votes", phones=[PHONE], path="//ond.example")
    assert "data" not in phone[1].data
    with pytest.raises(ServiceValidationError):
        await _do(hass, "ask_for_votes", phones=["notify.ukendt"])


async def test_a_scanned_item_is_remembered(hass, setup, aioclient_mock):
    manager = setup.runtime_data
    aioclient_mock.get(OFF, json={"product": {"product_name": "Nutella", "quantity": "400 g"}})
    found = await _ask(hass, "find_barcode", code=CODE)
    assert (found["name"], found["amount"]) == ("Nutella", "400 g")
    assert "MenuMate/" in aioclient_mock.mock_calls[0][3]["User-Agent"]
    await _do(hass, "add_scanned_item", code=CODE, name="nøddecreme", amount="350 g")
    item = manager.pantry.find("nøddecreme")
    assert item.base_amount().value == pytest.approx(0.35)
    found = await _ask(hass, "find_barcode", code=CODE)
    assert (found["source"], found["name"]) == ("own", "nøddecreme")
    assert aioclient_mock.call_count == 1  # I kender den nu, så nettet spørges ikke
    with pytest.raises(ServiceValidationError):
        await _ask(hass, "find_barcode", code="1234567890123")


async def test_the_lookup_can_be_off_and_can_fail(hass, setup, aioclient_mock):
    aioclient_mock.get(OFF, exc=TimeoutError())
    assert (await _ask(hass, "find_barcode", code=CODE))["name"] == ""
    setup.runtime_data._set_options(barcode_lookup=False)
    await hass.async_block_till_done()
    assert (await _ask(hass, "find_barcode", code=CODE))["name"] == ""
    assert aioclient_mock.call_count == 1


async def test_the_price_watch_tells_once(hass, setup, phone, monkeypatch):
    from ..test_v0410 import book, offer

    manager = setup.runtime_data
    today = dt_util.now().date()
    manager._set_options(
        price_watch=True, notify_target=[PHONE], favorite_items=[{"name": "kaffe", "always": False}]
    )
    await hass.async_block_till_done()
    cheap = offer(start=today, end=today)
    monkeypatch.setattr(
        "custom_components.menumate.smart_ha.find_bargains",
        lambda names, offers, prices, day: __import__(
            "custom_components.menumate.engine.smart", fromlist=["x"]
        ).find_bargains(names, {"kaffe": [cheap]}, _fresh(book(), today), day),
    )
    first = await _ask(hass, "check_bargains")
    assert first["bargains"][0]["percent"] == 40
    assert "Kaffe: 30,00 kr. i Netto (40 % under normalprisen)" in phone[0].data["message"]
    price = hass.states.get(entity_id(hass, setup, "shopping_total"))
    assert price.attributes["bargains"][0]["store"] == "Netto"
    await _do(hass, "check_bargains")
    assert len(phone) == 1  # samme tilbud nævnes ikke igen


def _fresh(prices, today):
    for entry in prices.seen.values():
        entry.regular_seen = today
    return prices


async def test_food_used_before_it_expires_is_rescued(hass, menu, phone):  # noqa: F811
    manager = menu.runtime_data
    dinner = next(d for d in manager.dinners if d.day >= dt_util.now().date())
    name = dinner.dish.ingredients[0].match_name
    manager.pantry.add(PantryItem(name=name, amount=5, unit="kg", expires=dinner.day))
    await _do(hass, "mark_cooked", date=dinner.day.isoformat())
    assert [r["name"] for r in manager.rescued] == [name]
    await _do(hass, "mark_cooked", date=dinner.day.isoformat(), cooked=False)
    assert manager.rescued == []


async def test_the_report_is_sent_when_it_is_on(hass, setup, phone):
    manager = setup.runtime_data
    await _do(hass, "add_receipt", amount=250)
    manager._set_options(notify_target=[PHONE])
    await hass.async_block_till_done()
    await setup.runtime_data.async_send_report()
    assert phone == []
    setup.runtime_data._set_options(week_report=True)
    await setup.runtime_data.async_send_report()
    assert "Brugt på mad: 250 kr." in phone[0].data["message"]
