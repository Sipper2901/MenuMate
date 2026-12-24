"""0.34.0: vælg, hvilke dage en ny menu dækker: fra i dag, resten af ugen eller næste mandag."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
import voluptuous as vol
from homeassistant.exceptions import ServiceValidationError

from custom_components.menumate.engine.planner import next_monday, rest_of_week

from ..fakes import FakeProvider
from .test_integration import entity_id
from .test_v0150 import _do

THURSDAY = date(2026, 12, 24)


def test_rest_of_week() -> None:
    assert rest_of_week(THURSDAY, 7) == [THURSDAY + timedelta(days=i) for i in range(4)]
    assert rest_of_week(THURSDAY, 2) == [THURSDAY, date(2026, 12, 25)]
    assert rest_of_week(THURSDAY, 7, (0, 4, 6)) == [date(2026, 12, 25), date(2026, 12, 27)]
    assert rest_of_week(THURSDAY, 7, (0, 1)) == []
    assert rest_of_week(date(2026, 12, 27), 7) == [date(2026, 12, 27)]  # søndag
    assert next_monday(THURSDAY) == next_monday(date(2026, 12, 27)) == date(2026, 12, 28)
    assert next_monday(date(2026, 12, 28)) == date(2027, 1, 4)


@pytest.fixture
def friday(freezer) -> date:
    # Den nærmeste fredag, så login og tilbud i testopsætningen stadig gælder
    day = date.today() + timedelta(days=(4 - date.today().weekday()) % 7)
    freezer.move_to(f"{day} 11:00:00+00:00")
    return day


def _days(manager) -> list[date]:
    return [d.day for d in manager.dinners]


async def test_rest_of_week_stops_on_sunday(hass, friday, setup) -> None:
    hass.config_entries.async_update_entry(setup, options={**setup.options, "dinners": 7})
    await hass.async_block_till_done()  # valget genindlæser MenuMate
    manager = setup.runtime_data
    manager._provider = FakeProvider()
    await _do(hass, "generate_plan", period="rest_of_week")
    assert _days(manager) == [friday + timedelta(days=i) for i in range(3)]
    with pytest.raises(vol.Invalid):
        await _do(hass, "generate_plan", period="next_week", start_date=friday.isoformat())


@pytest.mark.parametrize("bought", [False, True])
async def test_rest_of_week_leaves_next_week_alone(hass, friday, setup, bought) -> None:
    manager = setup.runtime_data
    await _do(hass, "generate_plan", period="next_week")
    next_week = list(manager.dinners)
    assert next_week[0].day == friday + timedelta(days=3)
    if bought:
        manager.checked = {r.key for r in manager.rows()}
    await _do(hass, "generate_plan", period="rest_of_week")
    assert [d for d in manager.dinners if d.day >= next_week[0].day] == next_week
    new = [d for d in manager.dinners if d not in next_week]
    assert new and all(friday <= d.day < next_week[0].day for d in new)
    assert manager.carried == ({d.day.isoformat() for d in next_week} if bought else set())
    needed = {i.name for i in manager.shopping.items}
    old_only = {i.match_name for d in next_week for i in d.dish.ingredients} - {
        i.match_name for d in new for i in d.dish.ingredients
    }
    assert old_only and bool(needed & old_only) is not bought


@pytest.mark.parametrize(("ahead", "first"), [(0, 0), (1, 2), (2, 1)])
async def test_the_button_does_not_run_into_next_week(hass, friday, setup, freezer, ahead, first):
    """Fredag: til og med søndag. Lørdag og søndag: fra mandag."""
    manager, day = setup.runtime_data, friday + timedelta(days=ahead)
    freezer.move_to(f"{day} 11:00:00+00:00")
    button = entity_id(hass, setup, "generate")
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    assert _days(manager)[0] == day + timedelta(days=first)
    assert ahead or _days(manager)[-1] <= friday + timedelta(days=2)


async def test_no_chosen_days_left_this_week(hass, friday, setup, ai_calls) -> None:
    with pytest.raises(ServiceValidationError, match="ingen valgte dage"):
        await _do(hass, "generate_plan", period="rest_of_week", days=["mon", "tue"])
    assert not ai_calls


@pytest.mark.parametrize("bought", [False, True])
async def test_next_week_keeps_this_week(hass, friday, setup, bought) -> None:
    manager = setup.runtime_data
    await _do(hass, "generate_plan", period="rest_of_week")
    this_week = list(manager.dinners)
    if bought:
        manager.checked = {r.key for r in manager.rows()}
    await _do(hass, "generate_plan", period="next_week")
    new = [d for d in manager.dinners if d not in this_week]
    assert manager.dinners == [*this_week, *new]
    assert new and new[0].day == friday + timedelta(days=3)
    # Kun de dage, der ikke er købt ind til, skal stadig på listen.
    kept = {d.day.isoformat() for d in this_week}
    assert manager.carried == (kept if bought else set())
    needed = {i.name for i in manager.shopping.items}
    new_only = {i.match_name for d in new for i in d.dish.ingredients}
    old_only = {i.match_name for d in this_week for i in d.dish.ingredients} - new_only
    assert old_only
    assert bool(needed & old_only) is not bought
