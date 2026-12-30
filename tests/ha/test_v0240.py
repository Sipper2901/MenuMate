"""0.24.0 i Home Assistant: fra telefonens position til beskeden."""

from __future__ import annotations

import asyncio

import pytest
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.menumate import instore_ha
from custom_components.menumate.engine.instore import Place

from .test_v0150 import _attrs, _do, menu  # noqa: F401

SHOP = Place("s1", "REMA 1000", "REMA 1000, Testvej 1", 55.4500, 10.4000)
OTHER = Place("s2", "Netto", "Netto, Testvej 90", 55.4700, 10.4000)
IDA, BO = "person.ida", "person.bo"


def _at(hass, person: str, lat: float, lon: float = 10.4, state="not_home", **extra) -> None:
    hass.states.async_set(
        person,
        state,
        {
            "latitude": lat,
            "longitude": lon,
            "gps_accuracy": 20,
            "friendly_name": person.split(".")[1].title(),
            **extra,
        },
    )


@pytest.fixture
async def shopping(hass, menu, monkeypatch):  # noqa: F811
    monkeypatch.setattr(instore_ha, "ASK_DELAY", 0)
    phones = {
        IDA: async_mock_service(hass, "notify", "mobile_app_ida"),
        BO: async_mock_service(hass, "notify", "mobile_app_bo"),
    }
    for person in phones:
        _at(hass, person, 55.0, state="home")
    manager = menu.runtime_data
    manager.shops = [SHOP, OTHER]
    manager.shops_day = instore_ha.dt_util.now().date()
    manager.shops_key = manager._shops_id()
    for person in phones:
        name = person.split(".")[1]
        await _do(hass, "set_store_notice", person=person, phone=f"notify.mobile_app_{name}")
    await _do(hass, "set_store_notice", enabled=True)
    return manager, phones


async def _wait(hass, manager, person: str) -> bool:
    """Spring ventetiden over: er besøget i gang, så er tiden gået nu."""
    await hass.async_block_till_done()
    visit = manager._visits.get(person)
    return visit is not None and await manager.async_store_visit(person, visit[0])


async def test_only_the_one_in_the_store_gets_the_list(hass, shopping) -> None:
    manager, phones = shopping
    _at(hass, IDA, SHOP.latitude)
    assert await _wait(hass, manager, IDA) is True
    (sent,) = phones[IDA]
    assert sent.data["title"] == "🛒 REMA 1000" and "•" in sent.data["message"]
    assert phones[BO] == []
    # Samme butik igen lige efter: ingen ny besked. En anden butik: jo.
    _at(hass, IDA, 55.0)
    _at(hass, IDA, SHOP.latitude)
    assert await _wait(hass, manager, IDA) is False
    _at(hass, IDA, OTHER.latitude)
    assert await _wait(hass, manager, IDA) is True
    await manager.async_load()  # huskes over en genstart
    assert len(manager.store_told) == 2 and manager.shops == [SHOP, OTHER]


async def test_a_new_person_does_not_stop_the_shops(hass, shopping, monkeypatch) -> None:
    """Vælges der en til, mens butikkerne bliver hentet, bliver de hentet alligevel."""
    manager, _ = shopping
    manager.async_stop_stores()
    manager.shops, manager._shops_retry = [], 0.0
    gate, loads = asyncio.Event(), []

    async def load() -> None:
        loads.append(1)
        await gate.wait()
        manager.shops = [SHOP]

    monkeypatch.setattr(manager, "_load_shops", load)
    manager.watch_stores()
    await asyncio.sleep(0)
    await _do(hass, "set_store_notice", person=BO, phone="")
    gate.set()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert manager.shops == [SHOP] and len(loads) == 2


async def test_driving_past_gives_nothing(hass, shopping) -> None:
    manager, _ = shopping
    _at(hass, IDA, SHOP.latitude)
    await hass.async_block_till_done()
    visit = manager._visits[IDA]
    _at(hass, IDA, SHOP.latitude + 0.02)
    await hass.async_block_till_done()
    assert IDA not in manager._visits or manager._visits[IDA] is not visit
    assert await manager.async_store_visit(IDA, visit[0]) is False


async def test_home_work_and_an_empty_list_are_quiet(hass, shopping) -> None:
    manager, _ = shopping
    _at(hass, IDA, SHOP.latitude, state="home")
    assert await _wait(hass, manager, IDA) is False
    hass.states.async_set(
        "zone.arbejde", "0", {"latitude": SHOP.latitude, "longitude": 10.4, "radius": 100}
    )
    entry = manager.entry
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "store_skip_zones": ["zone.arbejde"]}
    )
    _at(hass, IDA, SHOP.latitude)
    assert manager._here(hass.states.get(IDA)) == []
    hass.config_entries.async_update_entry(entry, options={**entry.options, "store_skip_zones": []})


async def test_no_message_when_everything_is_bought(hass, shopping) -> None:
    manager, phones = shopping
    await manager.async_set_done([r.key for r in manager.rows()], True)
    _at(hass, IDA, SHOP.latitude)
    assert await _wait(hass, manager, IDA) is False and phones[IDA] == []


async def test_a_zone_around_the_store_is_enough(hass, shopping) -> None:
    manager, _ = shopping
    hass.states.async_set(
        "zone.indkob",
        "0",
        {"latitude": SHOP.latitude, "longitude": 10.4, "radius": 250, "friendly_name": "Indkøb"},
    )
    # Telefonens punkt er 220 m væk, men den er i zonen
    _at(hass, IDA, SHOP.latitude + 0.00198, state="Indkøb")
    assert await _wait(hass, manager, IDA) is True


async def test_near_a_store_the_phone_is_asked_once(hass, shopping) -> None:
    manager, phones = shopping
    _at(hass, IDA, SHOP.latitude + 0.006)  # ca. 670 m
    await manager._ask_tasks[IDA]
    await hass.async_block_till_done()
    assert [c.data["message"] for c in phones[IDA]] == ["request_location_update"]
    _at(hass, IDA, SHOP.latitude + 0.0061)
    await hass.async_block_till_done()
    assert len(phones[IDA]) == 1
    _at(hass, BO, 56.5)  # langt fra alle butikker
    await hass.async_block_till_done()
    assert phones[BO] == []


async def test_off_and_no_phone_means_no_listening(hass, shopping) -> None:
    manager, _ = shopping
    await _do(hass, "set_store_notice", person=BO, phone="")
    assert manager._store_watched == {IDA}
    state = _attrs(hass)["preferences"]["store_notice"]
    assert state["on"] and {p["name"]: p["phones"] for p in state["people"]}["Bo"] == []
    await _do(hass, "set_store_notice", enabled=False)
    assert manager._store_watched == frozenset() and manager._visits == {}
    with pytest.raises(ServiceValidationError):
        await _do(hass, "set_store_notice", person="person.ukendt", phone="notify.x")


async def test_try_now(hass, shopping) -> None:
    manager, phones = shopping
    await _do(hass, "test_store_notice")
    assert len(phones[IDA]) == len(phones[BO]) == 1
    assert manager.store_told == {}  # en prøve tæller ikke som et besøg


async def test_the_stores_are_fetched_around_home(hass, setup) -> None:
    manager = setup.runtime_data
    asked = []
    original = manager._provider.find_stores

    async def spy(location, radius, ids):
        asked.append((location, radius, ids))
        return await original(location, radius, ids)

    manager._provider.find_stores = spy
    await manager._load_shops()
    assert manager.shops and all(len(ids) == 1 for _, _, ids in asked)
    assert {loc for loc, _, _ in asked} == {manager.location}  # kun hjemmet, aldrig en person
