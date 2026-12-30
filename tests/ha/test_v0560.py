"""0.56.0: gem en god uge, brug den igen med nye priser, og se ugens næring."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from custom_components.menumate.engine.ai_output import Dish, Ingredient
from custom_components.menumate.engine.planner import PlannedDinner
from custom_components.menumate.engine.weeks import SavedDish, place, week_nutrition

from .test_v0460 import do, kitchen, menu_state, new_menu, prompts  # noqa: F401

# ruff: noqa: F811

MONDAY = date(2027, 1, 4)


def dish(name: str, *items: tuple[str, float]) -> Dish:
    rows = tuple(Ingredient(n, g, "g") for n, g in items or (("løg", 100),))
    return Dish(name=name, description="", minutes=20, base_servings=4, ingredients=rows, steps=())


def days(*numbers: int) -> list[date]:
    return [MONDAY + timedelta(days=n) for n in numbers]


def test_retterne_kommer_paa_de_samme_ugedage():
    rows = [SavedDish(0, dish("A")), SavedDish(2, dish("B")), SavedDish(4, dish("C"))]
    got = place(rows, days(0, 1, 2, 3, 4, 5, 6), days(1, 3, 5, 6))
    assert {d.weekday(): x.name for d, x in got.dishes.items()} == {0: "A", 2: "B", 4: "C"}
    assert not got.left


def test_en_optaget_dag_flytter_retten_til_en_tom_dag():
    rows = [SavedDish(0, dish("A")), SavedDish(2, dish("B")), SavedDish(4, dish("C"))]
    got = place(rows, days(1, 3, 4), days(3))  # tirsdag har allerede en ret
    assert {d.weekday(): x.name for d, x in got.dishes.items()} == {3: "A", 4: "C"}
    assert got.left == ["B"]


def test_rester_foelger_med_men_ikke_paa_en_dag_med_en_ret():
    rows = [SavedDish(0, dish("A"), True), SavedDish(2, dish("B"), True), SavedDish(3, dish("C"))]
    got = place(rows, days(0, 1, 2, 3), [])
    assert got.leftovers == {days(1)[0]: days(0)[0]}
    assert set(got.dishes) == set(days(0, 2, 3))


def test_ugens_naering_er_et_gennemsnit():
    fish = dish("Laks", ("laks", 500), ("broccoli", 400), ("kartofler", 800))
    pasta = dish("Pasta", ("pasta", 400), ("squash", 200))
    odd = dish("Mystik", ("ukendt ting", 900))
    rows = [PlannedDinner(d, x) for d, x in zip(days(0, 1, 2, 7), (fish, pasta, odd, pasta))]  # noqa: B905
    first, second = week_nutrition(rows)
    assert (first["dinners"], first["known"], first["fish_days"]) == (3, 2, 1)
    assert first["fish_g"] == 125 and first["greens_g"] == 50
    fish_kcal = (500 * 2 + 400 * 0.34 + 800 * 0.75) / 4
    pasta_kcal = (400 * 3.55 + 200 * 0.18) / 4
    assert abs(first["kcal"] - (fish_kcal + pasta_kcal) / 2) <= 1
    assert second["monday"] == days(7)[0].isoformat() and second["known"] == 1
    only = week_nutrition([PlannedDinner(MONDAY, odd)])[0]
    assert only["known"] == 0 and "kcal" not in only
    assert week_nutrition([]) == []


@pytest.fixture
def monday(freezer):
    """Mandag formiddag, så der er en hel uge at arbejde med."""
    today = dt_util.now().date()
    start = today + timedelta(days=7 - today.weekday())
    freezer.move_to(datetime(start.year, start.month, start.day, 9, tzinfo=dt_util.UTC))
    return start


async def saved(hass, entry, **data):
    manager = await new_menu(hass, entry)
    await do(hass, "save_week", **data)
    return manager


async def test_gem_og_brug_i_naeste_uge(hass, monday, kitchen, prompts):
    manager = await saved(hass, kitchen, name="  Den  gode ")
    names = [d.dish.name for d in manager.dinners]
    asked = len(prompts)
    week = menu_state(hass, kitchen)["saved_weeks"][0]
    assert week["name"] == "Den gode" and [d["dish"] for d in week["dishes"]] == names

    await do(hass, "use_week", id=week["id"], period="next_week")
    assert len(prompts) == asked  # AI'en er ikke spurgt
    later = [d for d in manager.dinners if d.day >= monday + timedelta(days=7)]
    assert [d.dish.name for d in later] == names
    assert [d.dish.name for d in manager.dinners if d not in later] == names  # denne uge er der
    assert manager.shopping.items and manager.carried == set()
    assert len([e for e in manager.history.entries if e.dish == names[0]]) == 2
    assert menu_state(hass, kitchen)["saved_weeks"][0]["used"] == monday.isoformat()


async def test_kun_de_valgte_dage_og_aldrig_samme_navn(hass, monday, kitchen):
    manager = await new_menu(hass, kitchen)
    day = manager.dinners[1].day
    for _ in range(2):
        await do(hass, "save_week", dates=[day.isoformat()])
    new, old = menu_state(hass, kitchen)["saved_weeks"]
    assert new["name"] == f"{old['name']} (2)" and len(new["dishes"]) == 1
    with pytest.raises(ServiceValidationError):
        await do(hass, "save_week", dates=["2020-01-01"])


async def test_koebt_ind_til_dagen_bliver_ikke_koebt_igen(hass, monday, kitchen):
    manager = await saved(hass, kitchen)
    await manager.async_set_done([r.key for r in manager.rows()], True)
    keys = {d.day.isoformat() for d in manager.dinners}
    await do(hass, "use_week", id=manager.weeks[0]["id"], period="next_week")
    assert manager.carried == keys


async def test_gaester_og_lavet_mad_bliver_staaende(hass, monday, kitchen):
    manager = await saved(hass, kitchen)
    first, second, third = (d.day for d in manager.dinners)
    await do(hass, "mark_cooked", date=first.isoformat())
    await do(hass, "eat_out", date=second.isoformat())
    await do(hass, "set_day_guests", date=third.isoformat(), extra_adults=2)
    before = manager.dinners[0]
    await do(hass, "use_week", id=manager.weeks[0]["id"], period="rest_of_week")
    now = {d.day: d for d in manager.dinners}
    assert now[first] == before and second not in now
    assert now[third].extra_adults == 2 and manager.out_dates() == [second]
    assert len(now) == 4  # den første og den anden ret er flyttet til tomme dage


async def test_en_sprunget_dag_faar_en_ny_ret(hass, monday, kitchen):
    manager = await saved(hass, kitchen)
    day = manager.dinners[0].day
    await do(hass, "skip_dish", date=day.isoformat())
    await do(hass, "use_week", id=manager.weeks[0]["id"], period="rest_of_week")
    assert manager.skipped == set() and manager.shopping.items


async def test_allergi_stopper_retten_men_ikke_resten(hass, monday, kitchen):
    manager = await saved(hass, kitchen)
    await do(hass, "set_allergies", person="Emil", items="fisk")
    await do(hass, "use_week", id=manager.weeks[0]["id"], period="next_week")
    later = [d.dish.name for d in manager.dinners if d.day >= monday + timedelta(days=7)]
    assert "Laks i fad" not in later and len(later) == 2
    assert any("Laks i fad" in n for n in manager.notes)


async def test_slet_og_fortryd_og_genstart(hass, monday, kitchen):
    manager = await saved(hass, kitchen)
    week = dict(manager.weeks[0])
    key = (await do(hass, "remove_week", answer=True, id=week["id"]))["undo"]
    assert manager.weeks == []
    with pytest.raises(ServiceValidationError):
        await do(hass, "use_week", id=week["id"])
    assert await manager.async_undo(key) and manager.weeks == [week]
    await hass.config_entries.async_reload(kitchen.entry_id)
    await hass.async_block_till_done()
    assert kitchen.runtime_data.weeks == [week]


async def test_oedelagte_uger_vaelter_ikke_starten(hass, kitchen):
    manager = kitchen.runtime_data
    good = SavedDish(0, dish("A")).to_dict()
    row = {"id": "a", "name": "A", "saved": "2027-01-04"}
    manager.load_weeks(
        {"weeks": [{**row, "dishes": [good]}, {**row, "dishes": [{"weekday": 9}]}, row, 3, None]}
    )
    assert [w["id"] for w in manager.weeks] == ["a"]
