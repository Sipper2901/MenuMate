"""Beskedhjernen og ✨-menuen. Filen er ens i alle syv apps."""

import asyncio
from datetime import timedelta
from importlib import import_module
from pathlib import Path

import pytest
from homeassistant.core import CoreState
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

ROOT = next(p for p in Path(__file__).parents if (p / "custom_components").is_dir())
APP = next((ROOT / "custom_components").glob("*/hub.py")).parent.name
hub, mates, post = (import_module(f"custom_components.{APP}.{x}") for x in ("hub", "mates", "post"))
PHONE = "mobile_app_anna"
JPG = b"\xff\xd8\xff\xe0 foto"


@pytest.fixture
async def menu(hass):
    entry = MockConfigEntry(domain="test")
    entry.add_to_hass(hass)
    menu = await hub.attach(hass, entry)
    yield menu
    for unload in entry._on_unload or []:
        unload()


@pytest.fixture
def sent(hass):
    return async_mock_service(hass, "notify", PHONE)


def say(text, tag="", **more):
    return {"title": "App", "message": text, "data": {"tag": tag, **more}}


def quiet_now():
    now = dt_util.now()
    return {
        "quiet": True,
        "from": f"{now - timedelta(minutes=5):%H:%M}",
        "to": f"{now + timedelta(minutes=5):%H:%M}",
    }


async def test_everything_is_sent_at_once_until_someone_asks_for_quiet(hass, menu, sent):
    await post.send(hass, PHONE, say("Vasken er færdig"))
    assert [c.data["message"] for c in sent] == ["Vasken er færdig"]


async def test_quiet_at_night_gathers_but_smoke_gets_through(hass, menu, sent):
    await menu.brain.change(quiet_now())
    await post.send(hass, PHONE, say("Vasken er færdig", "a"))
    await post.send(hass, PHONE, say("Vasken er stadig færdig", "a"))  # afløser den første
    await post.send(hass, PHONE, say("Pakken er her", "b"))
    await post.send(hass, PHONE, say("Skal vasken starte?", "c", actions=[{"action": "x"}]))
    assert sent == []
    await post.send(hass, PHONE, say("Røg i køkkenet"), "now")
    assert [c.data["message"] for c in sent] == ["Røg i køkkenet"]
    await menu.brain.change({"quiet": False})
    assert len(sent) == 3
    both, asks = sent[1].data, sent[2].data
    assert "stadig færdig" in both["message"] and "Pakken" in both["message"]
    assert both["message"].count("•") == 2
    assert asks["data"]["actions"]  # knapperne må ikke forsvinde i en samlet besked
    assert menu.brain.waiting == {}


async def test_a_message_that_is_no_longer_true_is_not_sent_later(hass, menu, sent):
    await menu.brain.change(quiet_now())
    await post.send(hass, PHONE, say("Vinduet er åbent", "w"))
    await post.send(hass, PHONE, say(post.CLEAR, "w"))
    await menu.brain.change({"quiet": False})
    assert [c.data["message"] for c in sent] == [post.CLEAR]


async def test_wait_until_home_but_not_on_a_trip(hass, menu, sent, monkeypatch):
    monkeypatch.setattr(post, "phones", lambda _h: {"person.anna": PHONE})
    hass.states.async_set("person.anna", "not_home")
    await menu.brain.change({"home": True})
    await post.send(hass, PHONE, say("Skraldet skal ud"))
    assert sent == []
    hass.states.async_set("person.anna", "home")
    await menu.brain.flush()
    assert len(sent) == 1
    hass.states.async_set("person.anna", "not_home")
    await menu.leave_home(None)
    await post.send(hass, PHONE, say("Der er vand på gulvet"))
    assert len(sent) == 2


async def test_settings_from_outside_are_cleaned():
    assert post.clean({"quiet": "ja", "from": "25:99", "gather": 7}) == post.SETTINGS
    assert post.clean(None) == post.SETTINGS
    assert post.clean({"gather": 15, "to": "06:30"})["to"] == "06:30"


async def test_a_trip_pauses_every_app_and_starts_them_again(hass, menu):
    asked = []

    async def trip(on, back):
        asked.append((on, back))
        return ["Pauset" if on else "I gang"]

    def broken(on, back):
        raise RuntimeError

    mates.join(hass, "aaa", "A", "/a", trip=broken)  # en fejl i én app må ikke stoppe de andre
    mates.join(hass, "bbb", "B", "/b", trip=trip)
    back = dt_util.now().date() + timedelta(days=5)
    assert await menu.leave_home(back.isoformat()) == ["Pauset"]
    assert menu.trip["back"] == back.isoformat() and menu.brain.away
    with pytest.raises(hub.HubError):
        await menu.leave_home(None)
    menu.trip["back"] = dt_util.now().date().isoformat()
    await menu._minute(dt_util.now())  # hjemkomstdagen: af sig selv
    assert menu.trip is None and not menu.brain.away
    assert asked == [(True, back), (False, None)]


async def test_the_trip_ends_after_the_start_so_no_app_is_forgotten(hass, menu):
    asked = []
    mates.join(hass, "aaa", "A", "/a", trip=lambda on, back: asked.append(on))
    await menu.leave_home(None)
    menu.trip["back"] = dt_util.now().date().isoformat()
    hass.set_state(CoreState.starting)
    await menu._minute(dt_util.now())
    assert menu.trip and asked == [True]
    hass.set_state(CoreState.running)
    await menu._minute(dt_util.now())
    assert menu.trip is None and asked == [True, False]


