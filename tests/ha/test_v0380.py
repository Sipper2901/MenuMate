"""0.38.0: egne billeder, flere typer pr. opskrift og kalorier på jeres egne opskrifter."""

from __future__ import annotations

import json
from datetime import timedelta

import pytest
import voluptuous as vol
from homeassistant.exceptions import ServiceValidationError
from homeassistant.setup import async_setup_component

from custom_components.menumate import PictureUploadView, PictureView, RecipesView
from custom_components.menumate.const import RECIPES_URL
from custom_components.menumate.engine.pictures import MAX_PICTURE, PICTURES_URL

from .test_v0150 import _do, menu  # noqa: F401
from .test_v0300 import _ask
from .test_v0350 import CAKE, _plan, _today

JPG = b"\xff\xd8\xff\xe0" + b"billede" * 20
PNG = b"\x89PNG\r\n\x1a\n" + b"billede" * 20


@pytest.fixture(autouse=True)
def config_dir(hass, tmp_path):
    hass.config.config_dir = str(tmp_path)


def _files(manager) -> set[str]:
    folder = manager.picture_path("x").parent
    return {p.name for p in folder.iterdir()} if folder.exists() else set()


async def _recipe(hass, name="Chokoladekage"):
    return next(r for r in (await _ask(hass, "get_recipes"))["recipes"] if r["name"] == name)


async def _web(hass) -> None:
    assert await async_setup_component(hass, "http", {})
    for view in (RecipesView(), PictureUploadView(), PictureView()):
        hass.http.register_view(view)


async def test_picture_is_optional_and_can_be_changed(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE)
    assert (await _recipe(hass))["picture"] == ""
    first = await manager.async_add_picture(JPG)
    await _do(hass, "add_recipe", **CAKE, replaces="Chokoladekage", picture=first)
    assert (await _recipe(hass))["picture"] == first
    # Rettes noget andet, bliver billedet
    await _do(hass, "add_recipe", **{**CAKE, "minutes": 70}, replaces="Chokoladekage")
    assert (await _recipe(hass))["picture"] == first
    second = await manager.async_add_picture(PNG)
    await _do(hass, "add_recipe", **CAKE, replaces="Chokoladekage", picture=second)
    assert _files(manager) == {second.rpartition("/")[2]}
    await _do(hass, "add_recipe", **CAKE, replaces="Chokoladekage", picture="")
    assert (await _recipe(hass))["picture"] == "" and _files(manager) == set()


async def test_picture_follows_the_recipe_through_the_bin_and_a_restart(hass, setup) -> None:
    manager = setup.runtime_data
    own = await manager.async_add_picture(JPG)
    await _do(hass, "add_recipe", **CAKE, picture=own)
    await _do(hass, "remove_recipe", name="Chokoladekage")
    assert len(_files(manager)) == 1
    binned = (await _ask(hass, "get_recipes"))["bin"][0]
    assert binned["picture"] == own
    await _do(hass, "restore_recipe", id=binned["id"])
    assert await hass.config_entries.async_reload(setup.entry_id)
    await hass.async_block_till_done()
    manager = setup.runtime_data
    assert (await _recipe(hass))["picture"] == own and len(_files(manager)) == 1
    await _do(hass, "remove_recipe", name="Chokoladekage")
    await _do(hass, "delete_binned_recipe", id=(await _ask(hass, "get_recipes"))["bin"][0]["id"])
    assert _files(manager) == set()


async def test_shared_picture_stays_until_the_last_recipe_is_gone(hass, setup) -> None:
    manager = setup.runtime_data
    own = await manager.async_add_picture(JPG)
    await _do(hass, "add_recipe", **CAKE, picture=own)
    await _do(hass, "add_recipe", **{**CAKE, "name": "Blandet kage"}, picture=own)
    for left, name in ((1, "Chokoladekage"), (0, "Blandet kage")):
        await _do(hass, "remove_recipe", name=name)
        for b in (await _ask(hass, "get_recipes"))["bin"]:
            await _do(hass, "delete_binned_recipe", id=b["id"])
        assert len(_files(manager)) == left


async def test_strange_pictures_are_refused(hass, setup) -> None:
    manager = setup.runtime_data
    for data in (b"", b"hej", b"<svg onload=alert(1)>", b"GIF89a"):
        with pytest.raises(ServiceValidationError):
            await manager.async_add_picture(data)
    gone = f"{PICTURES_URL}/{'a' * 32}.jpg"
    for value in (gone, "/local/x.jpg", f"{PICTURES_URL}/../../secrets.yaml", "javascript:x"):
        await _do(hass, "add_recipe", **CAKE, picture=value, overwrite=True)
        assert (await _recipe(hass))["picture"] == ""


async def test_pictures_over_the_web(
    hass, setup, hass_client, hass_client_no_auth, socket_enabled
) -> None:
    await _web(hass)
    client, stranger = await hass_client(), await hass_client_no_auth()
    assert (await stranger.post(PICTURES_URL, data=JPG)).status == 401
    assert (await stranger.post(RECIPES_URL, data=b"{}")).status == 401
    assert (await client.post(PICTURES_URL, data=b"hej")).status == 400
    big = await client.post(PICTURES_URL, data=JPG + b"x" * MAX_PICTURE)
    assert big.status == 400 and "5 MB" in (await big.json())["message"]
    url = (await (await client.post(PICTURES_URL, data=PNG)).json())["picture"]
    got = await stranger.get(url)
    assert got.status == 200 and got.headers["Content-Type"] == "image/png"
    assert await got.read() == PNG
    for bad in ("x.jpg", "a" * 32 + ".jpg", "..%2f..%2fsecrets.yaml"):
        assert (await stranger.get(f"{PICTURES_URL}/{bad}")).status in (400, 404)


