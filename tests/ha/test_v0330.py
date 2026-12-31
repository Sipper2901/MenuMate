"""0.33.0: fjern en ret helt, tjek at det passer, og læg en vare fra kvitteringen på lageret."""

from __future__ import annotations

import random
from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from custom_components.menumate.engine.pantry import PantryItem

from .test_v0150 import _attrs, menu  # noqa: F401
from .test_v0280 import _read, ai  # noqa: F401
from .test_v0300 import _answers, _ask


def _amount(manager, name):
    return next((r.item.amount for r in manager.rows() if r.item and r.item.name == name), None)


def _meatballs(manager):
    """Retten med det hakkede svinekød. Lange retter lægges i weekenden, så dagen skifter."""
    return next(d for d in manager.dinners if d.dish.name.startswith("Frikadeller"))


def _row(manager, name):
    return next(r for r in manager.rows() if (r.item.name if r.item else r.text) == name)


def _kinds(manager):
    return [i["kind"] for i in manager.check_state()["issues"]]


# --- fjern en ret -----------------------------------------------------------------------------


async def test_only_the_part_of_the_dish_leaves_the_list(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    day, dish = _meatballs(manager).day, _meatballs(manager).dish.name
    before = _amount(manager, "kartofler")
    assert _amount(manager, "hakket svinekød")
    out = await _ask(hass, "remove_dish", date=day.isoformat())
    assert out["dish"] == dish and out["list_updated"]
    assert day not in {d.day for d in manager.dinners} and len(manager.dinners) == 2
    assert _amount(manager, "hakket svinekød") is None  # kun den ret brugte det
    assert _amount(manager, "kartofler") == pytest.approx(before * 2 / 3, rel=0.01)
    assert _attrs(hass)["removed_dish"]["dish"] == dish

    await _ask(hass, "remove_dish", date=day.isoformat(), remove=False)
    assert _meatballs(manager).day == day
    assert _amount(manager, "kartofler") == before and _amount(manager, "hakket svinekød")
    assert _attrs(hass)["removed_dish"] is None
    with pytest.raises(ServiceValidationError):
        await _ask(hass, "remove_dish", date=day.isoformat(), remove=False)


async def test_what_is_bought_stays_when_the_dish_goes(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    await manager.async_set_done([_row(manager, "hakket svinekød").key], True)
    spent = manager.economy()["spent"]
    await manager.async_remove_dish(_meatballs(manager).day)
    assert manager.pantry.get("hakket svinekød") and manager.economy()["spent"] == spent


async def test_a_cooked_dish_gives_the_food_back(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    manager.pantry.add(PantryItem("kartofler", 5, "kg"))
    day = manager.dinners[0].day
    await manager.async_mark_cooked(day)
    assert manager.pantry.get("kartofler").amount < 5 and manager.ledger.meal_on(day)
    await manager.async_remove_dish(day)
    assert manager.pantry.get("kartofler").amount == 5 and manager.ledger.meal_on(day) is None


async def test_all_dishes_can_go_and_the_list_is_empty(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    for dinner in list(manager.dinners):
        await manager.async_remove_dish(dinner.day)
    assert not manager.dinners and not manager.rows() and not manager.list_stale


async def test_eating_out_on_the_last_dish(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    for dinner in list(manager.dinners):
        await manager.async_eat_out(dinner.day)
    assert not manager.dinners and not manager.rows()
    await manager.async_eat_out(dinner.day, False)
    assert len(manager.dinners) == 1 and _amount(manager, "kartofler")


async def test_the_dish_goes_even_without_prices(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    with patch.object(manager, "_refresh", side_effect=ServiceValidationError("intet net")):
        out = await manager.async_remove_dish(manager.dinners[0].day)
    assert not out["list_updated"] and len(manager.dinners) == 2 and manager.list_stale


async def test_a_deleted_list_does_not_come_back(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    await manager.async_clear_shopping()
    await manager.async_remove_dish(_meatballs(manager).day)
    assert not manager.rows() and manager.list_stale
    await manager.async_refresh_list()
    assert manager.rows() and _amount(manager, "hakket svinekød") is None


async def test_removed_dish_survives_a_restart(hass, menu) -> None:  # noqa: F811
    day = menu.runtime_data.dinners[0].day
    await menu.runtime_data.async_remove_dish(day)
    assert await hass.config_entries.async_reload(menu.entry_id)
    await hass.async_block_till_done()
    manager = menu.runtime_data
    assert manager.dropped_state()["date"] == day.isoformat()


# --- sprunget over ---------------------------------------------------------------------------


async def test_a_skipped_dish_is_not_shopped_for(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    day, before = _meatballs(manager).day, _amount(manager, "kartofler")
    await manager.async_skip(day)
    assert _amount(manager, "hakket svinekød") is None
    assert _amount(manager, "kartofler") == pytest.approx(before * 2 / 3, rel=0.01)
    await manager.async_skip(day, False)
    assert _amount(manager, "kartofler") == before and _amount(manager, "hakket svinekød")


async def test_leftovers_are_cooked_when_the_first_day_is_skipped(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    day, dish = manager.dinners[0].day, manager.dinners[0].dish.name
    await manager.async_set_leftovers(day)
    assert manager.dinners[1].leftovers_from == day
    await manager.async_skip(day)
    assert manager.dinners[1].leftovers_from is None and manager.dinners[1].dish.name == dish
    assert _amount(manager, "kartofler")
    await manager.async_skip(day, False)
    assert manager.dinners[1].leftovers_from == day


# --- mere af det samme --------------------------------------------------------------------------


async def test_more_of_something_bought_is_open_again(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    day = manager.dinners[0].day
    row = _row(manager, "kartofler")
    await manager.async_set_done([row.key], True)
    first = manager.economy()["spent"]
    await manager.async_set_guests(day, extra_adults=6)
    more = _row(manager, "kartofler")
    assert more.key not in manager.checked  # der mangler mere, så den er ikke købt
    had = manager.pantry.get("kartofler").amount
    await manager.async_set_done([more.key], True)
    assert manager.pantry.get("kartofler").amount > had and manager.economy()["spent"] > first


async def test_more_is_listed_after_the_ticked_were_deleted(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    await manager.async_set_done([_row(manager, "kartofler").key], True)
    await manager.async_clear_checked()
    await manager.async_set_guests(manager.dinners[0].day, extra_adults=6)
    assert _amount(manager, "kartofler")


async def test_the_same_item_twice_in_a_day_counts_twice(hass, setup) -> None:
    manager = setup.runtime_data
    for _ in range(2):
        manager.add_manual("vaskepulver")
        await manager.async_set_paid("manual:vaskepulver", 30)
        await manager.async_clear_checked()
    assert manager.economy()["spent"] == 60
    manager.add_manual("vaskepulver")
    await manager.async_set_paid("manual:vaskepulver", 30)
    await manager.async_set_done(["manual:vaskepulver"], False)
    assert manager.economy()["spent"] == 60  # kun det sidste kryds er fortrudt


# --- passer det? ----------------------------------------------------------------------------


async def test_estimates_can_be_removed_when_everything_else_is_gone(hass, setup, ai) -> None:  # noqa: F811
    manager = setup.runtime_data
    for text, price in (("smør", 4.95), ("øko appelsin", 20)):
        manager.add_manual(text)
        await manager.async_set_paid(f"manual:{text}", price)
    ai += _answers(("SMØR", 4.95, "smør"), ("APPELSINER", 20.0, "appelsiner"), store="REMA 1000")
    receipt = (await _read(hass))["receipt_id"]
    assert _kinds(manager).count("estimate") == 0
    await manager.async_clear_shopping()
    await manager.async_remove_receipt(receipt)
    assert manager.economy()["spent"] == 24.95 and manager.economy()["estimates"] == 2
    left = await _ask(hass, "fix_economy", id="estimate", action="remove")
    assert left["ok"] and left["fixed"] == 2 and manager.economy()["spent"] == 0


async def test_an_estimate_is_joined_with_its_receipt(hass, setup, freezer) -> None:
    manager = setup.runtime_data
    # En onsdag midt i måneden: kvitteringen skal være fra ugen før, men fra samme måned.
    today = dt_util.now().date()
    while today.weekday() != 2 or today.day < 8:
        today += timedelta(days=1)
    freezer.move_to(f"{today} 11:00:00+00:00")
    manager.add_manual("kokosmel")
    await manager.async_set_paid("manual:kokosmel", 15)
    await manager.async_add_receipt(100, day=today - timedelta(days=6), store="Netto")
    receipt = manager.ledger.receipts[0].id
    await _ask(hass, "add_receipt_line", id=receipt, name="kokosmel", price=100, amount="200 g")
    assert manager.economy()["spent"] == 115 and _kinds(manager) == ["link"]
    await _ask(hass, "fix_economy", id="safe")
    assert manager.economy()["spent"] == 100 and _ok(manager)


def _ok(manager):
    return manager.check_state()["ok"]


async def test_kept_estimates_are_not_asked_about_again(hass, setup) -> None:
    manager = setup.runtime_data
    manager.add_manual("vaskepulver")
    await manager.async_set_paid("manual:vaskepulver", 30)
    issue = manager.check_state()["issues"][0]
    assert issue["kind"] == "estimate" and "vaskepulver" in issue["text"]
    await _ask(hass, "fix_economy", id=issue["id"], action="keep")
    assert _ok(manager) and manager.economy()["spent"] == 30


async def test_removing_an_estimate_unticks_and_empties_the_pantry(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    row = _row(manager, "kartofler")
    await manager.async_set_done([row.key], True)
    issue = next(i for i in manager.check_state()["issues"] if i["kind"] == "estimate")
    await _ask(hass, "fix_economy", id=issue["id"], action="remove")
    assert row.key not in manager.checked and manager.pantry.get("kartofler") is None
    assert manager.economy()["spent"] == 0


async def test_food_that_vanished_can_come_back_or_be_used(hass, setup, ai) -> None:  # noqa: F811
    manager = setup.runtime_data
    ai += _answers(("PASTA", 10.0, "pasta"), ("SMØR 200 G", 25.0, "smør"), store="Netto")
    await _read(hass)
    await manager.async_remove_pantry("smør")
    await manager.async_remove_pantry("pasta")
    gone = [i for i in manager.check_state()["issues"] if i["kind"] == "gone"]
    assert len(gone) == 2 and any("200 g smør" in i["text"] for i in gone)
    butter = next(i for i in gone if "smør" in i["text"])
    await _ask(hass, "fix_economy", id=butter["id"], action="back")
    assert manager.pantry.get("smør").amount == 0.2
    await _ask(hass, "fix_economy", id="gone", action="used")
    assert "gone" not in _kinds(manager) and manager.pantry.get("pasta") is None
    with pytest.raises(ServiceValidationError):
        await manager.async_remove_pantry("smør")
        gone = manager.check_state()["issues"][0]
        await _ask(hass, "fix_economy", id=gone["id"], action="recalc")


async def test_double_receipts_and_wrong_sums_are_found(hass, setup) -> None:
    manager = setup.runtime_data
    today = dt_util.now().date()
    await manager.async_add_receipt(100, store="Netto")
    await manager.async_add_receipt(100, day=today - timedelta(days=1), store="Netto")
    assert _kinds(manager) == ["duplicate"]
    copy = manager.check_state()["issues"][0]["id"]
    await _ask(hass, "fix_economy", id=copy, action="remove")
    assert _ok(manager) and manager.economy()["spent"] == 100
    receipt = manager.ledger.receipts[0].id
    await _ask(hass, "add_receipt_line", id=receipt, name="laks", price=130, amount="1 kg")
    assert _kinds(manager) == ["sum_over"]
    await _ask(hass, "fix_economy", id=f"sum:{receipt}", action="set")
    assert _ok(manager) and manager.economy()["spent"] == 130


# --- læg på lageret fra kvitteringen --------------------------------------------------------


async def test_one_item_from_the_receipt_goes_back(hass, setup, ai) -> None:  # noqa: F811
    manager = setup.runtime_data
    ai += _answers(("SMØR 200 G", 25.0, "smør"), ("SÆBE", 10.0, "sæbe"), store="Netto")
    receipt = (await _read(hass))["receipt_id"]
    lines = (await _ask(hass, "get_receipt", id=receipt))["lines"]
    assert lines[0]["here"] == "200 g" and lines[0]["food"] and not lines[1]["food"]
    with pytest.raises(ServiceValidationError, match="allerede"):
        await _ask(hass, "store_receipt_line", id=receipt, line=0)
    await manager.async_remove_pantry("smør")
    assert (await _ask(hass, "get_receipt", id=receipt))["lines"][0]["here"] == ""
    assert (await _ask(hass, "store_receipt_line", id=receipt, line=0))["item"] == "200 g smør"
    await manager.async_update_pantry("smør", delta=-0.05, unit="kg")
    await _ask(hass, "store_receipt_line", id=receipt, line=0, text="SMØR 200 G")
    assert manager.pantry.get("smør").amount == 0.2  # fyldt op, ikke lagt til
    with pytest.raises(ServiceValidationError):
        await _ask(hass, "store_receipt_line", id=receipt, line=1)
    await manager.async_remove_receipt(receipt)
    assert manager.pantry.get("smør") is None


# --- tilfældige forløb ----------------------------------------------------------------------


@pytest.mark.parametrize("seed", range(40))
async def test_whatever_you_do_it_can_be_made_to_match(hass, menu, seed, freezer) -> None:  # noqa: F811
    """Vilkårlige tryk i vilkårlig rækkefølge: summen passer, og alt kan rettes til sidst."""
    # Købene og perioden nedenfor skal ligge på samme lokale dato, også ved midnat.
    freezer.move_to(dt_util.now().replace(hour=12, minute=0, second=0, microsecond=0))
    rnd = random.Random(seed)
    manager = menu.runtime_data
    today = dt_util.now().date()

    async def tick():
        if rows := manager.rows():
            row = rnd.choice(rows)
            await manager.async_set_done([row.key], row.key not in manager.checked)

    async def own():
        name = rnd.choice(["smør", "vaskepulver", "ris"])
        manager.add_manual(name)
        await manager.async_set_paid(f"manual:{name}", rnd.randint(5, 40))

    async def receipt():
        await manager.async_add_receipt(rnd.randint(20, 200), store=rnd.choice(["Netto", ""]))
        found = rnd.choice(manager.ledger.receipts)
        name = rnd.choice(["smør", "kartofler", "ris"])
        await manager.async_add_line(found.id, name=name, price=12, amount="1 kg")

    async def drop_receipt():
        if manager.ledger.receipts:
            await manager.async_remove_receipt(rnd.choice(manager.ledger.receipts).id)

    async def dish():
        if manager.dinners:
            day = rnd.choice(manager.dinners).day
            await rnd.choice(
                [
                    manager.async_remove_dish,
                    manager.async_skip,
                    manager.async_mark_cooked,
                    lambda d: manager.async_skip(d, False),
                    lambda d: manager.async_set_guests(d, extra_adults=rnd.randint(0, 5)),
                ]
            )(day)

    async def undo():
        if manager.dropped_state():
            await manager.async_remove_dish(today, False)

    async def clear():
        await rnd.choice([manager.async_clear_checked, manager.async_clear_shopping])()

    async def eat():
        if manager.pantry.items:
            await manager.async_remove_pantry(rnd.choice(manager.pantry.items).name)

    async def recount():
        if manager.dinners:
            await manager.async_refresh_list()

    steps = [tick, tick, tick, own, receipt, drop_receipt, dish, undo, clear, eat, recount]
    for _ in range(40):
        try:
            await rnd.choice(steps)()
        except ServiceValidationError:
            continue
        eco = manager.economy()
        assert eco["spent"] == pytest.approx(eco["actual"] + eco["estimated"])
        assert all((i.amount or 0) > 0 for i in manager.pantry.items if i.amount is not None)
        bought = manager.purchases_state(today.replace(day=1), today)
        assert bought["total"] == pytest.approx(eco["spent"])
        for row in manager.rows():  # en åben vare fra menuen er ikke også talt med som købt
            if row.item and row.key not in manager.checked:
                assert f"{manager.menu_id}|{row.key}" not in manager.ledger.purchases
    for issue in ("safe", "sum", "duplicate", "estimate", "gone") * 3:  # det ene kan vise det andet
        for action in ("remove", "used", "set"):
            try:
                await manager.async_fix(issue, action)
            except ServiceValidationError:
                continue
    assert set(_kinds(manager)) <= {"list", "date"}, manager.check_state()
    assert manager.economy()["estimated"] == 0
