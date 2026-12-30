"""Sundhedstjekket i ✨-menuen. Filen er ens i alle syv apps."""

import time
from datetime import timedelta
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace

import pytest
from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

ROOT = next(p for p in Path(__file__).parents if (p / "custom_components").is_dir())
APP = next((ROOT / "custom_components").glob("*/hub.py")).parent.name
health, hub, problems = (
    import_module(f"custom_components.{APP}.{x}") for x in ("health", "hub", "problems")
)
NAME = hub.NAMES[APP]
PHONE = "mobile_app_anna"


@pytest.fixture
async def menu(hass, tmp_path, monkeypatch):
    (tmp_path / ".storage").mkdir()
    monkeypatch.setattr(hass.config, "config_dir", str(tmp_path))
    hass.config.language = "da"
    entry = MockConfigEntry(domain="test")
    entry.add_to_hass(hass)
    menu = await hub.attach(hass, entry)
    yield menu
    for unload in entry._on_unload or []:
        unload()


def app(hass, state=ConfigEntryState.LOADED, **more):
    entry = MockConfigEntry(domain=APP, state=state, **more)
    entry.add_to_hass(hass)
    return entry


def end(*entries):
    for entry in entries:
        for unload in entry._on_unload or []:
            unload()


def lines(rows, state):
    return [r["text"] for r in rows if r["state"] == state]


async def test_a_healthy_home(hass, menu):
    app(hass)
    hass.states.async_set("ai_task.gemini", "unknown", {"friendly_name": "Gemini"})
    menu.kept = [{"name": "x", "day": dt_util.now().date().isoformat(), "size": 1}]
    rows = await health.look(menu, hub.NAMES)
    assert lines(rows, "bad") == []
    good = lines(rows, "ok")
    assert good == [NAME, "AI'en er klar", "Ugentlig backup", "Der kan gemmes på disken",
                    "Ingen fejl i loggen"]  # fmt: skip
    assert not list(Path(hass.config.path(".storage")).glob(".mates*"))  # prøvefilen er væk
    hass.config.language = "en"
    assert "No errors in the log" in lines(await health.look(menu, hub.NAMES), "ok")


async def test_everything_that_can_be_wrong_comes_first(hass, menu, monkeypatch):
    entry = app(hass)
    gone = {"phone:mobile_app_bo": (24, {"phone": "bo"})}
    problems.Problems(hass, entry, lambda: gone)
    app(hass, ConfigEntryState.SETUP_ERROR, reason="Filen er i stykker")
    app(
        hass, ConfigEntryState.NOT_LOADED, disabled_by=ConfigEntryDisabler.USER
    )  # den er slået fra med vilje
    hass.states.async_set("ai_task.gemini", "unavailable", {"friendly_name": "Gemini"})
    old = (dt_util.now().date() - timedelta(days=16)).isoformat()
    menu.kept = [{"name": "x", "day": old, "size": 1}]
    menu.brain.waiting = {PHONE: [{"at": "x"}]}
    now = time.time()
    rows = ((".x", "ERROR", now), ("", "WARNING", now), ("", "ERROR", 5), ("er", "ERROR", now))
    log = [
        {
            "name": f"custom_components.{APP}{end}",
            "level": level,
            "timestamp": at,
            "message": ["Av"],
        }
        for end, level, at in rows
    ]
    hass.data["system_log"] = SimpleNamespace(records=SimpleNamespace(to_list=lambda: log))
    monkeypatch.setattr(health, "disk", lambda folder: (5, True))
    rows = await health.look(menu, hub.NAMES)
    bad = lines(rows, "bad")
    assert f"{NAME} kører ikke" in bad and f"{NAME} kan ikke sende til bo" in bad
    assert {"AI'en Gemini svarer ikke", "Ugentlig backup", "Disken er næsten fuld"} <= set(bad)
    assert bad.count(f"Fejl i loggen fra {NAME}") == 1 and len(bad) == 6
    assert [r["state"] for r in rows[:6]] == ["bad"] * 6
    assert lines(rows, "info")[-1] == "Beskeder, der venter: 1"
    end(entry)
    hass.data["system_log"] = None  # ser loggen anderledes ud, er det ikke vores fejl
    monkeypatch.setattr(health, "disk", lambda folder: (0, False))
    menu.bad = "disk"
    bad = lines(await health.look(menu, hub.NAMES), "bad")
    assert {"Der kan ikke gemmes på disken", "Den sidste backup lykkedes ikke"} <= set(bad)


async def test_a_full_disk_is_said_by_one_app(hass, menu, monkeypatch):
    entries = app(hass), MockConfigEntry(domain="zzz")
    watch, other = (problems.Problems(hass, entry, dict) for entry in entries)
    monkeypatch.setattr(health, "disk", lambda folder: (5, True))
    await health.check_disk(hass)
    assert list(watch.now()) == ["disk"] and other.now() == {}
    watch.look()
    assert list(watch.lasting()) == ["disk"]
    monkeypatch.setattr(health, "disk", lambda folder: (10**12, True))
    await health.check_disk(hass)
    watch.look()
    assert watch.now() == {} and watch.lasting() == {}
    end(*entries)
    assert hass.data[problems.KEY] == {}


async def test_the_disk_itself(tmp_path):
    free, works = health.disk(str(tmp_path))
    assert free > 0 and works and not list(tmp_path.iterdir())
    assert health.disk(str(tmp_path / "findes ikke")) == (0, False)


async def test_what_lasts_is_told_once(hass, menu, freezer):
    sent = async_mock_service(hass, "notify", PHONE)
    app(hass, ConfigEntryState.SETUP_ERROR)
    await menu.tell_wrong()
    assert sent == []  # ingen har bedt om det
    menu.alarm = [PHONE]
    await menu.tell_wrong()
    assert f"• {NAME} kører ikke" in sent[0].data["message"]
    await menu.tell_wrong()
    assert len(sent) == 1
    menu.bad = "disk"
    await menu.tell_wrong()
    assert sent[1].data["message"] == "• Den sidste backup lykkedes ikke"
    menu.bad = ""
    await menu.tell_wrong()
    menu.bad = "disk"  # den er kommet tilbage
    await menu.tell_wrong()
    assert len(sent) == 3
    freezer.move_to(dt_util.now().replace(hour=9, minute=1, second=7) + timedelta(days=1))
    menu.alarmed = []
    await menu._minute(dt_util.utcnow())
    assert len(sent) == 4


async def test_the_screen(hass, menu, hass_ws_client, hass_admin_user):
    async_mock_service(hass, "notify", PHONE)
    menu.alarm = [PHONE]
    assert await async_setup_component(hass, "websocket_api", {})
    client = await hass_ws_client(hass)

    async def do(action, data):
        await client.send_json_auto_id({"type": "mates/do", "action": action, "data": data})
        return await client.receive_json()

    assert (await do("health", {}))["result"]["rows"]
    assert (await do("alarm", {"phones": [PHONE, PHONE, "ukendt"]}))["success"]
    assert menu.alarm == [PHONE] and menu.public(True)["alarm"] == [PHONE]
    assert menu.public(False)["alarm"] is None and menu.public(False)["phones"] == []
    assert (await do("alarm", {"phones": []}))["success"] and menu.alarm == []
    hass_admin_user.groups = []
    assert (await do("health", {}))["error"]["code"] == "admin"
