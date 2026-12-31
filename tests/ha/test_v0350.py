"""0.35.0 i Home Assistant: opskriftssamlingen, link og billeder, opskrifter på en dag, lageret."""

from __future__ import annotations

import json
from datetime import timedelta
from unittest.mock import AsyncMock, patch

import pytest
import voluptuous as vol
from aiohttp import web
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from custom_components.menumate import cookbook_ha
from custom_components.menumate.engine.pantry import PantryItem

from .test_integration import entity_id
from .test_v0150 import _do, menu  # noqa: F401
from .test_v0300 import _ask

CAKE = {
    "name": "Chokoladekage",
    "minutes": 60,
    "servings": 12,
    "makes": "stykker",
    "kind": "cake",
    "ingredients": (
        "Bund:\n300 g hvedemel\n200 g sukker\n3 æg\n1 tsk bagepulver\n1 dl vand\n"
        "Creme:\n200 g smør\n100 g mørk chokolade"
    ),
    "steps": "Bund:\nPisk 3 æg.\nBag kagen.",
    "tags": ["jul"],
}


def _today():
    return dt_util.now().date()


def _items(manager) -> dict[str, float | None]:
    return {i.name: i.amount for i in manager.shopping.to_buy}


def _check(manager, n=0) -> dict[str, dict]:
    return {c["key"]: c for c in manager.extras_state()[n]["check"]}


async def _plan(hass, people=12, days=1, **more) -> str:
    out = await _ask(
        hass,
        "plan_recipe",
        name=more.pop("name", "Chokoladekage"),
        date=(_today() + timedelta(days=days)).isoformat(),
        people=people,
        **more,
    )
    return out["id"]


# --- samlingen -------------------------------------------------------------------------------


async def test_recipe_is_kept_with_everything(hass, setup) -> None:
    await _do(
        hass, "add_recipe", **CAKE, source="https://x.example/kage", picture="https://x/y.jpg"
    )
    assert await hass.config_entries.async_reload(setup.entry_id)
    await hass.async_block_till_done()
    book = await _ask(hass, "get_recipes")
    r = book["recipes"][0]
    assert r["servings"] == 12 and r["makes"] == "stykker" and r["kind"] == "cake"
    assert r["tags"] == ["jul"] and r["source"] == "https://x.example/kage"
    assert r["ingredients"][0] == "Bund:" and "Creme:" in r["ingredients"]
    assert r["shown"][:4] == ["300 g hvedemel", "200 g sukker", "3 æg", "1 tsk bagepulver"]
    assert not r["on_menu"]
    assert len(book["kinds"]) == 8


async def test_only_dinners_for_people_reach_the_automatic_menu(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE)
    dinner = {"minutes": 20, "ingredients": "400 g pasta\n2 løg"}
    await _do(hass, "add_recipe", name="Pasta med løg", servings=4, **dinner)
    await _do(hass, "add_recipe", name="Frikadeller", servings=20, makes="stk", **dinner)
    assert [r.name for r in manager.settings.own_recipes] == ["Pasta med løg"]


async def test_similar_cakes_are_different_recipes(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE)
    await _do(hass, "add_recipe", **{**CAKE, "name": "Chokoladekage med hindbær"})
    assert len(manager.recipes) == 2
    with pytest.raises(ServiceValidationError):
        await _do(hass, "add_recipe", **{**CAKE, "name": "chokoladekage"})
    await _do(hass, "remove_recipe", name="Chokoladekage med hindbær")
    assert [r.name for r in manager.recipes] == ["Chokoladekage"]


async def test_edit_and_rename(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE)
    await _do(hass, "mark_recipe", name="Chokoladekage", favorite=True)
    await _do(
        hass, "add_recipe", **{**CAKE, "name": "Mors kage", "servings": 8}, replaces="Chokoladekage"
    )
    assert [r.name for r in manager.recipes] == ["Mors kage"]
    assert manager.info_for("Mors kage").favorite and list(manager.recipe_info) == ["Mors kage"]
    with pytest.raises(ServiceValidationError):
        await _do(hass, "add_recipe", **CAKE, replaces="Findes ikke")


async def test_unreadable_line_is_told_and_nothing_is_lost(hass, setup) -> None:
    with pytest.raises(ServiceValidationError, match="0 g"):
        await _do(hass, "add_recipe", **{**CAKE, "ingredients": "300 g mel\n0 g sukker"})
    assert not setup.runtime_data.recipes


