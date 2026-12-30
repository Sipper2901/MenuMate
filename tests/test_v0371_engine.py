"""0.37.1: ord, der ligner hinanden, er ikke det samme."""

from __future__ import annotations

import pytest

from custom_components.menumate.engine.adjust import check
from custom_components.menumate.engine.ai_output import Dish, Ingredient
from custom_components.menumate.engine.aisles import classify
from custom_components.menumate.engine.avoid import avoided_in
from custom_components.menumate.engine.budget import Purchase
from custom_components.menumate.engine.cold import is_cold
from custom_components.menumate.engine.cookbook import guess_kind
from custom_components.menumate.engine.diet import violation
from custom_components.menumate.engine.doneness import core_temps
from custom_components.menumate.engine.ingredients import ingredient_text
from custom_components.menumate.engine.matcher import guess_department
from custom_components.menumate.engine.nutrition import lookup
from custom_components.menumate.engine.service import PlanSettings
from custom_components.menumate.engine.similarity import protein_group
from custom_components.menumate.engine.themes import fits


def dish(*names: str, name: str = "En ret", steps: tuple[str, ...] = ("Server",)) -> Dish:
    return Dish(name, 30, "", tuple(Ingredient(n, 200, "g") for n in names), steps)


@pytest.mark.parametrize(
    ("change", "steps", "ok"),
    [
        ("uden ris", ("Rist grøntsagerne.", "Pynt med friske urter."), True),
        ("uden ris", ("Kog risene.",), False),
        ("uden æg", ("Brug ægte vanilje.",), True),
        ("uden løg", ("Svits løgene.",), False),
        ("uden rødkål", ("Snit rødkålen.",), False),
    ],
)
def test_without_reads_whole_words(change, steps, ok) -> None:
    old = dish("kylling", "ris", "æg", "løg", "rødkål")
    new = dish("kylling", "porre", "broccoli", "løg" if "løg" not in change else "ærter", "ris")
    if "ris" in change:
        new = dish("kylling", "æg", "løg", "rødkål", name="Kylling med friske grøntsager")
    new = Dish(new.name, 30, "", new.ingredients, steps)
    if "rødkål" in change or "æg" in change:
        new = Dish(new.name, 30, "", dish("kylling", "ris", "løg").ingredients, steps)
    assert (check(old, new, change, PlanSettings()) is None) is ok


@pytest.mark.parametrize(
    ("avoid", "item", "hit"),
    [
        ("ris", "hakket gris", False),
        ("ris", "jasminris", True),
        ("æg", "pålæg", False),
        ("æg", "skrabeæg", True),
        ("and", "vand", False),
        ("ærter", "kikærter", False),
        ("ærter", "frosne ærter", True),
        ("peber", "rød peberfrugt", False),
        ("ost", "revet ost", True),
        ("mælk", "kokosmælk", False),
        ("mælk", "letmælk", True),
    ],
)
def test_avoid_does_not_hit_other_words(avoid, item, hit) -> None:
    assert (avoided_in(dish(item), (avoid,)) is not None) is hit


def test_chopped_herbs_are_not_minced_meat() -> None:
    assert core_temps(dish("hakket persille", "hakket dild", "hakket koriander")) == []
    assert [t.key for t in core_temps(dish("hakket oksekød"))] == ["minced"]
    assert [t.key for t in core_temps(dish("frikadeller"))] == ["minced"]


@pytest.mark.parametrize(
    ("name", "aisle"),
    [
        ("hakket dild", "produce"),
        ("hakket oksekød", "meat_fish"),
        ("hakkede tomater", "pantry"),
        ("grøntsagsbouillon", "pantry"),
        ("kalvefond", "pantry"),
        ("stegeolie", "pantry"),
        ("kartoffelmel", "pantry"),
        ("hvedemel", "pantry"),
        ("mørk chokolade", "pantry"),
        ("kakaopulver", "pantry"),
        ("kartofler", "produce"),
        ("stegt flæsk", "meat_fish"),
        ("kylling", "meat_fish"),
        ("frosne ærter", "frozen"),
    ],
)
def test_aisles(name, aisle) -> None:
    assert classify(name) == aisle


def test_department_is_open_when_unsure() -> None:
    assert guess_department("kyllingebouillon") is None
    assert guess_department("kyllingebryst") == "meat-and-fish"
    assert guess_department("hakkede tomater") == "colonial"


@pytest.mark.parametrize(
    ("name", "key"),
    [
        ("ristede løg", "løg"),
        ("hakket gris", None),
        ("melon", None),
        ("frost jordbær", "bær"),  # ikke ost
        ("grødris", "ris"),
        ("skiveost", "ost"),
    ],
)
def test_nutrition_lookup(name, key) -> None:
    assert lookup(name) == key


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("Pasta med tomatsauce", "dinner"),
        ("Suppe med brød", "dinner"),
        ("Laks i dildsovs", "dinner"),
        ("Tomatsauce", "side"),
        ("Rugbrød med kerner", "bread"),
        ("Tærte med æbler", "cake"),
        ("Pandekager med is", "dessert"),
    ],
)
def test_kind_from_the_main_part_of_the_name(name, kind) -> None:
    assert guess_kind(name) == kind


def test_small_things() -> None:
    assert ingredient_text("gær", 10, "g") == "10 g gær"
    assert ingredient_text("citron", 0.01, "stk") == "citron"
    assert is_cold(dish("rugbrød", steps=("Smør brødet. Server bagefter.",)))
    assert not is_cold(dish("rugbrød", steps=("Bag brødet.",)))
    assert is_cold(dish("rugbrød", steps=("Skær en baguette eller en bagel op.",)))
    assert violation(dish("husblas"), ("vegetarian",))
    assert protein_group("hel and") == "and"
    assert protein_group("mac and cheese") is None
    assert not fits(dish("kartofler", steps=("Pynt med friske urter.",)), "ris")
    assert fits(dish("jasminris"), "ris")


def test_amount_is_kept_after_a_restart() -> None:
    p = Purchase.from_dict({"id": "a", "day": "2026-12-01", "amount": 10, "qty": 0.125})
    assert p is not None and p.qty == 0.125
