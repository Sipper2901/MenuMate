"""0.21.0 i Home Assistant: ret, fortryd, og intet ændres ved en fejl."""

from __future__ import annotations

import pytest
from homeassistant.exceptions import ServiceValidationError

from ..fakes import dish_json
from .test_v0150 import _ai, _attrs, _do, _tomorrow_is, menu  # noqa: F401


def _row(name: str, amount: float, unit: str) -> dict:
    return {"name": name, "amount": amount, "unit": unit}


NEW = dish_json(
    "Frikadeller med ris",
    30,
    [_row("hakket svinekød", 500, "g"), _row("ris", 300, "g"), _row("løg", 2, "stk")],
    ["Kog risene", "Steg frikadellerne"],
)


def _dinner(hass, day: str) -> dict:
    return next(d for d in _attrs(hass)["dinners"] if d["date"] == day)


def _buys(manager) -> set[str]:
    return {i.name for i in manager.shopping.items}


async def test_change_and_undo(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    day = await _tomorrow_is(hass, manager, "Frikadeller")
    before, old = _buys(manager), _dinner(hass, day)
    others = [d["dish"] for d in _attrs(hass)["dinners"] if d["date"] != day]
    _ai(hass, NEW)
    await _do(hass, "adjust_dish", date=day, change="ris i stedet for kartofler")
    now = _dinner(hass, day)
    assert now["dish"] == "Frikadeller med ris"
    assert now["adjusted"] == {
        "change": "ris i stedet for kartofler",
        "removed": ["kartofler"],
        "added": ["ris"],
    }
    assert now["why"][0] == "Rettet af jer: ris i stedet for kartofler"
    assert "ris" in _buys(manager)
    assert [d["dish"] for d in _attrs(hass)["dinners"] if d["date"] != day] == others
    served = [e.dish for e in manager.history.entries if e.served_on.isoformat() == day]
    assert served == ["Frikadeller med ris"]
    # Overlever en genstart
    await manager.async_load()
    assert manager.adjusted["Frikadeller med ris"]["change"].startswith("ris")

    await _do(hass, "undo_adjustment", date=day)
    back = _dinner(hass, day)
    assert back["dish"] == old["dish"] and back["ingredients"] == old["ingredients"]
    assert back["adjusted"] is None and _buys(manager) == before
    with pytest.raises(ServiceValidationError, match="ikke rettet"):
        await _do(hass, "undo_adjustment", date=day)


async def test_a_failed_change_leaves_everything(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    day = await _tomorrow_is(hass, manager, "Frikadeller")
    before, buys = _dinner(hass, day), _buys(manager)
    _ai(hass, dish_json("Laksefad", 30, [_row("laks", 500, "g"), _row("spinat", 200, "g")]))
    with pytest.raises(ServiceValidationError, match="menuen er som før"):
        await _do(hass, "adjust_dish", date=day, change="mere sovs")
    assert _dinner(hass, day) == before and _buys(manager) == buys
    with pytest.raises(ServiceValidationError):
        await _do(hass, "adjust_dish", date=day, change="  ")


async def test_leftovers_follow_and_cooked_dishes_are_locked(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    first = manager.dinners[0]
    if not first.dish.name.startswith("Frikadeller"):
        day = next(d.day for d in manager.dinners if d.dish.name.startswith("Frikadeller"))
        await _do(hass, "swap_dishes", date=day.isoformat(), other_date=first.day.isoformat())
    day, after = (d.day.isoformat() for d in manager.dinners[:2])
    await _do(hass, "set_leftovers", date=day, leftovers=True)
    _ai(hass, NEW)
    with pytest.raises(ServiceValidationError, match="rester"):
        await _do(hass, "adjust_dish", date=after, change="med ris")
    await _do(hass, "adjust_dish", date=day, change="med ris")
    assert {d.dish.name for d in manager.dinners[:2]} == {"Frikadeller med ris"}
    await _do(hass, "mark_cooked", date=day)
    with pytest.raises(ServiceValidationError, match="lavet"):
        await _do(hass, "adjust_dish", date=day, change="uden løg")