async def test_old_recipes_are_dinners(hass, setup) -> None:
    manager = setup.runtime_data
    manager.load_cookbook(
        {
            "recipes": [
                {
                    "name": "Gammel ret",
                    "minutes": 20,
                    "ingredients": [{"name": "pasta", "amount": 400, "unit": "g"}],
                }
            ]
        }
    )
    assert [r.name for r in manager.dinner_recipes()] == ["Gammel ret"] and not manager.extras


# --- link og billeder ------------------------------------------------------------------------

PAGE = """<html><head><title>Kage | Side</title><script type="application/ld+json">
{"@type":"Recipe","name":"Æblekage","recipeYield":"8 stykker","totalTime":"PT1H",
"recipeIngredient":["250 g mel","3 æg"],"recipeInstructions":"Bag."}</script></head></html>"""


async def test_link_gives_a_draft_that_is_not_saved(hass, setup, ai_calls) -> None:
    manager = setup.runtime_data
    with patch.object(manager, "_fetch_page", AsyncMock(return_value=(PAGE, "https://k.example"))):
        out = await _ask(hass, "import_recipe", url="k.example/kage")
    assert out["name"] == "Æblekage" and out["servings"] == 8 and out["missing"] == []
    assert out["source"] == "https://k.example/kage" and out["kind"] == "cake"
    assert not manager.recipes and not ai_calls
    assert manager.preferences()["recipe_job"]["state"] == "done"
    await _do(hass, "clear_recipe_draft")
    assert (await _ask(hass, "get_recipes"))["draft"] is None


async def test_page_without_data_uses_the_ai_and_then_yourself(hass, setup) -> None:
    manager = setup.runtime_data
    page = f"<title>Suppe - Siden</title><p>{'Ingredienser 3 løg ' * 10}</p>"
    fetched = AsyncMock(return_value=(page, "https://k.example"))
    answer = '{"name": "Løgsuppe", "servings": 4, "minutes": 30, "ingredients": ["3 løg"]}'
    with (
        patch.object(manager, "_fetch_page", fetched),
        patch.object(manager, "ask_ai", AsyncMock(return_value=answer)),
    ):
        assert (await _ask(hass, "import_recipe", url="https://k.example"))["name"] == "Løgsuppe"
    for bad in (AsyncMock(return_value="øh"), AsyncMock(side_effect=cookbook_ha.PlanError("nej"))):
        with patch.object(manager, "_fetch_page", fetched), patch.object(manager, "ask_ai", bad):
            out = await _ask(hass, "import_recipe", url="https://k.example")
        assert out["name"] == "Suppe" and "ingredients" in out["missing"]


async def test_pictures_are_read_and_removed(hass, setup) -> None:
    manager = setup.runtime_data
    answer = '{"name": "Boller", "servings": 20, "makes": "boller", "ingredients": ["1 kg mel"]}'
    images = ["media-source://media_source/local/a.jpg", "media-source://media_source/local/b.png"]
    with (
        patch.object(manager, "ask_ai", AsyncMock(return_value=answer)) as ask,
        patch.object(manager, "_remove_media", AsyncMock()) as removed,
    ):
        out = await _ask(hass, "import_recipe", image=images)
        assert out["kind"] == "bread" and out["missing"] == ["minutes", "steps"]
        assert [a["media_content_type"] for a in ask.call_args.args[1]] == [
            "image/jpeg",
            "image/png",
        ]
        ask.return_value = "Jeg kan ikke se noget"
        with pytest.raises(ServiceValidationError):
            await _do(hass, "import_recipe", image=images[:1])
        assert removed.await_count == 3
    assert manager.preferences()["recipe_job"]["state"] == "failed"


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/x",
        "http://localhost:8123/api",
        "http://192.168.1.1",
        "http://[::1]/",
        "file:///etc/passwd",
        "javascript:alert(1)",
        "",
    ],
)
async def test_links_cannot_reach_the_home_network(hass, setup, url) -> None:
    with pytest.raises(ServiceValidationError):
        await _do(hass, "import_recipe", url=url)


