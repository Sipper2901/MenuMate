"""0.38.1: en vare på lageret kan have to mængder, der ikke kan regnes om til hinanden."""

import pytest

from engine.ai_output import Dish, Ingredient
from engine.pantry import Pantry, PantryItem, Use, consume, parse_pantry_text
from engine.shopping import build_shopping_list


def _pantry(*texts: str) -> Pantry:
    pantry = Pantry()
    for text in texts:
        pantry.add(parse_pantry_text(text))
    return pantry


def _texts(pantry: Pantry) -> list[str]:
    return [i.text() for i in pantry.items]


def test_both_amounts_are_kept():
    pantry = _pantry("200 g ærter", "1 pose ærter")
    assert _texts(pantry) == ["200 g + 1 pose ærter"]
    pantry.add(parse_pantry_text("300 g ærter"))
    pantry.add(parse_pantry_text("1 pose ærter"))
    assert _texts(pantry) == ["500 g + 2 pose ærter"]
    assert _texts(Pantry.from_list(pantry.to_list())) == ["500 g + 2 pose ærter"]
    # Kan de regnes om, er det stadig én mængde
    assert len(_pantry("1 kg kartofler", "3 kartofler").items[0].parts()) == 1


def test_text_can_be_written_as_it_is_shown():
    item = parse_pantry_text("200 g + 1 pose ærter")
    assert item.name == "ærter" and item.text() == "200 g + 1 pose ærter"
    assert _texts(_pantry("200 g + 1 pose ærter", "100 g ærter")) == ["300 g + 1 pose ærter"]
    with pytest.raises(ValueError):
        parse_pantry_text("200 g + ærter")


def test_a_dish_uses_the_amount_that_fits_and_gives_it_back():
    pantry = _pantry("1 pose ærter", "200 g ærter")
    taken = consume(pantry, [Use("ærter", 150, "g")])
    assert _texts(pantry) == ["1 pose + 50 g ærter"]
    pantry.add(taken[0])
    assert _texts(pantry) == ["1 pose + 200 g ærter"]
    taken = consume(pantry, [Use("ærter", 500, "g"), Use("ærter", 1, "pose")])
    assert pantry.items == [] and len(taken) == 2
    for item in taken:
        pantry.add(item)
    assert len(pantry.items) == 1 and len(pantry.items[0].parts()) == 2


def _missing(pantry: Pantry, amount: float, unit: str) -> list[tuple[str, float | None]]:
    dish = Dish("Suppe", 20, "", (Ingredient("ærter", amount, unit),), ())
    shopping = build_shopping_list([dish], dish.base_servings, pantry, {}, staples=())
    return [(i.name, i.amount) for i in shopping.to_buy]


def test_shopping_list_uses_the_amount_that_fits():
    pantry = _pantry("1 pose ærter", "200 g ærter")
    assert _missing(pantry, 150, "g") == [] == _missing(pantry, 1, "pose")
    assert _missing(pantry, 500, "g") == [("ærter", 0.3)]


def test_old_storage_still_loads():
    item = PantryItem.from_dict({"name": "ris", "amount": 1, "unit": "kg"})
    assert item.more == () and "more" not in item.to_dict()
