"""0.34.1: "laksfilet" og "laksefilet" er samme vare og står kun én gang på listen."""

import pytest

from engine.ai_output import Dish, Ingredient
from engine.names import apply_same, same_item
from engine.shopping import aggregate_needs


@pytest.mark.parametrize(
    ("name", "same"),
    [
        ("laksfilet", "laksefilet"),
        ("Laksefileter", "laksefilet"),
        ("fersk laksfilet", "laksefilet"),
        ("torskfilet", "torskefilet"),
        ("røget laks", "røget laks"),  # noget andet
        ("ørredfilet", "ørredfilet"),
    ],
)
def test_same_fish(name, same):
    assert same_item(name) == same


def test_two_spellings_are_bought_once():
    dishes = [
        apply_same(
            Dish.from_dict(
                {
                    "name": f"Laks {i}",
                    "minutes": 20,
                    "base_servings": 2,
                    "ingredients": [Ingredient(name, 200, "g").to_dict()],
                    "steps": [],
                }
            )
        )
        for i, name in enumerate(("laksfilet", "laksefilet"))
    ]
    needs = aggregate_needs(dishes, 2)
    assert len(needs) == 1
    assert needs[0].name == "laksefilet"
