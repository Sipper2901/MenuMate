"""0.46.1: mængder, tider og varer, der blev læst forkert."""

from __future__ import annotations

from datetime import date

import pytest

from engine.ai_output import Dish, Ingredient
from engine.aisles import classify
from engine.allergy import violation as allergy_violation
from engine.avoid import avoided_in
from engine.diet import violation as diet_violation
from engine.matcher import name_matches
from engine.pantry import parse_pantry_text
from engine.purchases import line_amount, parse_amount
from engine.similarity import protein_group
from engine.steps import scaled_steps
from engine.voice import parse
from engine.webrecipe import read_line

DAY = date(2026, 12, 28)


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("ca. ½ dl fløde", ("fløde", 0.5, "dl")),
        ("evt. ½ chili", ("chili", 0.5, "stk")),
        ("Saft og skal af ½ citron", ("citron", 0.5, "stk")),
        ("saft fra ½ lime", ("lime", 0.5, "stk")),
        ("1 ½ dl mælk", ("mælk", 1.5, "dl")),
        ("1½ spsk olie", ("olie", 1.5, "spsk")),
        ("2 dåser á 400 g flåede tomater", ("flåede tomater", 2, "dåser")),
        ("4 kyllingebryst à ca. 150 g", ("kyllingebryst", 4, "stk")),
        ("1.000 g mel", ("mel", 1000, "g")),
    ],
)
def test_recipe_lines(line, expected):
    item = read_line(line)
    assert (item.name, item.amount, item.unit) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1.000 g mel", ("mel", 1000, "g")),
        ("mel 1.500 g", ("mel", 1500, "g")),
        ("1.500 kg mel", ("mel", 1.5, "kg")),
        ("cola 6 x 33 cl", ("cola", 198, "cl")),
        ("6 x 33 cl cola", ("cola", 198, "cl")),
    ],
)
def test_pantry_text(text, expected):
    item = parse_pantry_text(text)
    assert (item.name, item.amount, item.unit) == expected


def test_typed_amount_with_a_thousands_dot():
    assert parse_amount("1.000 g") == (1.0, "kg")
    assert parse_amount("1.5 kg") == (1.5, "kg")


@pytest.mark.parametrize(
    ("lang", "text", "minutes", "name"),
    [
        ("da", "sæt en timer på 1 time og 30 minutter til stegen", 90, "stegen"),
        ("da", "start et køkkenur på halvanden time", 90, ""),
        ("da", "sæt et ur på et kvarter", 15, ""),
        ("da", "sæt et ur på tre kvarter til ris", 45, "ris"),
        ("da", "sæt et ur på en time og et kvarter", 75, ""),
        ("da", "sæt et ur på to en halv time", 150, ""),
        ("da", "sæt et ur på 1½ time", 90, ""),
        ("da", "sæt et ur på ½ time", 30, ""),
        ("da", "sæt et ur på en halv time", 30, ""),
        ("da", "sæt et ur på 1,5 time", 90, ""),
        ("en", "set a timer for 1 hour and 20 minutes for the roast", 80, "the roast"),
        ("en", "set a timer for an hour and a half", 90, ""),
        ("en", "set a timer for one hour", 60, ""),
        ("en", "set a timer for half an hour", 30, ""),
    ],
)
def test_timer_durations(lang, text, minutes, name):
    commands, unknown = parse(text, DAY, lang)
    assert not unknown
    assert [(c.kind, c.minutes, c.text) for c in commands] == [("timer", minutes, name)]


def test_a_timer_and_something_else():
    commands, unknown = parse("sæt et ur på en time og sæt 2 mælk på listen", DAY)
    assert not unknown
    assert [(c.kind, c.minutes, c.items) for c in commands] == [
        ("timer", 60, ()),
        ("add", 0, ("2 mælk",)),
    ]


def _dish(*names: str) -> Dish:
    return Dish("Ret", 30, "", tuple(Ingredient(n, 1, "stk") for n in names), ("Kog.",))


