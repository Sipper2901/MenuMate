"""MenuMates del af den samlede backup af alle Mate-apps."""

from __future__ import annotations

import json

from custom_components.menumate import copies

from .test_v0380 import CAKE, JPG, _do, _files, _recipe, config_dir  # noqa: F401


def plain(manager):
    """Alt, der huskes, som det ligger i filen."""
    return json.loads(json.dumps(manager.dump()))


async def test_alt_kommer_igen_og_adgangskoder_er_ikke_med(hass, setup, tmp_path) -> None:
    manager, menu = setup.runtime_data, hass.data["mates_hub"]
    secret = {"salling_key": "hemmelig", "rema_accounts": [{"id": "a", "password": "kode123"}]}
    hass.config_entries.async_update_entry(setup, options={**setup.options, **secret})
    await hass.async_block_till_done()
    manager = setup.runtime_data
    picture = (await manager.async_add_picture(JPG)).rpartition("/")[2]
    await _do(hass, "add_recipe", **CAKE, picture=f"/api/menumate/pictures/{picture}")
    await _do(hass, "add_pantry_item", name="kanel", amount=1, unit="stk")
    hass.config.language = "da"
    before, options = plain(manager), dict(setup.options)
    assert (await menu.backup())["apps"] == ["MenuMate"]
    path = tmp_path / "fil" / "all.zip"  # den eneste app rydder op, når den starter igen
    path.parent.mkdir()
    path.write_bytes(menu.made[0].read_bytes())
    raw = await copies.load(hass, await one(hass, path), "menumate", 1)
    assert "hemmelig" not in str(raw) and "kode123" not in str(raw) and "shares" not in raw["state"]

    await _do(hass, "remove_recipe", name="Chokoladekage")
    manager.recipe_bin.clear()
    await manager._drop_pictures()
    await _do(hass, "remove_pantry_item", name="kanel")
    assert _files(manager) == set()
    changed = {**options, "persons": options["persons"][:1], "salling_key": "ny nøgle"}
    hass.config_entries.async_update_entry(setup, options=changed)
    await hass.async_block_till_done()

    seen = await menu.look(path)
    assert "egne opskrifter: 1, varer på lager: 1" in seen["apps"][0]["text"]
    assert "hentet" in (await menu.restore(["menumate"], False, seen["preview"]))[0]
    await hass.async_block_till_done()
    manager = setup.runtime_data
    assert dict(setup.options) == {**options, "salling_key": "ny nøgle"}
    after = plain(manager)
    assert {k: after[k] for k in ("pantry", "recipes", "history", "ledger")} == {
        k: before[k] for k in ("pantry", "recipes", "history", "ledger")
    }
    assert (await _recipe(hass))["picture"].endswith(picture) and _files(manager) == {picture}


async def one(hass, path):
    """MenuMates egen fil i den samlede."""
    return (await copies.look(hass, path, {"menumate": ""})).parts["menumate"]


async def test_en_backup_der_ikke_kan_bruges_aendrer_intet(hass, setup, caplog) -> None:
    manager, menu = setup.runtime_data, hass.data["mates_hub"]
    await _do(hass, "add_pantry_item", name="kanel", amount=1, unit="stk")
    hass.config.language = "da"
    before, options = plain(manager), dict(setup.options)
    good = {k: v for k, v in options.items() if k != "salling_key"}
    for data, state in (
        ({}, "bad"),
        ({"options": {"persons": []}, "state": {}}, "bad"),
        ({"options": {"persons": [5]}, "state": {}}, "bad"),
        ({"options": good, "state": {"recipe_info": 5}}, "bad"),
        ({"options": good, "state": {"dinners": [{"nej": 1}], "manual_items": 5}}, "ok"),
    ):
        part = await copies.save(hass, "menumate", 1, data, {})
        path = await copies.pack(hass, {"menumate": part}, {})
        seen = await menu.look(path)
        assert seen["apps"][0]["state"] == state
        did = await menu.restore(["menumate"], False, seen["preview"])
        assert "som den var" in did[0]
        await hass.async_block_till_done()
        assert plain(setup.runtime_data) == before and dict(setup.options) == options


async def test_det_der_er_galt_staar_under_reparationer(hass, setup) -> None:
    manager = setup.runtime_data
    manager.rema.error = None
    before = set(manager.problems())
    new = {"notify_target": ["notify.mobile_app_væk"], "ai_task_entity": "ai_task.væk"}
    hass.config_entries.async_update_entry(setup, options={**setup.options, **new})
    await hass.async_block_till_done()
    manager = setup.runtime_data
    manager.rema.error = "nede"
    found = set(manager.problems())
    assert found - before == {"phone:mobile_app_væk", "ai:ai_task.væk", "rema"}
