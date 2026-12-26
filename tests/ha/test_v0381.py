"""0.38.1 i Home Assistant: to mængder af den samme vare kan rettes hver for sig."""

from __future__ import annotations

import pytest
from homeassistant.exceptions import ServiceValidationError

from .test_v0150 import _do


async def test_each_amount_can_be_changed(hass, setup) -> None:
    pantry = setup.runtime_data.pantry

    def text() -> list[str]:
        return [i.text() for i in pantry.items]

    await _do(hass, "add_pantry_item", name="200 g ærter, 1 pose ærter")
    assert text() == ["200 g + 1 pose ærter"]
    await _do(hass, "update_pantry_item", name="ærter", amount=300, unit="g")
    await _do(hass, "update_pantry_item", name="ærter", change=2, unit="pose")
    assert text() == ["300 g + 3 pose ærter"]
    with pytest.raises(ServiceValidationError):
        await _do(hass, "update_pantry_item", name="ærter", change=1, unit="l")
    await _do(hass, "update_pantry_item", name="ærter", frozen=True)
    assert text() == ["300 g + 3 pose ærter"] and pantry.items[0].frozen
    await _do(hass, "update_pantry_item", name="ærter", amount=0, unit="g")
    assert text() == ["3 pose ærter"] and pantry.items[0].frozen
    await _do(hass, "update_pantry_item", name="ærter", change=-3)
    assert text() == []


async def test_the_todo_list_keeps_both(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_pantry_item", name="200 g + 1 pose ærter")
    entity = next(s.entity_id for s in hass.states.async_all("todo") if "pantry" in s.entity_id)
    data = {"entity_id": entity, "item": "200 g + 1 pose ærter", "rename": "100 g + 2 pose ærter"}
    await hass.services.async_call("todo", "update_item", data, blocking=True)
    assert [i.text() for i in manager.pantry.items] == ["100 g + 2 pose ærter"]