@pytest.mark.parametrize(
    "name", ["soltørrede tomater", "tørrede linser", "østershatte", "grissini", "kakaosmør"]
)
def test_green_food_is_not_meat_or_fish(name):
    dish = _dish(name, "vegansk smør", "plantebaseret fløde", "soyakød")
    assert diet_violation(dish, ["vegan", "vegetarian", "no_pork"]) is None
    assert allergy_violation(dish, ["fish"]) is None
    assert avoided_in(dish, ["fisk", "ørred", "svinekød"]) is None


@pytest.mark.parametrize(
    "name",
    [
        "ribeye",
        "tournedos",
        "hakket fars",
        "hamburgerryg",
        "roastbeef",
        "pulled pork",
        "vildsvin",
        "ørred",
        "regnbueørred",
        "røget ål",
        "stenbiderrogn",
        "helleflynder",
        "dashi",
        "rødtunge",
    ],
)
def test_meat_and_fish_are_not_vegetarian(name):
    assert diet_violation(_dish(name), ["vegetarian"])


@pytest.mark.parametrize(
    "name", ["friskost", "blåskimmelost", "brie", "halloumi", "mayonnaise", "vaniljeis", "ghee"]
)
def test_dairy_and_egg_are_not_vegan(name):
    assert diet_violation(_dish(name), ["vegan"])


def test_cream_cheese_is_milk_but_a_diet_is_not_cheese():
    assert allergy_violation(_dish("friskost"), ["milk"])
    assert allergy_violation(_dish("blåskimmel"), ["lactose"])
    assert allergy_violation(_dish("råkost"), ["milk"]) is None
    assert allergy_violation(_dish("ørred"), ["fish"])


@pytest.mark.parametrize(
    ("name", "pork"),
    [
        ("kyllingepølser", False),
        ("kalkunbacon", False),
        ("kalvekarbonader", False),
        ("bacon", True),
        ("pølser", True),
        ("karbonader", True),
        ("pulled pork", True),
        ("kalveflæsk", True),
        ("mørbradbøffer", True),
    ],
)
def test_pork(name, pork):
    assert bool(diet_violation(_dish(name), ["no_pork"])) is pork


@pytest.mark.parametrize(
    ("wanted", "other"),
    [
        ("æg", "pålæg"),
        ("persille", "persillerod"),
        ("persille", "persillerødder"),
        ("citron", "citrongræs"),
        ("citroner", "citrongræs"),
        ("hvidløg", "hvidløgsbrød"),
        ("oliven", "olivenolie"),
        ("hvidvin", "hvidvinseddike"),
        ("kartofler", "søde kartofler"),
        ("kylling", "kyllingesalat"),
    ],
)
def test_one_word_inside_another_is_not_the_same_food(wanted, other):
    assert not name_matches(wanted, other)
    assert name_matches(other, other)


@pytest.mark.parametrize(
    ("wanted", "other"),
    [
        ("æg", "skrabeæg"),
        ("persille", "bredbladet persille"),
        ("citron", "økologiske citroner"),
        ("olie", "olivenolie"),
        ("eddike", "hvidvinseddike"),
        ("kartofler", "nye kartofler"),
    ],
)
def test_a_kind_of_the_same_food_still_matches(wanted, other):
    assert name_matches(wanted, other)


def test_steps_with_a_thousands_dot():
    dish = Dish("Brød", 60, "", (Ingredient("mel", 1000, "g"),), ("Ælt 1.000 g mel sammen.",))
    assert scaled_steps(dish, 2) == ["Ælt 2 kg mel sammen."]


def test_beef_tomatoes_are_not_beef():
    assert protein_group("bøftomater") is None
    assert protein_group("bøffer") == "okse"


@pytest.mark.parametrize(
    ("name", "aisle"),
    [
        ("tørret timian", "pantry"),
        ("stødt ingefær", "pantry"),
        ("tørret skinke", "meat_fish"),
        ("timian", "produce"),
        ("gær", "dairy"),
        ("tørgær", "pantry"),
    ],
)
def test_aisles(name, aisle):
    assert classify(name) == aisle


def test_receipt_line_with_a_thousands_dot():
    assert line_amount("YOGHURT 1.000 G", "yoghurt") == (1.0, "kg")
    assert line_amount("KARTOFLER 1.245 KG", "kartofler") == (1.245, "kg")
