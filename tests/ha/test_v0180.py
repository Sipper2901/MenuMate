"""0.18.0: store stykker nævnes flere dage før, og kortet får tiderne."""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.menumate.engine.ai_output import Ingredient

from .test_v0150 import _attrs, _do, menu  # noqa: F401


@pytest.fixture
def evening(freezer):
    freezer.move_to(dt_util.now().replace(hour=18, minute=0, second=10))
    return freezer


async def test_a_big_roast_is_mentioned_days_before(hass, evening, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    sent = async_mock_service(hass, "persistent_notification", "create")
    last = max(manager.dinners, key=lambda d: d.day)
    today = dt_util.now().date()
    assert (last.day - today).days == 2
    roast = replace(last.dish, ingredients=(Ingredient("oksesteg", 1500, "g"),))
    manager.dinners = [replace(d, dish=roast) if d is last else d for d in manager.dinners]
    await _do(hass, "add_pantry_item", name="3 kg oksesteg (frost)")
    info = next(d for d in _attrs(hass)["dinners"] if d["date"] == last.day.isoformat())
    (row,) = info["thaw_info"]
    assert (row["hours"], row["take_out"], row["too_late"]) == (48, today.isoformat(), False)

    assert len(await manager.async_check_thaw()) == 1
    assert "2 døgn" in sent[0].data["message"] and "i morgen" not in sent[0].data["message"]
    # Næste aften nævnes den ikke igen
    evening.tick(timedelta(days=1))
    assert await manager.async_check_thaw() == [] and len(sent) == 1


async def test_too_late_gets_advice(hass, evening, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    sent = async_mock_service(hass, "persistent_notification", "create")
    tomorrow = dt_util.now().date() + timedelta(days=1)
    dinner = next(d for d in manager.dinners if d.day == tomorrow)
    roast = replace(dinner.dish, ingredients=(Ingredient("oksesteg", 1500, "g"),))
    manager.dinners = [replace(d, dish=roast) if d is dinner else d for d in manager.dinners]
    await _do(hass, "add_pantry_item", name="3 kg oksesteg (frost)")
    assert len(await manager.async_check_thaw()) == 1
    assert "koldt vand" in sent[0].data["message"]


async def test_pantry_shows_the_time(hass, setup) -> None:
    await _do(hass, "add_pantry_item", name="500 g hakket oksekød (frost), 1 kg ærter (frost)")
    items = next(
        s.attributes["items"] for s in hass.states.async_all("sensor") if "items" in s.attributes
    )
    assert {i["name"]: i["thaw_hours"] for i in items} == {"hakket oksekød": 24, "ærter": None}


async def test_editing_a_frozen_item_on_the_list_keeps_it_frozen(hass, setup) -> None:
    await _do(hass, "add_pantry_item", name="500 g hakket oksekød (frost), 1 kg porrer")
    registry = er.async_get(hass)
    todo = next(
        e.entity_id for e in registry.entities.values() if e.translation_key == "pantry_list"
    )
    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": todo, "item": "hakket oksekød", "rename": "300 g hakket oksekød"},
        blocking=True,
    )
    item = setup.runtime_data.pantry.get("hakket oksekød")
    assert item.frozen and item.amount == 300
    items = next(
        s.attributes["items"] for s in hass.states.async_all("sensor") if "items" in s.attributes
    )
    assert {i["name"]: i["use_first"] for i in items} == {"hakket oksekød": False, "porrer": True}