async def test_coming_home_while_the_apps_are_pausing(hass, menu, hass_storage):
    begun, go, asked = asyncio.Event(), asyncio.Event(), []

    async def trip(on, back):
        asked.append(on)
        if on:
            begun.set()
            await go.wait()
        return ["Ja"]

    mates.join(hass, "aaa", "A", "/a", trip=trip)
    leaving = hass.async_create_task(menu.leave_home(None))
    await begun.wait()
    assert hass_storage[hub.KEY]["data"]["trip"]  # gemt, før alle er færdige
    home = hass.async_create_task(menu.home())
    await asyncio.sleep(0)
    go.set()
    assert await leaving == ["Ja"] and await home == ["Ja"]
    assert menu.trip is None and asked == [True, False]


async def test_messages_wait_for_a_phone_that_is_not_here_yet(hass, menu):
    await menu.brain.change(quiet_now())
    await post.send(hass, PHONE, say("Vasken er færdig"))
    await menu.brain.change({"quiet": False})  # efter en genstart kommer telefonen lidt senere
    assert menu.brain.waiting[PHONE]
    sent = async_mock_service(hass, "notify", PHONE)
    await menu.brain.flush()
    assert [c.data["message"] for c in sent] == ["Vasken er færdig"]
    assert not menu.brain.waiting


async def test_a_trip_needs_a_day_ahead(hass, menu):
    for wrong in ("2020-01-01", "i morgen"):
        with pytest.raises(hub.HubError):
            await menu.leave_home(wrong)
    assert menu.trip is None


async def test_a_no_with_a_reason_is_not_an_error(hass, menu, caplog):
    def no():
        raise ServiceValidationError("Der er ingen AI")

    def broken():
        raise RuntimeError("i stykker")

    mates.join(hass, "aaa", "A", "/a", no=no, broken=broken)
    assert await mates.call(hass, "aaa", "no") is None and "Traceback" not in caplog.text
    assert await mates.call(hass, "aaa", "broken") is None and "Traceback" in caplog.text


async def test_guests_reach_everyone(hass, menu):
    got = []
    mates.join(hass, "aaa", "A", "/a", party=lambda data: got.append(data) or ["Lys tændt"])
    with pytest.raises(hub.HubError):
        await menu.guests({"adults": 0})
    assert await menu.guests({"adults": 4, "children": "2"}) == ["Lys tændt"]
    assert got == [{"adults": 4, "children": 2, "tidy": True}]


async def test_today_is_sorted_and_setup_hides_what_is_done(hass, menu):
    rows = [
        {"id": "1", "text": "Senere", "level": "info"},
        {"id": "2", "text": "Nu", "level": "now"},
        {"id": "3", "text": ""},
    ]
    found = [
        {"id": "x", "icon": "x", "text": "Brug den", "done": False, "value": "hemmelig"},
        {"id": "y", "icon": "y", "text": "", "done": True},
    ]
    used = []
    mates.join(
        hass, "aaa", "A", "/a", today=lambda: rows, setup=lambda: found, use_setup=used.append
    )
    seen = menu.public(True)
    assert [r["text"] for r in seen["today"]] == ["Nu", "Senere"]
    mine = next(s for s in seen["setup"] if s["app"] == "aaa")
    assert [r["id"] for r in mine["rows"]] == ["x"] and mine["rows"][0]["value"] is None
    assert menu.public(False)["setup"] == []
    await menu.use_setup({"aaa": ["x"], "findes-ikke": ["z"]})
    assert used == [["x"]]


def test_the_answer_from_an_ai_is_cleaned():
    seen = hub.parse(
        'Her er den:\n```json\n{"kind":"bottle","name":" Aperol  70 cl ","shop":5}\n```'
    )
    assert seen["kind"] == "bottle" and seen["name"] == "Aperol 70 cl" and seen["shop"] == ""
    assert hub.parse({"kind": "rocket"})["kind"] == "other"
    for bad in ("", "ved ikke", "{", "[1]"):
        with pytest.raises(hub.HubError):
            hub.parse(bad)


async def test_a_photo_goes_to_the_app_that_can_use_it(hass, menu):
    seen = hub.parse({"kind": "bottle", "name": "Aperol & co"})
    assert menu.goes(seen)[0]["missing"]
    mates.join(hass, "barmate", "BarMate", "/barmate")
    assert menu.goes(seen)[0] == {"kind": "bottle", "app": "barmate", "name": "BarMate"}
    assert (await menu.place(seen))["url"] == "/barmate?new=Aperol%20%26%20co"
    with pytest.raises(hub.HubError):
        await menu.place({"kind": "parcel"})  # PostMate er her ikke


async def test_a_receipt_is_handed_over_once(hass, menu):
    got = []

    async def receipt(photo, ending):
        got.append((photo, ending))
        return {"did": "Læser den"}

    mates.join(hass, "menumate", "MenuMate", "", receipt=receipt)
    menu.photo = (JPG, "jpg")
    assert await menu.place({"kind": "food_receipt"}) == {"did": "Læser den"}
    assert got == [(JPG, "jpg")]
    with pytest.raises(hub.HubError):
        await menu.place({"kind": "food_receipt"})


async def test_scan_says_why_when_it_can_not(hass, menu):
    with pytest.raises(hub.HubError, match="photo"):
        await menu.scan(b"GIF89a")
    with pytest.raises(hub.HubError, match="no_ai"):
        await menu.scan(JPG)
