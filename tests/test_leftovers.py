"""Rester: lav dobbelt én dag, og spis resten dagen efter."""

from dataclasses import replace

from engine.history import History
from engine.pantry import Pantry
from engine.planner import PlannedDinner
from engine.portions import household_portions
from engine.service import PlanSettings, cooking_units, refresh_menu, replace_dishes

from .fakes import FakeAI, FakeProvider, dish_json
from .test_service import HOME, TODAY, run


def with_leftovers(dinners: list[PlannedDinner]) -> list[PlannedDinner]:
    """Rester af dag 1 på dag 2."""
    first, second = dinners[0], dinners[1]
    return [
        replace(second, dish=first.dish, leftovers_from=first.day) if d is second else d
        for d in dinners
    ]


def test_leftovers_survive_saving():
    dinner = PlannedDinner(TODAY, dish=None, leftovers_from=TODAY)  # type: ignore[arg-type]
    assert dinner.is_leftovers
    assert PlannedDinner(TODAY, dish=None).is_leftovers is False  # type: ignore[arg-type]


async def test_round_trip(family):
    outcome = await run(persons=family)
    dinners = with_leftovers(outcome.dinners)
    again = [PlannedDinner.from_dict(d.to_dict()) for d in dinners]
    assert again == dinners


async def test_cooking_day_makes_both_days_and_leftovers_day_nothing(family):
    outcome = await run(persons=family)
    dinners = with_leftovers(outcome.dinners)
    portions = household_portions(family, TODAY)
    units = cooking_units(dinners, portions)
    assert units[dinners[0].day] == round(portions.total_units * 2, 2)
    assert units[dinners[1].day] == 0
    assert units[dinners[2].day] == portions.total_units


async def test_guests_on_the_leftovers_day_are_cooked_for_the_day_before(family):
    outcome = await run(persons=family)
    dinners = with_leftovers(outcome.dinners)
    dinners[1] = replace(dinners[1], extra_adults=2)
    portions = household_portions(family, TODAY)
    units = cooking_units(dinners, portions)
    assert units[dinners[0].day] > round(portions.total_units * 2, 2)


async def test_shopping_covers_the_leftovers_and_drops_the_old_dish(family):
    outcome = await run(persons=family)
    before = {i.name: i.amount for i in outcome.shopping.items}
    second = outcome.dinners[1].dish.name
    refreshed = await refresh_menu(
        provider=FakeProvider(),
        location=HOME,
        persons=family,
        pantry=Pantry(),
        settings=PlanSettings(dinners=3, radius_km=2),
        today=TODAY,
        current=with_leftovers(outcome.dinners),
    )
    after = {i.name: i.amount for i in refreshed.shopping.items}
    first = outcome.dinners[0].dish
    main = next(
        i.name for i in first.ingredients if i.unit == "g" and i.name in before and i.name in after
    )
    assert after[main] > before[main] * 1.6  # næsten dobbelt (pakker kan runde op)
    assert second not in refreshed.dish_costs or second == first.name
    assert refreshed.dinners[1].leftovers_from == refreshed.dinners[0].day


async def test_swapping_the_cooked_dish_carries_the_leftovers_along(family):
    history = History()
    outcome = await run(persons=family, history=history)
    dinners = with_leftovers(outcome.dinners)
    new = await replace_dishes(
        ask=FakeAI([dish_json("Lasagne med salat AAAA")]),
        provider=FakeProvider(),
        location=HOME,
        persons=family,
        pantry=Pantry(),
        history=history,
        settings=PlanSettings(dinners=3, radius_km=2),
        today=TODAY,
        current=dinners,
        days=[dinners[0].day],
    )
    assert new.dinners[0].dish.name == new.dinners[1].dish.name == "Lasagne med salat AAAA"
    assert new.dinners[1].leftovers_from == new.dinners[0].day


async def test_swapping_the_leftovers_day_makes_it_a_normal_day(family):
    history = History()
    outcome = await run(persons=family, history=history)
    dinners = with_leftovers(outcome.dinners)
    new = await replace_dishes(
        ask=FakeAI([dish_json("Lasagne med salat AAAA")]),
        provider=FakeProvider(),
        location=HOME,
        persons=family,
        pantry=Pantry(),
        history=history,
        settings=PlanSettings(dinners=3, radius_km=2),
        today=TODAY,
        current=dinners,
        days=[dinners[1].day],
    )
    assert new.dinners[1].dish.name == "Lasagne med salat AAAA"
    assert new.dinners[1].leftovers_from is None
    assert new.dinners[0].dish.name == outcome.dinners[0].dish.name
