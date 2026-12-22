"""0.19.0: køleskab før fryser, og retter må gentages, når de bruger lageret op."""

from __future__ import annotations

import json
from datetime import date, timedelta

import pytest

from engine.geo import Location
from engine.history import History, RepeatRules, Verdict
from engine.pantry import Pantry, PantryItem
from engine.planner import PlanRequest, generate_dishes
from engine.pricebook import PriceBook
from engine.service import PlanSettings, ageing, make_plan, pantry_notes

from .fakes import FakeAI, StoreProvider, dish_json

TODAY = date(2026, 12, 20)
PANTRY = Pantry(
    [
        PantryItem("porrer", 1, "kg"),
        PantryItem("løg", 1, "kg"),
        PantryItem("ris", 1, "kg"),
        PantryItem("hakket oksekød", 2, "kg", frozen=True),
        PantryItem("laks", 1, "kg", frozen=True, expires=date(2026, 12, 30)),
    ]
)


def test_the_freezer_is_not_used_first_unless_chosen():
    names = [i.name for i in PANTRY.use_first(TODAY)]
    assert names == ["laks", "løg", "porrer", "ris"]  # laksen har en udløbsdato
    assert PANTRY.in_freezer(TODAY) == ["2 kg hakket oksekød"]
    assert "hakket oksekød" in [i.name for i in PANTRY.use_first(TODAY, freezer=True)]
    assert "oksekød" not in pantry_notes(PANTRY, [], TODAY)[0:1].__str__()


def test_only_things_that_get_old_open_for_repeats():
    assert ageing(PANTRY, TODAY, PlanSettings()) == ("laks", "porrer")
    assert "hakket oksekød" in ageing(PANTRY, TODAY, PlanSettings(freezer_first=True))


def _row(name: str) -> dict:
    return {"name": name, "amount": 500, "unit": "g"}


PIE = dish_json("Porretærte", 30, [_row("porrer"), _row("æg")])
SOUP = dish_json("Tomatsuppe", 30, [_row("tomater"), _row("fløde")])


def _history(verdict: Verdict | None = None) -> History:
    history = History()
    for name in ("Porretærte", "Tomatsuppe"):
        history.record_served(name, TODAY - timedelta(days=7))
        if verdict:
            history.rate(name, verdict, TODAY)
    return history


async def _names(stock, history=None, recent=None, extra=None) -> tuple[list[str], str]:
    ai = FakeAI([PIE, SOUP])
    result = await generate_dishes(
        ai,
        PlanRequest(dinners=2, stock=stock),
        history or History(),
        RepeatRules(),
        TODAY,
        max_attempts=1,
        recent=recent,
        extra_avoid=extra,
    )
    return [d.name for d in result.dishes], ai.prompts[0]


async def test_a_recent_dish_may_come_back_when_it_uses_the_pantry():
    names, prompt = await _names(("porrer",), _history())
    assert names == ["Porretærte"]
    assert (
        "har vi fået for nylig eller lige haft på menuen: " in prompt
        and "Foreslå IKKE" not in prompt
    )
    names, prompt = await _names((), _history())
    assert names == [] and "Foreslå IKKE disse retter" in prompt


async def test_last_weeks_menu_may_come_back_but_a_swapped_dish_may_not():
    both = ["Porretærte", "Tomatsuppe"]
    assert (await _names(("porrer",), recent=both))[0] == ["Porretærte"]
    assert (await _names((), recent=both))[0] == []
    assert (await _names(("porrer",), extra=both))[0] == []


async def test_disliked_dishes_are_still_blocked():
    names, prompt = await _names(("porrer",), _history(Verdict.DISLIKE))
    assert names == [] and "Foreslå IKKE disse retter" in prompt


@pytest.mark.parametrize("freezer_first", [False, True])
async def test_freezer_does_not_win_on_being_free(family, freezer_first):
    beef = dish_json("Bøf", 30, [_row("hakket oksekød")])
    fish = dish_json("Torsk", 30, [_row("torsk")])
    ai = FakeAI([beef, fish])
    outcome = await make_plan(
        ask=ai,
        provider=StoreProvider({"n1": {"hakket oksekød": 90, "torsk": 40}}),
        location=Location("5000 Odense C", 55.396, 10.388),
        persons=family,
        pantry=Pantry([PantryItem("hakket oksekød", 5, "kg", frozen=True)]),
        history=History(),
        settings=PlanSettings(dinners=1, pool_factor=2, freezer_first=freezer_first),
        today=TODAY,
        prices=PriceBook(),
    )
    assert outcome.dinners[0].dish.name == ("Bøf" if freezer_first else "Torsk")
    first = "skal bruges først: hakket oksekød" in ai.prompts[0]
    assert first is freezer_first
    assert ("I fryseren har vi: 5 kg hakket oksekød" in ai.prompts[0]) is not freezer_first


async def test_frozen_food_already_home_is_not_bought(family):
    outcome = await make_plan(
        ask=FakeAI([json.loads(json.dumps(dish_json("Bøf", 30, [_row("hakket oksekød")])))]),
        provider=StoreProvider({"n1": {"hakket oksekød": 90}}),
        location=Location("5000 Odense C", 55.396, 10.388),
        persons=family,
        pantry=Pantry([PantryItem("hakket oksekød", 5, "kg", frozen=True)]),
        history=History(),
        settings=PlanSettings(dinners=1),
        today=TODAY,
    )
    assert outcome.shopping.to_buy == []
