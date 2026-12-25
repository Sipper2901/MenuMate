"""0.37.1: det, kager og køleskabsretter har brugt, er ikke forsvundet, og gæster tælles pr. dag."""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.menumate.engine.ai_output import Ingredient
from custom_components.menumate.engine.ingredients import normalise_name

from .test_v0150 import _do, menu  # noqa: F401
from .test_v0300 import _ask
from .test_v0350 import CAKE, _plan


async def _gone(hass) -> list[str]:
    return [i["id"] for i in (await _ask(hass, "check_economy"))["issues"] if i["kind"] == "gone"]


async def _bought_butter(hass, manager) -> None:
    await _do(hass, "add_receipt", amount=20, store="REMA 1000")
    receipt = manager.ledger.receipts[0]
    await _do(hass, "add_receipt_line", id=receipt.id, name="smør", price=20, amount="200 g")
    assert manager.pantry.get("smør") is not None


async def test_used_in_a_cake_is_not_gone(hass, setup) -> None:
    manager = setup.runtime_data
    await _bought_butter(hass, manager)
    await _do(hass, "add_recipe", **CAKE)
    extra = await _plan(hass)
    await _do(hass, "planned_recipe_done", id=extra)
    assert manager.pantry.get("smør") is None and await _gone(hass) == []
    assert await hass.config_entries.async_reload(setup.entry_id)
    await hass.async_block_till_done()
    manager = setup.runtime_data
    await manager.async_new_day_extras(dt_util.now().date() + timedelta(days=3))
    assert not manager.extras and await _gone(hass) == []


async def test_taken_back_is_not_used(hass, setup) -> None:
    manager = setup.runtime_data
    await _bought_butter(hass, manager)
    await _do(hass, "add_recipe", **CAKE)
    extra = await _plan(hass)
    await _do(hass, "planned_recipe_done", id=extra)
    await _do(hass, "planned_recipe_done", id=extra, done=False)
    assert not manager.side_used
    await _do(hass, "remove_pantry_item", name="smør")
    assert await _gone(hass) == ["gone:smør"]


async def test_used_in_a_fridge_dish_is_not_gone(hass, setup) -> None:
    manager = setup.runtime_data
    await _bought_butter(hass, manager)
    await _do(hass, "fridge_dish", items="løg")
    dish = manager.fridge.dish
    butter = replace(dish.ingredients[0], name="smør", amount=400, unit="g")
    manager.fridge = replace(manager.fridge, dish=replace(dish, ingredients=(butter,)))
    await _do(hass, "fridge_dish_done")
    assert manager.pantry.get("smør") is None and await _gone(hass) == []


async def test_same_dish_twice_with_guests_once(hass, menu) -> None:  # noqa: F811
    """Med gæster den ene dag blev der købt ind til gæster begge dage."""
    manager = menu.runtime_data
    first, second = manager.dinners[:2]
    manager.dinners = [first, replace(second, dish=first.dish)]
    await _do(hass, "recalculate_shopping_list")
    name = next(i.name for i in manager.shopping.to_buy if i.unit == "kg")

    def amount() -> float:
        return next(i.amount for i in manager.shopping.to_buy if i.name == name)

    before = amount()
    await _do(hass, "set_day_guests", date=second.day.isoformat(), extra_adults=2)
    units = manager.cook_units(manager.dinners[0]) + manager.cook_units(manager.dinners[1])
    usual = 2 * manager.cook_units(manager.dinners[0])
    assert amount() == pytest.approx(before * units / usual, rel=0.01)


async def test_swap_with_a_skipped_day_buys_both(hass, menu) -> None:  # noqa: F811
    """Sprunget over i dag og flyttet til i morgen: begge retter skal laves og købes."""
    manager = menu.runtime_data
    a, b = [d for d in manager.dinners if not d.is_leftovers][:2]
    await _do(hass, "skip_dish", date=a.day.isoformat())
    await _do(hass, "swap_dishes", date=a.day.isoformat(), other_date=b.day.isoformat())
    assert not manager.skipped
    now = {d.day: d.dish.name for d in manager.dinners}
    assert (now[a.day], now[b.day]) == (b.dish.name, a.dish.name)
    served = {(e.dish, e.served_on) for e in manager.history.entries}
    assert {(b.dish.name, a.day), (a.dish.name, b.day)} <= served
    names = {normalise_name(i.name) for i in manager.shopping.items}
    for dish in (a.dish, b.dish):
        wanted = {normalise_name(i.match_name) for i in dish.ingredients if i.unit == "g"}
        assert wanted <= names


async def test_no_price_does_not_tick(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    key = manager.rows()[0].key
    await _do(hass, "set_paid_price", key=key, price=None)
    assert key not in manager.checked
    await _do(hass, "set_paid_price", key=key, price=12)
    assert key in manager.checked and manager.paid[key] == 12


async def test_undo_eating_out_keeps_a_changed_next_day(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    first, second, third = manager.dinners[:3]
    await _do(hass, "set_leftovers", date=first.day.isoformat())
    await _do(hass, "eat_out", date=first.day.isoformat())
    manager.dinners = [
        replace(d, dish=replace(third.dish, name="Noget andet")) if d.day == second.day else d
        for d in manager.dinners
    ]
    await _do(hass, "eat_out", date=first.day.isoformat(), eating_out=False)
    now = {d.day: d for d in manager.dinners}
    assert now[first.day].dish == first.dish
    assert now[second.day].dish.name == "Noget andet" and not now[second.day].is_leftovers


async def test_rename_an_own_item_on_the_todo_list(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_shopping_item", item="smør")
    entity = er.async_get(hass).async_get_entity_id(
        "todo", "menumate", f"{setup.entry_id}_shopping"
    )
    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": entity, "item": "smør", "rename": "margarine"},
        blocking=True,
    )
    assert manager.manual_items == ["margarine"]


async def test_pinch_is_shown_without_unit(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    d = manager.dinners[0]
    d = replace(d, dish=replace(d.dish, ingredients=(Ingredient("salt", 1, "knsp"),)))
    assert manager.dinner_attributes(d)["ingredients"] == ["salt"]
