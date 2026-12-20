import json

import pytest

from engine.ai_output import Dish, extract_json, parse_dishes

from .fakes import dish_json


def _answer(*dishes: dict) -> str:
    return json.dumps({"dishes": list(dishes)}, ensure_ascii=False)


def test_plain_json():
    result = parse_dishes(_answer(dish_json("Kartoffelsuppe")), max_minutes=45)
    assert result.error is None
    assert [d.name for d in result.dishes] == ["Kartoffelsuppe"]
    assert result.dishes[0].ingredients[0].unit == "g"


def test_json_in_code_fence_with_chatter():
    text = (
        f"Selvfølgelig! Her er et forslag:\n```json\n{_answer(dish_json('Æggekage'))}\n```\nSmil."
    )
    assert parse_dishes(text, max_minutes=45).dishes[0].name == "Æggekage"


def test_think_block_and_trailing_comma():
    body = (
        '{"dishes":[{"name":"Pastasalat","minutes":20,'
        '"ingredients":[{"name":"pasta","amount":300,"unit":"g"},],'
        '"steps":["Kog pasta","Bland",],},]}'
    )
    text = f"<think>lad mig tænke {{ nej }}</think>\n{body}"
    result = parse_dishes(text, max_minutes=45)
    assert result.error is None
    assert result.dishes[0].name == "Pastasalat"


def test_bare_list_and_danish_keys():
    text = json.dumps(
        [
            {
                "navn": "Frikadeller",
                "tid": "35 min",
                "ingredienser": [{"navn": "hakket svinekød", "mængde": "500", "enhed": "g"}],
                "trin": "1. Rør farsen\n2. Steg",
            }
        ],
        ensure_ascii=False,
    )
    dish = parse_dishes(text, max_minutes=45).dishes[0]
    assert dish.minutes == 35
    assert dish.ingredients[0].amount == 500
    assert dish.steps == ("Rør farsen", "Steg")


def test_ingredients_as_strings():
    raw = dish_json(
        "Gryderet",
        ingredients=["400 g hakket oksekød", "2 løg", "1,5 dl fløde", "2 røde peberfrugter"],
    )
    result = parse_dishes(_answer(raw), max_minutes=45)
    ingredients = result.dishes[0].ingredients
    assert (ingredients[0].name, ingredients[0].amount, ingredients[0].unit) == (
        "hakket oksekød",
        400,
        "g",
    )
    assert ingredients[1].unit == "stk"
    assert ingredients[2].amount == 1.5
    assert ingredients[3].name == "røde peberfrugter"


def test_too_long_dish_is_rejected_with_reason():
    result = parse_dishes(_answer(dish_json("Langtidsstegt", minutes=120)), max_minutes=45)
    assert result.dishes == []
    assert "120 min" in result.rejected[0][1]


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"minutes": None}, "tilberedningstid"),
        ({"minutes": 0}, "tilberedningstid"),
        ({"steps": []}, "fremgangsmåde"),
        ({"ingredients": []}, "ingredienser"),
        ({"name": "X"}, "navn"),
    ],
)
def test_invalid_dishes_are_rejected(change, reason):
    raw = {**dish_json("Testret"), **change}
    result = parse_dishes(_answer(raw), max_minutes=45)
    assert result.dishes == []
    assert reason in result.rejected[0][1]


def test_unknown_units_are_dropped_but_dish_can_survive():
    raw = dish_json(
        "Suppe",
        ingredients=[
            {"name": "kartofler", "amount": 500, "unit": "g"},
            {"name": "porrer", "amount": 2, "unit": "stk"},
            {"name": "bouillon", "amount": 1, "unit": "terning"},
        ],
    )
    result = parse_dishes(_answer(raw), max_minutes=45)
    assert [i.name for i in result.dishes[0].ingredients] == ["kartofler", "porrer"]


def test_dish_with_mostly_unreadable_ingredients_is_rejected():
    raw = dish_json(
        "Mystisk",
        ingredients=[
            {"name": "a", "amount": 1, "unit": "bjerg"},
            {"name": "b", "amount": 1, "unit": "sky"},
            {"name": "kartofler", "amount": 1, "unit": "kg"},
        ],
    )
    assert parse_dishes(_answer(raw), max_minutes=45).dishes == []


def test_garbage_gives_error_not_crash():
    for text in ["", "Jeg kan desværre ikke hjælpe.", "{ikke json", '{"dishes": []}', "[]"]:
        result = parse_dishes(text, max_minutes=45)
        assert result.dishes == []
        assert result.error


def test_single_dish_object():
    result = parse_dishes(json.dumps(dish_json("Omelet")), max_minutes=45)
    assert result.dishes[0].name == "Omelet"


def test_extract_json_finds_second_candidate():
    assert extract_json('Se {her} og {"a": 1}') == {"a": 1}
    with pytest.raises(ValueError):
        extract_json("ingenting")


def test_dish_roundtrip():
    dish = parse_dishes(_answer(dish_json("Omelet")), max_minutes=45).dishes[0]
    assert Dish.from_dict(dish.to_dict()) == dish
