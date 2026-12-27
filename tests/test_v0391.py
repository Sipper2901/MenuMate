"""0.39.1: går AI'en ned undervejs, bruges de retter, den nåede at lave."""

import json
from datetime import date

import pytest

from engine.ai_output import Dish, Ingredient
from engine.aisles import classify
from engine.doneness import safe_temps
from engine.geo import Location
from engine.history import History
from engine.ingredients import format_amount
from engine.matcher import name_matches
from engine.models import Person, Sex
from engine.nutrition import TABLE, lookup
from engine.pantry import Pantry
from engine.service import PlanError, PlanSettings, make_plan
from engine.units import parse_package

from .fakes import FakeProvider, dish_json

NAMES = [
    ("Frikadeller", "hakket svinekød"),
    ("Kyllingesuppe", "kylling"),
    ("Laks i ovn", "laks"),
    ("Linsegryde", "linser"),
    ("Tofuwok", "tofu"),
    ("Kalkunwraps", "kalkun"),
]


async def _plan(works: int):
    dishes = [dish_json(n, ingredients=[{"name": i, "amount": 500, "unit": "g"}]) for n, i in NAMES]
    calls = []

    async def ask(prompt: str) -> str:
        calls.append(prompt)
        if len(calls) > works:
            raise PlanError("unexpected EOF")
        at = 2 * (len(calls) - 1)
        return json.dumps({"dishes": dishes[at : at + 2]}, ensure_ascii=False)

    return await make_plan(
        ask=ask,
        provider=FakeProvider(),
        location=Location(latitude=55.3959, longitude=10.3883),
        persons=[Person("p", "A", Sex.MALE, 30, date(2026, 12, 1))],
        pantry=Pantry(),
        history=History(),
        settings=PlanSettings(dinners=3, pool_factor=3, radius_km=5),
        today=date(2026, 12, 20),
    )


async def test_the_dishes_it_reached_become_the_menu():
    outcome = await _plan(2)  # 4 retter af 9 forslag, og der skal bruges 3
    assert len(outcome.dinners) == 3
    assert any("gik i stå undervejs" in n for n in outcome.notes)


async def test_too_few_dishes_is_still_a_failure():
    with pytest.raises(PlanError, match="EOF"):
        await _plan(1)


@pytest.mark.parametrize(
    ("step", "fixed"),
    [
        ("Steg til en kernetemperatur på 65-70 °C.", "Steg til en kernetemperatur på 75 °C."),
        ("Kernetemperaturen er 70 til 80 grader.", "Kernetemperaturen er 75-80 grader."),
        ("Kernetemperatur på 60 °C.", "Kernetemperatur på 75 °C."),
        ("Kernetemperatur på 75-80 °C.", "Kernetemperatur på 75-80 °C."),
    ],
)
def test_chicken_is_never_told_too_low(step, fixed):
    dish = Dish("Kylling", 30, "", (Ingredient("kyllingebryst", 500, "g"),), (step,))
    assert safe_temps(dish).steps == (fixed,)


def test_small_numbers_with_a_point_are_not_thousands():
    assert parse_package("0.750 l").amount == 0.75
    assert parse_package("1.000 g").amount == 1


def test_a_quarter_litre_is_not_three_decilitres():
    assert [format_amount(v, "l") for v in (0.25, 0.75, 0.2, 0.33)] == [
        "2,5 dl",
        "7,5 dl",
        "2 dl",
        "3 dl",
    ]
    assert format_amount(0.25, "l", "en") == "2.5 dl"


def test_cooking_cream_is_not_plain_cream():
    assert not name_matches("fløde", "Madfløde 13%")
    assert name_matches("fløde", "Piskefløde 38%")
    assert name_matches("madfløde", "Madfløde 13%")


@pytest.mark.parametrize(
    ("name", "aisle"),
    [
        ("pepperoni", "meat_fish"),
        ("andebryst", "meat_fish"),
        ("hvidvinseddike", "pantry"),
        ("kyllingekrydderi", "pantry"),
        ("smørbønner", "pantry"),
        ("koldskål", "dairy"),
        ("vaniljeis", "frozen"),
        ("oksekød", "meat_fish"),
        ("peberfrugt", "produce"),
        ("rødvin", "drinks"),
        ("smør", "dairy"),
    ],
)
def test_the_right_place_in_the_store(name, aisle):
    assert classify(name) == aisle


def test_stock_is_not_counted_as_meat():
    assert TABLE[lookup("kyllingefond")][0] < 20
    assert TABLE[lookup("smøreost")][0] < 400
    assert lookup("vandmelon") == "vandmelon"
    assert lookup("kyllingebryst") == "kyllingebryst"
