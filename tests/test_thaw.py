"""0.18.0: hvor længe maden tør op, og hvornår den tidligst kan bruges."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

import pytest

from engine.ai_output import Dish, Ingredient
from engine.pantry import Pantry, PantryItem
from engine.planner import PlannedDinner
from engine.service import PlanSettings, thaw_later
from engine.thaw import dish_needs, earliest_day, keep_days, needs_thaw, take_out_day, thaw_hours

TUESDAY = date(2026, 12, 22)


def _frozen(name: str, amount: float | None = None, unit: str | None = None) -> PantryItem:
    return PantryItem(name, amount, unit, frozen=True)


@pytest.mark.parametrize(
    ("item", "hours"),
    [
        (_frozen("hakket oksekød", 500, "g"), 24),
        (_frozen("hakket oksekød", 5, "kg"), 24),  # flere bakker tør op samtidig
        (_frozen("kyllingebryst", 1, "kg"), 24),
        (_frozen("laksefilet"), 24),
        (_frozen("hel kylling", 1.4, "kg"), 24),
        (_frozen("flæskesteg", 1.8, "kg"), 24),
        (_frozen("flæskesteg", 2.5, "kg"), 48),
        (_frozen("kalkun", 7, "kg"), 96),
        (_frozen("kalkun", 1, "stk"), 72),
        (_frozen("kalkunbryst", 3, "kg"), 24),
        (_frozen("kogt skinke i skiver", 3, "kg"), 24),
        (_frozen("rugbrød"), 12),
    ],
)
def test_hours(item, hours):
    assert thaw_hours(item) == hours


def test_what_needs_to_thaw():
    assert needs_thaw(_frozen("hakket oksekød"))
    assert not needs_thaw(PantryItem("hakket oksekød"))
    assert not needs_thaw(_frozen("broccoli"))
    assert keep_days(_frozen("hakket oksekød")) == 1 and keep_days(_frozen("oksesteg")) == 3


@pytest.mark.parametrize(
    ("at", "hours", "dinner", "days"),
    [
        (time(10, 30), 24, None, 1),
        (time(18, 0), 24, time(17, 30), 1),  # beskeden kl. 18 passer til næste dags aftensmad
        (time(23, 0), 24, time(18, 0), 2),  # for sent på aftenen
        (time(18, 0), 48, None, 2),
        (time(18, 0), 96, None, 4),
        (time(8, 0), 12, None, 0),  # brød taget op om morgenen
    ],
)
def test_earliest_day(at, hours, dinner, days):
    found = earliest_day(datetime.combine(TUESDAY, at), hours, dinner)
    assert found == TUESDAY + timedelta(days=days)


def test_take_out_day():
    friday = date(2026, 12, 25)
    assert take_out_day(friday, 24, 18) == date(2026, 12, 24)
    assert take_out_day(friday, 72, 18) == date(2026, 12, 22)
    assert take_out_day(friday, 24, 23) == date(2026, 12, 23)


def _dish(name: str, item: str, minutes: int = 30) -> Dish:
    return Dish(name, minutes, "", (Ingredient(item, 500, "g"),), ())


def _plan(*dishes: Dish) -> list[PlannedDinner]:
    return [PlannedDinner(TUESDAY + timedelta(days=i), d) for i, d in enumerate(dishes)]


def _order(plan) -> list[str]:
    return [p.dish.name for p in plan]


def test_frozen_dishes_are_moved_to_a_day_that_works():
    pantry = Pantry([_frozen("hakket oksekød", 1, "kg"), _frozen("oksesteg", 3, "kg")])
    settings = PlanSettings(now=datetime.combine(TUESDAY, time(9)))
    plan = _plan(
        _dish("Steg", "oksesteg"),
        _dish("Bøf", "hakket oksekød"),
        _dish("Suppe", "porre"),
        _dish("Fisk", "torsk"),
    )
    moved = thaw_later(plan, pantry, settings)
    assert _order(moved) == ["Suppe", "Bøf", "Steg", "Fisk"]
    assert [p.day for p in moved] == [p.day for p in plan]
    # Uden et tidspunkt, eller uden noget i fryseren, røres rækkefølgen ikke
    assert thaw_later(plan, pantry, PlanSettings()) == plan
    assert thaw_later(plan, Pantry(), settings) == plan


def test_time_limits_are_kept_when_moving():
    pantry = Pantry([_frozen("hakket oksekød")])
    settings = PlanSettings(
        now=datetime.combine(TUESDAY, time(9)), max_minutes=60, day_minutes=((2, 20),)
    )
    plan = _plan(
        _dish("Lang", "hakket oksekød", 60), _dish("Kort", "porre", 20), _dish("Fri", "torsk", 30)
    )
    assert _order(thaw_later(plan, pantry, settings)) == ["Fri", "Kort", "Lang"]


def test_dish_needs():
    pantry = Pantry([_frozen("hakket oksekød", 1, "kg"), _frozen("ærter")])
    dish = Dish(
        "A", 30, "", (Ingredient("hakket oksekød", 500, "g"), Ingredient("ærter", 200, "g")), ()
    )
    assert [(n.item.name, n.hours) for n in dish_needs(dish, pantry)] == [("hakket oksekød", 24)]