async def test_fetching_a_page(hass, setup, aiohttp_client, socket_enabled) -> None:
    """Omdirigering, tegnsæt, fejl og en omdirigering til hjemmenetværket."""
    manager = setup.runtime_data

    async def ok(_request):
        return web.Response(
            body="Æblekage".encode("latin-1"), content_type="text/html", charset="latin-1"
        )

    async def move(_request):
        raise web.HTTPFound("/ok")

    async def loop(_request):
        raise web.HTTPFound("/loop")

    async def inside(_request):
        raise web.HTTPFound("http://192.168.1.1/")

    app = web.Application()
    for path, handler in (("/ok", ok), ("/move", move), ("/loop", loop), ("/inside", inside)):
        app.router.add_get(path, handler)
    client = await aiohttp_client(app)
    base = str(client.make_url("")).rstrip("/")

    async def public(host, _port):
        return not host.startswith("192.168.")

    with patch.object(cookbook_ha, "is_public_host", public):
        text, final = await manager._fetch_page(f"{base}/move")
        assert text == "Æblekage" and final == f"{base}/ok"
        for path in ("/loop", "/inside", "/findes-ikke"):
            with pytest.raises(ServiceValidationError):
                await manager._fetch_page(base + path)


# --- opskrift på en dag ------------------------------------------------------------------------


async def test_cake_goes_on_the_list_and_is_not_scaled_by_itself(hass, setup) -> None:
    """Uden menu: kun kagens varer, i opskriftens mængder. Husstandens størrelse er ligegyldig."""
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE)
    await _plan(hass, 12)
    # Faste varer (mel, sukker, vand) spørges der til. Alt andet skal stå på listen.
    assert set(_items(manager)) == {"æg", "bagepulver", "smør", "mørk chokolade"}
    assert set(_check(manager)) == {"hvedemel", "sukker"}
    assert _items(manager)["smør"] == pytest.approx(0.2)
    assert _items(manager)["mørk chokolade"] == pytest.approx(0.1)
    await _do(hass, "unplan_recipe", id=manager.extras[0].id)
    assert not manager.extras and not manager.rows()
    await _plan(hass, 6)
    assert _items(manager)["smør"] == pytest.approx(0.1)
    state = hass.states.get(entity_id(hass, setup, "menu")).attributes["extras"][0]
    assert "100 g smør" in state["ingredients"] and state["people"] == 6


