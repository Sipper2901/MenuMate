"""0.49.0: ✨-menuen, delte opskrifter og madplanen på pause, mens I er væk."""

from __future__ import annotations

import json
from datetime import date, timedelta

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.menumate import mates
from custom_components.menumate.engine.webrecipe import read_page

from .test_v0150 import _do, menu  # noqa: F401

RECIPE = {
    "name": "Kage <b>& te</b>",
    "minutes": 40,
    "servings": 12,
    "makes": "stykker",
    "ingredients": "Bund:\n200 g mel\n2 æg\nCreme:\n2 dl fløde",
    "steps": "Bag bunden.\nPisk </script><script>alert(1)</script> fløden.",
    "kind": ["cake"],
    "source": "https://eksempel.dk/kage",
}


async def _ask(hass, service, **data):
    return await hass.services.async_call(
        "menumate", service, data, blocking=True, return_response=True
    )


def _plan(manager):
    return [(d.day, d.dish.name, d.is_leftovers) for d in manager.dinners]


async def test_a_trip_empties_the_menu_and_coming_home_fills_it_again(hass, menu):  # noqa: F811
    manager, today = menu.runtime_data, dt_util.now().date()
    before, shopping = _plan(manager), [i.display for i in manager.shopping.items]
    assert len(before) == 3
    own = today + timedelta(days=1)
    await manager.async_eat_out(own)  # har I selv bestemt, og den må ikke komme tilbage
    middle = _plan(manager)

    back = today + timedelta(days=2)
    lines = await mates.call(hass, "menumate", "trip", True, back)
    assert "1" in lines[0]
    assert all(d >= back for d, *_ in _plan(manager))
    assert manager.save_mates()["away"]["back"] == back.isoformat()

    assert await mates.call(hass, "menumate", "trip", False, None)
    assert _plan(manager) == middle
    assert manager.away is None and list(manager.eating_out) == [own.isoformat()]
    await manager.async_eat_out(own, False)
    assert _plan(manager) == before
    assert [i.display for i in manager.shopping.items] == shopping


async def test_no_automatic_menu_while_nobody_is_home(hass, menu):  # noqa: F811
    manager = menu.runtime_data
    monday = date(2030, 1, 7)
    manager.away = {"days": [], "back": None}
    assert await manager.async_auto_menu(monday) is False and manager.retry is None
    manager.away["back"] = "2030-01-14"
    assert manager.away_all_week(monday)
    manager.away["back"] = "2030-01-12"
    assert not manager.away_all_week(monday)
    manager.load_mates({"away": {"days": ["2030-01-07"], "back": "2030-01-12"}})
    assert manager.away == {"days": ["2030-01-07"], "back": "2030-01-12"}


async def test_what_is_missing_and_one_tap_to_fix_it(hass, setup, monkeypatch):
    manager = setup.runtime_data
    monkeypatch.setattr(
        "custom_components.menumate.post.phones", lambda _h: {"person.a": "mobile_app_a"}
    )
    async_mock_service(hass, "notify", "mobile_app_a")
    rows = {r["id"]: r for r in manager.mate_setup()}
    assert not rows["phones"]["done"] and "week" not in rows
    await manager.async_mate_use_setup(["phones"])
    await hass.async_block_till_done()
    manager = setup.runtime_data
    assert manager.options["notify_target"] == ["notify.mobile_app_a"]
    await manager.async_mate_use_setup(["week"])
    assert manager.options["week_report"] is True
    assert all(r["done"] for r in manager.mate_setup())


async def test_saved_counts_this_month_and_this_year(hass, setup):
    manager, today = setup.runtime_data, dt_util.now().date()
    manager.rescued = [
        {"day": today.isoformat(), "name": "fløde", "value": 12.5},
        {"day": f"{today.year - 1}-12-31", "name": "ost", "value": 40},
    ]
    offers, rescued = manager.mate_saved()
    assert (rescued["month"], rescued["year"], rescued["guess"]) == (12.5, 12.5, True)
    assert (offers["month"], offers["year"]) == (0, 0)