async def test_file_brings_the_pictures_to_another_home_assistant(
    hass, setup, hass_client, socket_enabled
) -> None:
    await _web(hass)
    manager = setup.runtime_data
    client = await hass_client()
    own = await manager.async_add_picture(JPG)
    await _do(hass, "add_recipe", **CAKE, picture=own)
    text = await (await client.get(RECIPES_URL)).text()
    assert json.loads(text)["recipes"][0]["image"]
    # En ny Home Assistant uden opskrifter og billeder
    manager.recipes, manager.recipe_info = [], {}
    await manager._cookbook_changed()
    assert _files(manager) == set()
    response = await client.post(RECIPES_URL, data=text.encode())
    assert await response.json() == {"added": 1, "same": 0, "failed": 0}
    picture = (await _recipe(hass))["picture"]
    assert picture and picture != own
    assert await (await client.get(picture)).read() == JPG
    assert (await client.post(RECIPES_URL, data=b"hej")).status == 400
    # Et ødelagt billede må ikke koste opskriften
    data = json.loads(text)
    data["recipes"][0] |= {"image": "%%%", "name": "Anden kage"}
    response = await client.post(RECIPES_URL, data=json.dumps(data).encode())
    assert (await response.json())["added"] == 1
    assert (await _recipe(hass, "Anden kage"))["picture"] == ""


async def test_pictures_never_saved_are_cleaned_up(hass, setup) -> None:
    manager = setup.runtime_data
    await manager.async_add_picture(JPG)
    fresh = await manager.async_add_picture(JPG)
    old = next(iter(manager._new_pictures))
    manager._new_pictures[old] -= 7200
    await _do(hass, "add_recipe", **CAKE)
    assert _files(manager) == {fresh.rpartition("/")[2]}


# --- flere typer -----------------------------------------------------------------------------

PANCAKES = {
    "name": "Pandekager",
    "minutes": 30,
    "servings": 4,
    "ingredients": "250 g hvedemel\n5 dl mælk\n3 æg",
}


async def test_recipe_can_be_several_kinds(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **PANCAKES, kind=["dessert", "dinner", "dessert"])
    r = await _recipe(hass, "Pandekager")
    assert r["kinds"] == ["dinner", "dessert"] and r["kind"] == "dinner" and r["on_menu"]
    assert [d.name for d in manager.dinner_recipes()] == ["Pandekager"]
    await _do(hass, "mark_recipe", name="Pandekager", kind="dessert")
    assert (await _recipe(hass, "Pandekager"))["kinds"] == ["dessert"]
    assert not manager.dinner_recipes()
    for bad in ([], ["pizza"], "pizza"):
        with pytest.raises(vol.Invalid):
            await _do(hass, "mark_recipe", name="Pandekager", kind=bad)


async def test_you_choose_what_it_is_on_the_day(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **PANCAKES, kind=["dinner", "dessert"])
    await _plan(hass, 4, name="Pandekager", kind="dessert")
    assert manager.extra_dinner_dates() == []
    await _plan(hass, 4, days=2, name="Pandekager")
    assert manager.extra_dinner_dates() == [_today() + timedelta(days=2)]
    await _plan(hass, 4, days=3, name="Pandekager", kind="cake")  # ikke en af dens typer
    assert manager.extras_state()[-1]["kind"] == "dinner"


async def test_recipes_from_before_still_work(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE)
    data = manager.save_cookbook()
    del data["recipe_info"]["Chokoladekage"]["kinds"]
    manager.load_cookbook(data)
    assert (await _recipe(hass))["kinds"] == ["cake"]


# --- kalorier --------------------------------------------------------------------------------


async def test_calories_on_own_recipes(hass, setup) -> None:
    await _do(hass, "add_recipe", **CAKE)
    r = await _recipe(hass)
    # 300 g mel, 200 g sukker, 3 æg, 200 g smør, 100 g chokolade: ca. 4070 kcal til 12 stykker
    assert 320 < r["nutrition"]["per_portion"]["kcal"] < 360
    assert r["nutrition"]["coverage"] == 1 and r["not_counted"] == []
    await _do(
        hass, "add_recipe", name="Ukendt", minutes=5, servings=2, ingredients="500 g xyzzy\n1 æg"
    )
    r = await _recipe(hass, "Ukendt")
    assert r["nutrition"] is None and r["not_counted"] == ["xyzzy"]
    await _plan(hass, 24)
    x = setup.runtime_data.extras_state()[0]
    assert 320 < x["nutrition"]["per_portion"]["kcal"] < 360 and x["servings"] == 12


# --- fejl fundet ved gennemgangen --------------------------------------------------------------


async def test_skipped_and_then_cooked_counts_as_eaten(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    first = manager.dinners[0]
    await _do(hass, "skip_dish", date=first.day.isoformat())
    assert not any(e.served_on == first.day for e in manager.history.entries)
    await _do(hass, "mark_cooked", date=first.day.isoformat())
    assert [e.dish for e in manager.history.entries if e.served_on == first.day] == [
        first.dish.name
    ]
    assert not manager.skipped and first.day.isoformat() in manager.cooked


async def test_staple_with_percent(hass, setup) -> None:
    await _do(hass, "add_staple", name="mælk 1,5%")
    assert "mælk 1,5%" in setup.runtime_data.staples
    await _do(hass, "remove_staple", name="mælk 1,5%")
    assert "mælk 1,5%" not in setup.runtime_data.staples