async def test_shared_items_are_added_together(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    before = _items(manager)["løg"]
    dessert = {"name": "Løgtærte", "minutes": 30, "kind": "side", "servings": 4}
    await _do(hass, "add_recipe", **dessert, ingredients="5 løg")
    extra = await _plan(hass, 4, name="Løgtærte")
    assert _items(manager)["løg"] == before + 5
    await _do(hass, "unplan_recipe", id=extra)
    assert _items(manager)["løg"] == before


async def test_have_you_got_it_at_home(hass, setup) -> None:
    manager = setup.runtime_data
    manager.pantry.add(PantryItem("smør", 500, "g"))
    await _do(hass, "add_recipe", **CAKE)
    extra = await _plan(hass)
    check = _check(manager)
    assert check["hvedemel"]["status"] == "staple" and check["hvedemel"]["text"] == "300 g hvedemel"
    assert check["smør"]["status"] == "pantry" and check["smør"]["have"] is None
    assert "vand" not in check and "mørk chokolade" not in check
    assert "smør" not in _items(manager)

    await _do(hass, "planned_recipe_have", id=extra, item="hvedemel", have=False)
    assert manager.manual_items == ["300 g hvedemel"]
    assert _check(manager)["hvedemel"]["have"] is False
    # Fortryd: varen går af listen igen
    await _do(hass, "planned_recipe_have", id=extra, item="hvedemel", have=True)
    assert manager.manual_items == []
    await _do(hass, "planned_recipe_have", id=extra, item="hvedemel", have=False)
    await _do(hass, "planned_recipe_have", id=extra, have=True)  # resten har vi
    assert manager.extras_state()[0]["unanswered"] == 0
    assert _check(manager)["hvedemel"]["have"] is False and _check(manager)["smør"]["have"]
    # Købt
    row = next(r for r in manager.rows() if r.item is None)
    await manager.async_set_done([row.key], True)
    assert _check(manager)["hvedemel"]["have"] is True
    with pytest.raises(ServiceValidationError):
        await _do(hass, "planned_recipe_have", id=extra, item="guld", have=False)


async def test_missing_staple_for_two_cakes_is_one_row(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE)
    first, second = await _plan(hass, 12), await _plan(hass, 12, days=2)
    for extra in (first, second):
        await _do(hass, "planned_recipe_have", id=extra, item="hvedemel", have=False)
    assert manager.manual_items == ["600 g hvedemel"]
    await _do(hass, "unplan_recipe", id=first)
    assert manager.manual_items == ["300 g hvedemel"]
    await _do(hass, "planned_recipe_done", id=second)
    assert manager.manual_items == []


async def test_a_new_menu_keeps_the_cake(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE)
    await _plan(hass, 12)
    await _do(hass, "generate_plan")
    assert manager.dinners and len(manager.extras) == 1
    assert _items(manager)["smør"] == pytest.approx(0.2) and "kartofler" in _items(manager)
    assert manager.dish_costs[manager.extras[0].key].estimated


async def test_planned_while_the_menu_is_made(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE)
    real = manager.ask_ai
    planned = []

    async def slow(*args, **kwargs):
        if not planned:
            planned.append(await _plan(hass, 12))
        return await real(*args, **kwargs)

    with patch.object(manager, "ask_ai", slow):
        await _do(hass, "generate_plan")
    assert planned and _items(manager)["smør"] == pytest.approx(0.2)
    assert "kartofler" in _items(manager) and not manager.list_stale


async def test_own_dinner_replaces_the_dish_and_the_day_is_skipped(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    await _do(
        hass, "add_recipe", name="Biksemad", minutes=30, servings=2, ingredients="500 g kartofler"
    )
    await _plan(hass, 2, name="Biksemad", replace_dinner=True)
    tomorrow = _today() + timedelta(days=1)
    assert tomorrow not in {d.day for d in manager.dinners} and len(manager.extras) == 1
    await _do(hass, "generate_plan", start_date=_today().isoformat())
    assert tomorrow not in {d.day for d in manager.dinners}


async def test_made_takes_from_the_pantry_and_can_be_undone(hass, setup) -> None:
    manager = setup.runtime_data
    manager.pantry.add(PantryItem("smør", 500, "g"))
    await _do(hass, "add_recipe", **CAKE)
    extra = await _plan(hass)
    await _do(hass, "planned_recipe_done", id=extra)
    assert manager.pantry.get("smør").base_amount().value == pytest.approx(0.3)
    assert not manager.shopping.to_buy and manager.extras_state()[0]["check"] == []
    await _do(hass, "planned_recipe_done", id=extra, done=False)
    assert manager.pantry.get("smør").base_amount().value == pytest.approx(0.5)
    assert "mørk chokolade" in _items(manager)


async def test_the_day_after_it_is_used_and_gone(hass, setup) -> None:
    manager = setup.runtime_data
    manager.pantry.add(PantryItem("smør", 500, "g"))
    await _do(hass, "add_recipe", **CAKE)
    await _plan(hass, days=0)
    assert await manager.async_new_day_extras(_today() + timedelta(days=1)) == 1
    assert not manager.extras
    assert manager.pantry.get("smør").base_amount().value == pytest.approx(0.3)


@pytest.mark.parametrize("to_pantry", [True, False])
async def test_bought_items_are_not_bought_again(hass, setup, to_pantry) -> None:
    hass.config_entries.async_update_entry(
        setup, options={**setup.options, "bought_to_pantry": to_pantry}
    )
    await hass.async_block_till_done()
    manager = setup.runtime_data
    from ..fakes import FakeProvider

    manager._provider = FakeProvider()
    await _do(hass, "add_recipe", **CAKE)
    await _plan(hass)
    await manager.async_set_done([r.key for r in manager.rows()], True)
    await _do(hass, "generate_plan")
    assert "smør" not in _items(manager) and "mørk chokolade" not in _items(manager)
    assert len(manager.extras) == 1


async def test_plans_survive_a_restart(hass, setup) -> None:
    await _do(hass, "add_recipe", **CAKE)
    extra = await _plan(hass)
    await _do(hass, "planned_recipe_have", id=extra, item="hvedemel", have=False)
    assert await hass.config_entries.async_reload(setup.entry_id)
    await hass.async_block_till_done()
    manager = setup.runtime_data
    assert manager.extras[0].id == extra and manager.extra_rows == {"hvedemel": "300 g hvedemel"}
    json.dumps(manager.extras_state())


async def test_limits(hass, setup) -> None:
    await _do(hass, "add_recipe", **CAKE)
    for wrong in ({"days": -1}, {"days": 400}, {"name": "Findes ikke"}):
        with pytest.raises(ServiceValidationError):
            await _plan(hass, **wrong)
    with pytest.raises(vol.Invalid):
        await _plan(hass, people=0)
    for service, data in (("unplan_recipe", {}), ("planned_recipe_done", {})):
        with pytest.raises(ServiceValidationError):
            await _do(hass, service, id="x", **data)


async def test_deleted_list_is_made_again_when_you_ask(hass, setup) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_recipe", **CAKE)
    await _plan(hass)
    await _do(hass, "clear_shopping_list")
    assert not manager.rows() and manager.list_stale
    await _do(hass, "recalculate_shopping_list")
    assert "smør" in _items(manager)


# --- lageret -----------------------------------------------------------------------------------


async def test_the_number_you_write_is_the_number_it_becomes(hass, setup) -> None:
    manager = setup.runtime_data
    manager.pantry.add(PantryItem("hvedemel", 2, "kg"))
    await _do(hass, "update_pantry_item", name="hvedemel", amount=500, unit="g")
    assert manager.pantry.get("hvedemel").text() == "500 g hvedemel"
    await _do(hass, "update_pantry_item", name="hvedemel", amount=0, unit="g")
    assert manager.pantry.get("hvedemel") is None


async def test_manual_search_partial_results(hass, setup) -> None:
    class Page:
        status = 200

        async def __aenter__(self):
            self.content = self
            return self

        async def __aexit__(self, *args):
            pass

        async def iter_chunked(self, size):
            yield json.dumps(
                [
                    {"title": "Suppe", "url": "https://mummum.dk/demo/"},
                    {"title": "Other", "url": "https://k.example/demo"},
                ]
            ).encode()

    def get(url, **kwargs):
        assert kwargs["params"]["search"] == "suppe"
        assert not kwargs["allow_redirects"]
        if not url.startswith("https://mummum.dk/"):
            raise TimeoutError
        return Page()

    with patch.object(cookbook_ha, "async_get_clientsession") as session:
        session.return_value.get.side_effect = get
        out = await _ask(hass, "get_recipes", search="suppe")
    assert out["results"] == [
        {"source": "Mummum", "title": "Suppe", "url": "https://mummum.dk/demo/"}
    ]
    assert len(out["unavailable"]) == 4


async def test_structured_only_skips_ai(hass, setup) -> None:
    manager = setup.runtime_data
    page = f"<title>Suppe</title><p>{'Ingredienser 3 løg ' * 10}</p>"
    with (
        patch.object(manager, "_fetch_page", AsyncMock(return_value=(page, "https://k.example"))),
        patch.object(manager, "ask_ai", AsyncMock()) as ai,
    ):
        await _ask(hass, "import_recipe", url="https://k.example", structured_only=True)
        ai.assert_not_called()


async def test_only_saved_week(hass, setup):
    manager = setup.runtime_data
    await _do(hass, "add_recipe", name="Demo", minutes=20, ingredients="400 g pasta", servings=4)
    later = (_today() + timedelta(days=2)).isoformat()
    with pytest.raises(ServiceValidationError):
        await _plan(hass, name="Demo", week=[{"name": "Missing", "date": later}])
    assert not manager.extras
    await _plan(hass, name="Demo", people=2, week=[{"name": "Demo", "date": later}])
    assert len(manager.extras) == 2
    assert _items(manager)["pasta"] == 0.4  # kg
    with pytest.raises(ServiceValidationError):
        await _plan(hass, name="Demo", week=[])


async def test_selected_web_week(hass, setup, ai_calls):
    manager = setup.runtime_data
    page = (
        PAGE.replace("Æblekage", "Grøntsagssuppe")
        .replace("8 stykker", "4 personer")
        .replace("250 g mel", "400 g pasta")
    )
    links = [{"source": "Mummum", "url": "https://mummum.dk/demo/", "title": "Suppe"}]
    with patch.object(manager, "_fetch_page", AsyncMock(return_value=(page, links[0]["url"]))):
        preview = await manager.preview_web_week(links, 2, 0)
    assert len(preview["rows"]) == 1
    assert not manager.extras
    row = preview["rows"][0]
    await _ask(
        hass,
        "plan_recipe",
        name=row["name"],
        date=row["date"],
        people=2,
        week=[],
        preview=preview["code"],
    )
    assert len(manager.extras) == 1 and not ai_calls
    with pytest.raises(ServiceValidationError):
        await _ask(
            hass,
            "plan_recipe",
            name=row["name"],
            date=row["date"],
            people=2,
            week=[],
            preview=preview["code"],
        )
