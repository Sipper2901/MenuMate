"""0.36.0: slettede opskrifter ligger i skraldespanden i 30 dage og kan gendannes."""

from __future__ import annotations

from datetime import timedelta

import pytest
import voluptuous as vol
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .test_v0150 import _do
from .test_v0300 import _ask
from .test_v0350 import CAKE, _plan


async def _bin(hass) -> list[dict]:
    return (await _ask(hass, "get_recipes"))["bin"]


async def test_deleted_recipe_comes_back_unchanged_after_a_restart(hass, setup) -> None:
    await _do(hass, "add_recipe", **CAKE, favorite=True, source="https://x.example/kage")
    before = (await _ask(hass, "get_recipes"))["recipes"]
    await _do(hass, "remove_recipe", name="Chokoladekage")
    assert not setup.runtime_data.recipes
    assert await hass.config_entries.async_reload(setup.entry_id)
    await hass.async_block_till_done()
    binned = await _bin(hass)
    assert [(b["name"], b["kind"], b["days_left"]) for b in binned] == [
        ("Chokoladekage", "cake", 30)
    ]
    await _do(hass, "restore_recipe", id=binned[0]["id"])
    after = await _ask(hass, "get_recipes")
    assert after["recipes"] == before and after["bin"] == []
    with pytest.raises(ServiceValidationError):
        await _do(hass, "restore_recipe", id=binned[0]["id"])


async def test_name_taken_meanwhile_loses_nothing(hass, setup) -> None:
    for _ in range(2):
        await _do(hass, "add_recipe", **CAKE)
        await _do(hass, "remove_recipe", name="Chokoladekage")
    await _do(hass, "add_recipe", **CAKE)
    for b in await _bin(hass):
        await _do(hass, "restore_recipe", id=b["id"])
    book = await _ask(hass, "get_recipes")
    assert [r["name"] for r in book["recipes"]] == [
        "Chokoladekage",
        "Chokoladekage (gendannet 2)",
        "Chokoladekage (gendannet)",
    ]
    assert {r["kind"] for r in book["recipes"]} == {"cake"}


async def test_gone_after_30_days(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE)
    await _do(hass, "remove_recipe", name="Chokoladekage")
    today = dt_util.now().date()
    await manager.async_new_day_extras(today + timedelta(days=29))
    assert len(manager.recipe_bin) == 1
    rev = manager.recipe_rev
    await manager.async_new_day_extras(today + timedelta(days=30))
    assert not manager.recipe_bin and manager.recipe_rev > rev


async def test_delete_for_good_and_overwritten(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE)
    await _do(hass, "add_recipe", **{**CAKE, "minutes": 70}, replaces="Chokoladekage")
    assert await _bin(hass) == []  # at rette er ikke at slette
    await manager.async_add_recipe("Chokoladekage", 5, "1 æg", kind="cake", overwrite=True)
    binned = await _bin(hass)
    assert len(binned) == 1 and manager.recipe_bin[0].recipe.minutes == 70
    await _do(hass, "delete_binned_recipe", id=binned[0]["id"])
    assert await _bin(hass) == [] and len(manager.recipes) == 1


async def test_damaged_bin_does_not_stop_the_rest(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE)
    await _do(hass, "remove_recipe", name="Chokoladekage")
    data = manager.save_cookbook()
    data["recipe_bin"] += [None, {}, {**data["recipe_bin"][0], "deleted": "i går"}]
    manager.load_cookbook(data)
    assert len(manager.recipe_bin) == 1


@pytest.mark.parametrize("recount", [True, False])
async def test_yesterdays_cake_leaves_the_shopping_list(hass, setup, recount) -> None:
    """Varerne til en kage, dagen er gået for, blev stående på listen."""
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE)
    await _plan(hass, days=0)
    assert manager.shopping.to_buy
    await manager.async_new_day_extras(dt_util.now().date() + timedelta(days=1), recount=recount)
    assert not manager.shopping.to_buy and not manager.rows()


async def test_missing_item_deleted_on_the_list_is_answered(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE)
    extra = await _plan(hass)
    await _do(hass, "planned_recipe_have", id=extra, item="hvedemel", have=False)
    row = next(r for r in manager.rows() if r.item is None)
    manager.remove_manual(row.key)
    check = {c["key"]: c["have"] for c in manager.extras_state()[0]["check"]}
    assert check["hvedemel"] is True


async def test_pieces_of_milk_are_the_same_after_a_restart(hass, setup) -> None:
    """ "2 stk ris" blev til kilo, men først efter en genstart."""
    manager = setup.runtime_data
    await _do(hass, "add_pantry_item", name="ris", amount=2, unit="stk")
    await _do(hass, "add_pantry_item", name="mælk", amount=1, unit="l")
    await _do(hass, "update_pantry_item", name="mælk", amount=2, unit="stk")
    before = [i.to_dict() for i in manager.pantry.items]
    assert {i["unit"] for i in before} == {"kg", "l"}
    assert await hass.config_entries.async_reload(setup.entry_id)
    await hass.async_block_till_done()
    assert [i.to_dict() for i in setup.runtime_data.pantry.items] == before


async def test_nothing_is_not_an_amount(hass, setup) -> None:
    with pytest.raises(vol.Invalid):
        await _do(hass, "add_pantry_item", name="ost", amount=0, unit="g")
