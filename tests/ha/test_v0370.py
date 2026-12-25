"""0.37.0: opskrifter i en fil, og en advarsel om det, der står under "Undgå"."""

from __future__ import annotations

import json

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.setup import async_setup_component

from custom_components.menumate.const import RECIPES_URL

from .test_v0150 import _do
from .test_v0300 import _ask
from .test_v0350 import CAKE, _plan


async def _load(hass, text) -> dict[str, int]:
    return await _ask(hass, "load_recipes", text=text)


async def test_file_brings_everything_back(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE, favorite=True, source="https://x.example/kage")
    await _do(hass, "add_recipe", name="Pasta", minutes=20, servings=4, ingredients="400 g pasta")
    before = (await _ask(hass, "get_recipes"))["recipes"]
    text = manager.recipes_file()
    assert await _load(hass, text) == {"added": 0, "same": 2, "failed": 0}
    manager.recipes, manager.recipe_info = [], {}
    assert await _load(hass, text) == {"added": 2, "same": 0, "failed": 0}
    assert (await _ask(hass, "get_recipes"))["recipes"] == before


async def test_file_never_changes_what_is_here(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE)
    text = manager.recipes_file()
    await _do(hass, "add_recipe", **{**CAKE, "minutes": 70}, replaces="Chokoladekage")
    for expected in ({"added": 1, "same": 0, "failed": 0}, {"added": 0, "same": 1, "failed": 0}):
        assert await _load(hass, text) == expected
    assert {r.name: r.minutes for r in manager.recipes} == {
        "Chokoladekage": 70,
        "Chokoladekage (fra fil)": 60,
    }


@pytest.mark.parametrize("text", ["", "hej", "[]", "{}", '{"menumate_recipes": 1}', "null"])
async def test_other_files_are_refused(hass, setup, text) -> None:
    with pytest.raises(ServiceValidationError):
        await _load(hass, text)


async def test_damaged_recipes_are_counted(hass, setup) -> None:
    good = {
        "name": "God",
        "minutes": 5,
        "ingredients": [{"name": "æg", "amount": 1, "unit": "stk"}],
    }
    item = good["ingredients"][0]
    rows = [
        good,
        None,
        "x",
        {},
        {**good, "name": ""},
        {**good, "ingredients": []},
        {**good, "ingredients": "æg"},
        {**good, "ingredients": [{**item, "amount": float("nan")}]},
        {**good, "ingredients": [{**item, "amount": -1}]},
        {**good, "ingredients": [{**item, "amount": float("inf")}]},
        {**good, "minutes": float("inf")},
        {**good, "base_servings": 0},
        {**good, "steps": 5},
        {**good, "info": "x", "name": "Uden mærker"},
    ]
    got = await _load(hass, json.dumps({"menumate_recipes": 1, "recipes": rows}))
    assert got == {"added": 2, "same": 0, "failed": 12}
    json.dumps(await _ask(hass, "get_recipes"))


async def test_download_needs_a_login(
    hass, setup, hass_client, hass_client_no_auth, socket_enabled
) -> None:
    from custom_components.menumate import RecipesView

    assert await async_setup_component(hass, "http", {})
    hass.http.register_view(RecipesView())
    await _do(hass, "add_recipe", **CAKE)
    response = await (await hass_client()).get(RECIPES_URL)
    assert response.status == 200
    assert "attachment" in response.headers["Content-Disposition"]
    assert (await response.json())["recipes"][0]["name"] == "Chokoladekage"
    assert (await (await hass_client_no_auth()).get(RECIPES_URL)).status == 401


async def test_warning_about_things_you_avoid(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_avoid_item", name="svampe")
    await _do(hass, "add_avoid_item", name="nødder")
    await _do(
        hass,
        "add_recipe",
        name="Svampetærte",
        minutes=30,
        servings=4,
        ingredients="200 g champignon\n50 g hasselnødder\n3 æg",
    )
    await _do(hass, "add_recipe", **CAKE)
    book = {r["name"]: r["avoid"] for r in (await _ask(hass, "get_recipes"))["recipes"]}
    assert book == {"Svampetærte": ["svampe", "nødder"], "Chokoladekage": []}
    await _plan(hass, 4, name="Svampetærte")
    assert manager.extras_state()[0]["avoid"] == ["svampe", "nødder"]
    await _do(hass, "remove_avoid_item", name="svampe")
    assert manager.extras_state()[0]["avoid"] == ["nødder"]
