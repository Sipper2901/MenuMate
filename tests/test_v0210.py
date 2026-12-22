"""0.21.0: ret retten i stedet for at bytte den."""

from __future__ import annotations

import json

import pytest

from engine.adjust import AdjustError, adjust_dish, diff, without
from engine.ai_output import Dish, Ingredient
from engine.service import PlanSettings


def _dish(name: str, *items: str, steps=("Steg kødet", "Server")) -> Dish:
    return Dish(name, 40, "", tuple(Ingredient(i, 200, "g") for i in items), tuple(steps))


OLD = _dish(
    "Frikadeller med rødkål",
    "hakket svinekød",
    "kartofler",
    "rødkål",
    "løg",
    steps=("Varm rødkål",),
)


def _answer(dish: Dish) -> str:
    return json.dumps({"dishes": [dish.to_dict()]})


def _ai(*dishes: Dish):
    prompts: list[str] = []

    async def ask(prompt: str) -> str:
        prompts.append(prompt)
        return _answer(dishes[min(len(prompts), len(dishes)) - 1])

    return ask, prompts


def test_what_must_go_is_read_from_the_text():
    assert without("uden rødkål") == ["rødkål"]
    assert without("Uden rødkål, men med broccoli") == ["rødkål"]
    assert without("fjern løg og brug ris i stedet for kartofler") == ["løg", "kartofler"]
    assert without("erstat kartofler med ris") == ["kartofler"]
    assert without("rice instead of potatoes") == ["potatoes"]
    assert without("uden at det bliver for stærkt") == [] and without("mere sovs") == []
    assert without("without red cabbage but with peas") == ["red cabbage"]


async def test_only_the_change_is_made():
    good = _dish("Frikadeller med broccoli", "hakket svinekød", "kartofler", "broccoli", "løg")
    ask, prompts = _ai(good)
    new = await adjust_dish(ask, OLD, "uden rødkål, men med broccoli", PlanSettings())
    assert new.name == "Frikadeller med broccoli" and len(prompts) == 1
    assert diff(OLD, new).removed == ("rødkål",) and diff(OLD, new).added == ("broccoli",)
    assert "BEHOLD retten «Frikadeller med rødkål»" in prompts[0]
    assert '"amount": 200' in prompts[0]  # hele opskriften er med


@pytest.mark.parametrize(
    ("answer", "why", "settings"),
    [
        (OLD, "stadig rødkål", {}),
        # Væk fra ingredienserne, men ikke fra trinene
        (
            _dish("Frikadeller", "hakket svinekød", "kartofler", "løg", steps=("Varm rødkålen",)),
            "stadig rødkål",
            {},
        ),
        (_dish("Laks", "laks", "ris", "dild"), "helt anden ret", {}),
        (
            _dish("Frikadeller", "hakket svinekød", "kartofler", "løg", "champignon"),
            "svampe",
            {"avoid": ("svampe",)},
        ),
        (
            _dish("Frikadeller", "hakket svinekød", "kartofler", "løg", steps=("I airfryeren",)),
            "airfryer",
            {"kitchen": ("ovn", "komfur")},
        ),
    ],
)
async def test_a_wrong_answer_is_never_used(answer, why, settings):
    ask, prompts = _ai(answer)
    with pytest.raises(AdjustError, match=why):
        await adjust_dish(ask, OLD, "uden rødkål", PlanSettings(**settings))
    assert len(prompts) == 2 and why in prompts[1]  # AI'en får at vide, hvad der var galt


async def test_the_second_try_may_be_right():
    ask, _ = _ai(OLD, _dish("Frikadeller", "hakket svinekød", "kartofler", "løg"))
    assert (await adjust_dish(ask, OLD, "uden rødkål", PlanSettings())).name == "Frikadeller"


async def test_what_you_chose_yourselves_is_not_a_problem():
    own = _dish("Gryde", "oksekød", "champignon", "løg", "kartofler")
    ask, _ = _ai(_dish("Gryde", "oksekød", "champignon", "kartofler"))
    new = await adjust_dish(ask, own, "uden løg", PlanSettings(avoid=("svampe",)))
    assert "champignon" in [i.name for i in new.ingredients]
