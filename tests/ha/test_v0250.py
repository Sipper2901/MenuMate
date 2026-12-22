"""0.25.0 i Home Assistant: feedback, og egne varer i økonomien."""

from __future__ import annotations

from datetime import timedelta

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from custom_components.menumate.engine.mirror import ListItem

from .test_v0150 import _attrs, _do, menu  # noqa: F401


async def test_feedback_reaches_the_next_menu(hass, menu, ai_calls) -> None:  # noqa: F811
    dish = _attrs(hass)["dinners"][0]["dish"]
    await _do(hass, "dish_feedback", dish=dish, feedback=["too_long"], comment="mere sovs")
    shown = _attrs(hass)["dinners"][0]["feedback"]
    assert shown == {"tags": ["too_long"], "comment": "mere sovs"}
    # Kun ordene ændres: kommentaren bliver
    await _do(hass, "dish_feedback", dish=dish, feedback=["too_long", "kids_liked"])
    assert _attrs(hass)["dinners"][0]["feedback"]["comment"] == "mere sovs"
    count = len(ai_calls)
    await _do(hass, "generate_plan")
    prompt = ai_calls[count].data["instructions"]
    assert f"Tog for lang tid: {dish}" in prompt and "«mere sovs»" in prompt
    # Feedbacken overlever, at menuen skiftes ud, og en genstart
    await menu.runtime_data.async_load()
    assert _attrs(hass)["preferences"]["feedback"][0]["dish"] == dish
    await _do(hass, "dish_feedback", dish=dish, feedback=[], comment="")
    assert _attrs(hass)["preferences"]["feedback"] == []
    with pytest.raises(ServiceValidationError):
        await _do(hass, "dish_feedback", dish="Noget helt andet", feedback=["easy"])


async def _own(hass, manager, text: str, **price) -> str:
    await _do(hass, "add_shopping_item", item=text)
    row = next(r for r in manager.rows() if r.text == text)
    manager.own_prices[manager._own_key(row)[0]] = {
        **price,
        "day": dt_util.now().date().isoformat(),
    }
    return row.key


def _bought(manager) -> dict[str, tuple[float, bool]]:
    return {
        p.name: (p.amount, p.estimated)
        for p in manager.ledger.purchases.values()
        if p.id.startswith("own|")
    }


async def test_own_items_count_when_ticked(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    coffee = await _own(hass, manager, "kaffe", price=45.0)
    milk = await _own(hass, manager, "havregryn", guess=12.0)
    bulbs = await _own(hass, manager, "pærer til lampen")
    spent = manager.economy()["spent"]
    await manager.async_set_done([coffee, milk, bulbs], True)
    assert _bought(manager) == {"kaffe": (45.0, True), "havregryn": (12.0, True)}
    assert manager.economy()["spent"] == pytest.approx(spent + 57)
    await manager.async_set_done([milk], False)
    assert set(_bought(manager)) == {"kaffe"}
    # Uden pris kan man selv skrive den
    await manager.async_set_paid(bulbs, 60)
    assert _bought(manager)["pærer til lampen"] == (60.0, False)
    await manager.async_set_paid(coffee, 39.5)
    assert _bought(manager)["kaffe"] == (39.5, False) and len(_bought(manager)) == 2


async def test_the_same_item_may_be_bought_again_next_week(hass, menu, freezer) -> None:  # noqa: F811
    manager = menu.runtime_data
    key = await _own(hass, manager, "kaffe", price=45.0)
    await manager.async_set_done([key], True)
    freezer.tick(timedelta(days=8))
    manager.checked.discard(key)
    await manager.async_set_done([key], True)
    own = [p for p in manager.ledger.purchases.values() if p.name == "kaffe"]
    assert len(own) == 2


async def test_ticking_on_the_ordinary_list_counts_too(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    manager._set_external_items([ListItem("u1", "kaffe", False), ListItem("u2", "smør", False)])
    for row in [r for r in manager.rows() if r.uid]:
        manager.own_prices[manager._own_key(row)[0]] = {"price": 20.0, "day": ""}
    # Kaffen krydses af dér; smørret slettes bare og er ikke købt
    manager._set_external_items([ListItem("u1", "kaffe", True)])
    assert _bought(manager) == {"kaffe": (20.0, True)}  # ikke fordelt: prisen er et skøn
    # Fortrudt samme dag
    manager._set_external_items([ListItem("u3", "te", False), ListItem("u1", "kaffe", True)])
    manager._set_external_items([ListItem("u3", "te", False), ListItem("u1", "kaffe", False)])
    assert _bought(manager) == {}