async def test_a_receipt_from_the_menu_is_read_and_the_photo_is_gone(hass, setup, tmp_path):
    manager, seen = setup.runtime_data, []
    hass.config.media_dirs = {"local": str(tmp_path)}

    async def read(media, **_):
        file = tmp_path / media.rsplit("/", 1)[1]
        seen.append((media, file.read_bytes()))
        raise ServiceValidationError("nej")  # også når det går galt, skal billedet væk

    manager.async_read_receipt = read
    answer = await mates.call(hass, "menumate", "receipt", b"\xff\xd8\xffbon", "jpg")
    assert answer["did"]
    await hass.async_block_till_done(wait_background_tasks=True)
    assert seen[0][0].startswith("media-source://media_source/local/menumate-")
    assert seen[0][1] == b"\xff\xd8\xffbon" and list(tmp_path.iterdir()) == []
    assert await manager.async_mate_receipt(b"x", "../exe") is None


async def test_a_shared_recipe_can_be_read_by_anyone_with_the_link(
    hass, setup, hass_client_no_auth
):
    manager = setup.runtime_data
    hass.config.internal_url = "http://192.168.1.10:8123"
    hass.config.external_url = "https://hjem.eksempel.dk"
    await _do(hass, "add_recipe", **RECIPE)
    got = await _ask(hass, "share_recipe", name=RECIPE["name"])
    assert [x["kind"] for x in got["links"]] == ["external", "internal"]
    assert "2 dl fløde" in got["text"]
    path = got["links"][0]["url"].removeprefix("https://hjem.eksempel.dk")

    client = await hass_client_no_auth()
    answer = await client.get(path)
    page = await answer.text()
    assert (
        answer.status == 200 and "default-src 'none'" in answer.headers["Content-Security-Policy"]
    )
    assert "<b>&" not in page and "<script>alert" not in page
    for private in ("Simon", "Emil", "Frikadeller"):  # kun den ene opskrift, aldrig husstanden
        assert private not in page
    draft = read_page(page, "https://hjem.eksempel.dk" + path).draft  # en anden MenuMate henter den
    assert (
        draft.servings == 12
        and draft.minutes == 40
        and draft.sections == ("Bund",) * 2 + ("Creme",)
    )

    assert (await client.get(path[:-1])).status == 404
    again = await _ask(hass, "share_recipe", name=RECIPE["name"])
    assert again["links"] == got["links"]
    manager.load_shares(json.loads(json.dumps(manager.save_cookbook())))
    assert (await client.get(path)).status == 200
    manager.shares[path.rsplit("/", 1)[1]]["until"] = "2020-01-01T00:00:00+00:00"
    assert (await client.get(path)).status == 404

    fresh = (await _ask(hass, "share_recipe", name=RECIPE["name"]))["links"][0]["url"]
    await _do(hass, "stop_sharing_recipe", name=RECIPE["name"])
    assert (await client.get(fresh.removeprefix("https://hjem.eksempel.dk"))).status == 404
    with pytest.raises(ServiceValidationError):
        await _ask(hass, "share_recipe", name="Findes ikke")


async def test_a_recipe_from_a_message_becomes_a_draft(hass, setup, ai_calls):
    await _do(hass, "add_recipe", **RECIPE)
    text = (await _ask(hass, "share_recipe", name=RECIPE["name"]))["text"]
    calls = len(ai_calls)
    draft = await _ask(hass, "import_recipe", text=text)
    assert len(ai_calls) == calls  # MenuMates egen tekst kræver ingen AI
    assert draft["servings"] == 12 and draft["makes"] == "stykker"
    assert setup.runtime_data.recipe_draft is not None


@pytest.fixture(autouse=True)
async def _web(hass):
    assert await async_setup_component(hass, "http", {})
