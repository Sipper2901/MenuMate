"""Problemer under Reparationer. Filen er ens i alle syv apps."""

import json
import re
from datetime import timedelta
from importlib import import_module
from pathlib import Path

from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

ROOT = next(p for p in Path(__file__).parents if (p / "custom_components").is_dir())
APP = next((ROOT / "custom_components").glob("*/hub.py")).parent.name
problems = import_module(f"custom_components.{APP}.problems")


def shown(hass):
    return {key for domain, key in ir.async_get(hass).issues if domain == APP}


async def later(hass, freezer, hours):
    freezer.tick(timedelta(hours=hours))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_only_what_lasts_is_shown_and_it_goes_away_again(hass, freezer, caplog):
    entry = MockConfigEntry(domain=APP)
    entry.add_to_hass(hass)
    now = {}
    watch = problems.Problems(hass, entry, lambda: dict(now))
    now["price"] = (6, {"hours": 6})
    await later(hass, freezer, 1)
    await later(hass, freezer, 5)
    assert shown(hass) == set()
    now.clear()  # det gik over, så der tælles forfra
    await later(hass, freezer, 1)
    now["price"] = (6, {"hours": 6})
    await later(hass, freezer, 1)
    await later(hass, freezer, 5.9)
    assert shown(hass) == set()
    await later(hass, freezer, 0.2)
    assert shown(hass) == {"price"}
    now["phone:anna"] = (0, {"phone": "anna"})
    await later(hass, freezer, 1)
    issue = ir.async_get(hass).async_get_issue(APP, "phone:anna")
    assert issue.translation_key == "phone" and issue.translation_placeholders == {"phone": "anna"}
    watch.find = lambda: 1 / 0
    await later(hass, freezer, 1)
    assert "ZeroDivisionError" in caplog.text and len(shown(hass)) == 2
    watch.find = dict
    await later(hass, freezer, 1)
    assert shown(hass) == set()
    watch.find = lambda: {"price": (0, {})}
    watch.look()
    for unload in entry._on_unload:
        unload()
    assert shown(hass) == set()


async def test_phones_and_entities_that_are_gone(hass):
    async_mock_service(hass, "notify", "mobile_app_anna")
    hass.states.async_set("notify.bo", "unknown")
    chosen = ["mobile_app_anna", "notify.mobile_app_anna", "notify.bo", "mobile_app_mettes_mobil"]
    assert problems.phones(hass, chosen) == {
        "phone:mobile_app_mettes_mobil": (24, {"phone": "mettes mobil"})
    }
    hass.states.async_set("sensor.a", "unavailable")
    assert problems.entity(hass, "meter", "Vask", "sensor.a") == {}
    assert problems.entity(hass, "meter", "Vask", "") == {}
    assert list(problems.entity(hass, "meter", "Vask", "sensor.b")) == ["meter:sensor.b"]


def test_every_problem_has_a_text_in_both_languages():
    code = "\n".join(p.read_text() for p in (ROOT / "custom_components" / APP).glob("*.py"))
    da, en = (
        json.loads((ROOT / f"custom_components/{APP}/translations/{x}.json").read_text())["issues"]
        for x in ("da", "en")
    )
    names = lambda row: set(re.findall(r"{(\w+)}", row["title"] + row["description"]))  # noqa: E731
    assert da.keys() == en.keys() and "phone" in da
    for key in da:
        assert names(da[key]) == names(en[key]) and set(da[key]) == {"title", "description"}
        assert f'"{key}"' in code or key == "phone"
        assert da[key]["title"] and en[key]["description"]
