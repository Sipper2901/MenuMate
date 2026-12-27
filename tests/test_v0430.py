"""0.43.0: fejl fundet, da al kode blev læst igennem linje for linje."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from engine.ai_output import Dish, Ingredient
from engine.diet import violation
from engine.ingredients import package_size, to_base
from engine.kitchen import kinds_in
from engine.recipes import parse_ingredients
from engine.steps import scaled_steps
from engine.webrecipe import ingredient_line, typed_lines

CARD = Path(__file__).parents[1] / "custom_components/menumate/frontend/menumate-card.js"


def _dish(name: str, *steps: str) -> Dish:
    return Dish(name, 20, "", (Ingredient("mælk", 5, "dl"), Ingredient("æg", 3, "stk")), steps, 4)


@pytest.mark.parametrize(
    "name", ["Salat med chorizo", "Carbonara med pancetta", "Spareribs", "Kotelet i fad"]
)
def test_pork_is_found_under_its_danish_names(name):
    assert violation(_dish(name), ["no_pork"]) and violation(_dish(name), ["vegetarian"])


def test_diets_do_not_refuse_the_wrong_things():
    assert not violation(_dish("Lammekotelet"), ["no_pork"])
    assert violation(_dish("Krabbesalat"), ["vegetarian"])
    for name in ("Smørbønner i tomat", "Honningmelon"):
        plain = Dish(name, 20, "", (Ingredient(name.split()[0], 1, "stk"),), ("a",))
        assert not violation(plain, ["vegan"]), name


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("2 skiver bacon", (2, "skiver", "bacon")),
        ("3 kviste timian", (3, "kviste", "timian")),
        ("2 cm ingefær", (2, "cm", "ingefær")),
        ("4 blade husblas", (4, "stk", "husblas")),
    ],
)
def test_pieces_are_a_unit_and_not_part_of_the_name(line, expected):
    (item,) = typed_lines(line)[0]
    assert (item.amount, item.unit, item.name) == expected
    assert to_base(item.amount, item.unit) is not None
    assert typed_lines(ingredient_line(item))[0] == [item]


def test_units_and_preparation():
    for unit in ("poser", "pakker", "bundter", "bakke", "skive", "håndfuld"):
        assert to_base(1, unit), unit
    assert package_size("karamel") is None
    assert [i.name for i in parse_ingredients("1 løg, finthakket")] == ["løg"]


def test_fractions_and_ranges_in_the_steps_are_scaled():
    dish = _dish("Pandekager", "Pisk ½ dl mælk.", "Tilsæt 1½ dl mælk og 2-3 æg")
    assert scaled_steps(dish, 2) == ["Pisk 1 dl mælk.", "Tilsæt 3 dl mælk og 4–6 æg"]


def test_an_oven_with_an_airfryer_is_both():
    assert {k.key for k in kinds_in("Ovn med airfryer")} == {"oven", "airfryer"}


@pytest.mark.skipif(shutil.which("node") is None, reason="node er ikke installeret")
def test_one_and_a_half_hour_on_the_timer():
    text = CARD.read_text(encoding="utf-8")
    code = text[text.index("function stepTimers") : text.index("/** Tiden til et klokkeslæt")]
    cases = ["Steg i 1½ time", "Lad det simre halvanden time", "Kog i 1 1/2 time"]
    script = code + f"console.log(JSON.stringify({json.dumps(cases)}.map(stepTimers)))"
    result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
    assert json.loads(result.stdout) == [[90], [90], [90]]
