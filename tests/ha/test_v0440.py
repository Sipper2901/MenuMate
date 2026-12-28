"""0.44.0: en flaske fra BarMate til dagens ret."""

from __future__ import annotations

import asyncio

import pytest
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import ServiceValidationError

from .test_integration import entity_id
from .test_v0150 import _do, menu  # noqa: F401


@pytest.fixture
def bar(hass):
    """En bar med det, MenuMate bruger af BarMate."""
    calls = []

    async def use_bottle(call):
        calls.append(("use", dict(call.data)))
        await asyncio.sleep(0)
        if call.data["bottle"] == "ukendt":
            raise ServiceValidationError("Den flaske står ikke i baren.")
        used = call.data.get("cl", 75)
        return {"id": "a", "name": "Chablis", "used": used, "left": 0, "log": f"l{len(calls)}"}

    async def put_back(call):
        calls.append(("back", dict(call.data)))
        return {"done": True}

    for name, handler in (("use_bottle", use_bottle), ("put_back", put_back)):
        hass.services.async_register(
            "barmate", name, handler, supports_response=SupportsResponse.OPTIONAL
        )
    return calls


def _shown(hass, entry, day):
    dinners = hass.states.get(entity_id(hass, entry, "menu")).attributes["dinners"]
    return next(d["bottle"] for d in dinners if d["date"] == day)


async def test_a_bottle_is_used_remembered_and_put_back(hass, menu, bar):  # noqa: F811
    dinner = menu.runtime_data.dinners[0]
    day = dinner.day.isoformat()
    assert _shown(hass, menu, day) is None
    await _do(hass, "use_bottle", date=day, bottle="a", cl=30)
    await hass.async_block_till_done()
    assert bar == [("use", {"bottle": "a", "cl": 30.0})]
    chosen = {"name": "Chablis", "cl": 30.0, "dish": dinner.dish.name}
    assert _shown(hass, menu, day) == chosen
    with pytest.raises(ServiceValidationError):
        await _do(hass, "use_bottle", date=day, bottle="a")
    assert len(bar) == 1
    await hass.config_entries.async_reload(menu.entry_id)
    await hass.async_block_till_done()
    assert _shown(hass, menu, day) == chosen
    await _do(hass, "undo_bottle", date=day)
    await _do(hass, "undo_bottle", date=day)
    await hass.async_block_till_done()
    assert bar[1:] == [("back", {"log": "l1"})]
    assert _shown(hass, menu, day) is None


async def test_two_taps_take_one_bottle(hass, menu, bar):  # noqa: F811
    day = menu.runtime_data.dinners[0].day.isoformat()
    taps = [_do(hass, "use_bottle", date=day, bottle="a") for _ in range(2)]
    done = await asyncio.gather(*taps, return_exceptions=True)
    assert [type(x) for x in done] == [type(None), ServiceValidationError]
    assert len(bar) == 1


async def test_errors_leave_nothing_behind(hass, menu, bar):  # noqa: F811
    manager = menu.runtime_data
    day = manager.dinners[0].day.isoformat()
    with pytest.raises(ServiceValidationError):
        await _do(hass, "use_bottle", date=day, bottle="ukendt")
    with pytest.raises(ServiceValidationError):
        await _do(hass, "use_bottle", date="2020-01-01", bottle="a")
    assert manager.bottles == {}
    await _do(hass, "use_bottle", date=day, bottle="a")
    for name in ("use_bottle", "put_back"):
        hass.services.async_remove("barmate", name)
    with pytest.raises(ServiceValidationError):
        await _do(hass, "undo_bottle", date=day)
    assert day in manager.bottles  # kan stadig fortrydes, når BarMate er tilbage


async def test_no_barmate(hass, menu):  # noqa: F811
    day = menu.runtime_data.dinners[0].day.isoformat()
    with pytest.raises(ServiceValidationError):
        await _do(hass, "use_bottle", date=day, bottle="a")
