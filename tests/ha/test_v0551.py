"""0.55.1: måltider fra fryseren, sprungne dage og "vi spiser ude" følges ad."""

from __future__ import annotations

import json
from datetime import date, timedelta

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from custom_components.menumate.engine.budget import Ledger
from custom_components.menumate.engine.voice import parse

from .test_v0280 import NAMES, _bon, _read, _today, ai  # noqa: F401
from .test_v0460 import do, kitchen, new_menu, prompts  # noqa: F401

# ruff: noqa: F811


def eaten(manager, day) -> list[str]:
    return [e.dish for e in manager.history.entries if e.served_on == day]


async def frozen_day(hass, kitchen):
    """En menu, hvor den sidste dag er et måltid fra fryseren."""
    manager = await new_menu(hass, kitchen)
    first, last = manager.dinners[0].day, manager.dinners[2].day
    await do(hass, "set_freezer_meals", date=first.isoformat(), meals=1)
    await do(hass, "mark_cooked", date=first.isoformat())
    meal = manager.meals[0]["id"]
    await do(hass, "eat_from_freezer", meal=meal, date=last.isoformat())
    return manager, meal, last


async def test_maaltidet_fra_fryseren_taeller_kun_naar_det_er_paa_menuen(hass, kitchen):
    manager, meal, day = await frozen_day(hass, kitchen)
    name = manager.dinners[0].dish.name
    key = day.isoformat()
    assert eaten(manager, day) == [name]

    await do(hass, "remove_dish", date=key)
    assert eaten(manager, day) == []
    await do(hass, "remove_dish", date=key, remove=False)
    assert eaten(manager, day) == [name] and manager.dinners[2].frozen == meal

    await do(hass, "skip_dish", date=key)
    assert eaten(manager, day) == []
    await do(hass, "skip_dish", date=key, skipped=False)
    assert eaten(manager, day) == [name]

    await do(hass, "eat_out", date=key)
    assert eaten(manager, day) == []
    await do(hass, "eat_out", date=key, eating_out=False)
    assert eaten(manager, day) == [name]


async def test_samme_maaltid_kan_ikke_staa_paa_to_dage(hass, kitchen):
    manager, meal, day = await frozen_day(hass, kitchen)
    await do(hass, "skip_dish", date=day.isoformat())
    other = day + timedelta(days=1)
    await do(hass, "eat_from_freezer", meal=meal, date=other.isoformat())
    with pytest.raises(ServiceValidationError):
        await do(hass, "skip_dish", date=day.isoformat(), skipped=False)
    assert manager._left(manager.meals[0]) == 0


async def test_dagen_er_ikke_ude_laengere(hass, kitchen):
    manager, meal, day = await frozen_day(hass, kitchen)
    key = day.isoformat()
    await do(hass, "eat_out", date=key)
    assert manager.out_dates() == [day]
    await do(hass, "eat_from_freezer", meal=meal, date=key)
    assert manager.out_dates() == []

    middle = manager.dinners[1].day
    await do(hass, "eat_out", date=middle.isoformat())
    await do(hass, "plan_party", date=middle.isoformat(), adults=2, dessert=False)
    assert manager.out_dates() == []


async def test_gaester_til_en_ret_der_var_sprunget_over(hass, kitchen):
    manager = await new_menu(hass, kitchen)
    dinner = manager.dinners[1]
    key = dinner.day.isoformat()
    await do(hass, "skip_dish", date=key)
    await do(hass, "plan_party", date=key, adults=2, keep_dish=True, dessert=False)
    assert key not in manager.skipped and eaten(manager, dinner.day) == [dinner.dish.name]
    bought = {i.name for i in manager.shopping.to_buy}
    assert {i.name for i in dinner.dish.ingredients} <= bought


async def test_opskriften_bliver_ikke_haengende_naar_retten_ikke_kan_tages_af(hass, kitchen):
    manager, _, _ = await frozen_day(hass, kitchen)
    await do(
        hass,
        "add_recipe",
        name="Suppe",
        minutes=20,
        ingredients="500 g gulerødder",
        steps="Kog suppen",
    )
    with pytest.raises(ServiceValidationError):
        await do(
            hass,
            "plan_recipe",
            name="Suppe",
            date=dt_util.now().date().isoformat(),
            people=2,
            replace_dinner=True,
        )
    assert manager.extras == []


async def test_en_bon_overlever_fortryd_imens(hass, setup, ai, monkeypatch):
    manager = setup.runtime_data
    ai += [_bon(_today()), json.dumps({"items": NAMES})]
    sort = manager._sort_receipt

    async def meanwhile(lines):
        manager.ledger = Ledger.from_dict(manager.ledger.to_dict())
        return await sort(lines)

    monkeypatch.setattr(manager, "_sort_receipt", meanwhile)
    await _read(hass)
    assert len(manager.ledger.receipts[0].lines) == 4


async def test_spiste_maaltider_findes_ikke_i_soegningen(hass, kitchen):
    manager, _, _day = await frozen_day(hass, kitchen)
    note = f"1 × {manager.dinners[0].day:%d.%m.%Y}"
    assert note in {r["note"] for r in manager.mate_find()}
    manager.note_eaten(manager.dinners[2], True)
    assert note not in {r["note"] for r in manager.mate_find()}


def test_naeste_fredag_paa_en_fredag_er_om_en_uge():
    friday = date(2027, 1, 1)
    week = date(2027, 1, 8)
    assert parse("vi spiser ude næste fredag", friday)[0][0].day == week
    assert parse("we are eating out next friday", friday, "en")[0][0].day == week
    assert parse("vi spiser ude på fredag", friday)[0][0].day == friday
    assert parse("vi spiser ude næste mandag", friday)[0][0].day == date(2027, 1, 4)
