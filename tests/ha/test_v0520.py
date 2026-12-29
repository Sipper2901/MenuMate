"""0.52.0: fortryd en sletning, søg i det hele, ugens overblik og fødselsdage."""

from __future__ import annotations

from copy import deepcopy
from datetime import timedelta

from homeassistant.util import dt as dt_util

from custom_components.menumate import mates
from custom_components.menumate.engine.pantry import PantryItem

from .test_v0150 import menu  # noqa: F401


async def _do(hass, service, data):
    return await hass.services.async_call(
        "menumate", service, data, blocking=True, return_response=True
    )


async def test_everything_removed_can_come_back(hass, menu):  # noqa: F811
    manager = menu.runtime_data
    today = dt_util.now().date()
    for name in ("Smør", "Mælk"):
        manager.pantry.add(PantryItem(name=name, amount=1, unit="stk").measured())
    dish = manager.dinners[0].dish
    manager.meals.append({"id": "m1", "dish": dish, "meals": 1, "made": today, "eaten": []})
    await manager.async_add_favorite("kylling")
    await manager.async_add_avoid("koriander")
    await manager.async_add_staple("Havsalt")
    await manager.async_set_preferred("mælk", "Arla")
    await manager.async_add_kitchen("airfryer")
    await manager.async_save_as_recipe(manager.dinners[0].day)
    receipt = {"amount": 120.5, "store": "Netto"}
    await hass.services.async_call("menumate", "add_receipt", receipt, blocking=True)
    [bon] = manager.ledger.receipts
    recipe = manager.recipes[0].name
    before = deepcopy(vars(manager._snapshot()))
    for service, data in (
        ("remove_pantry_item", {"name": "Smør"}),
        ("remove_freezer_meal", {"meal": "m1"}),
        ("remove_favorite_item", {"name": "kylling"}),
        ("remove_avoid_item", {"name": "koriander"}),
        ("remove_staple", {"name": "Havsalt"}),
        ("remove_preferred_product", {"item": "mælk"}),
        ("remove_kitchen_item", {"name": "airfryer"}),
        ("remove_recipe", {"name": recipe}),
        ("remove_receipt", {"id": bon.id}),
    ):
        key = (await _do(hass, service, data))["undo"]
        assert vars(manager._snapshot()) != before, service
        # Der må gerne ske noget andet imens
        manager.pantry.add(PantryItem(name="Ost", amount=1, unit="stk"))
        assert await manager.async_undo(key), service
        assert not await manager.async_undo(key)
        assert manager.pantry.remove("Ost"), service
        assert vars(manager._snapshot()) == before, service
    # Uden at bede om svar er det, som det altid har været
    await hass.services.async_call(
        "menumate", "remove_pantry_item", {"name": "Smør"}, blocking=True
    )
    assert [i.name for i in manager.pantry.items if i.name == "Smør"] == []


async def test_find_week_and_birthdays(hass, menu):  # noqa: F811
    manager = menu.runtime_data
    today = dt_util.now().date()
    soon = today + timedelta(days=2)
    manager.pantry.add(PantryItem(name="Yoghurt", amount=1, unit="stk", expires=soon))
    await manager.async_save_as_recipe(manager.dinners[0].day)
    await _do_receipt(hass)
    found = mates.ask(hass, "find")["menumate"]
    assert {"🍽️", "📖", "🥫", "🧾"} <= {r["icon"] for r in found}
    assert all(r["text"] for r in found)
    week = mates.ask(hass, "week")["menumate"]
    assert any(r["day"] == soon.isoformat() and "Yoghurt" in r["text"] for r in week)
    assert [r for r in week if r["icon"] == "🍽️"]
    anna = {"id": "a", "name": "Anna", "age": 8, "day": soon.isoformat(), "text": "Anna"}
    rows = [{**anna, "days": n} for n in (2, 6)]
    leave = mates.join(hass, "postmate", "PostMate", "/postmate", birthdays=lambda: rows)
    cakes = [r for r in mates.ask(hass, "today")["menumate"] if r["icon"] == "🎂"]
    assert len(cakes) == 1 and cakes[0]["note"]
    leave()


async def _do_receipt(hass):
    await hass.services.async_call(
        "menumate", "add_receipt", {"amount": 99, "store": "Netto"}, blocking=True
    )
