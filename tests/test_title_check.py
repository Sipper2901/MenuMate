"""0.11.1: rettens navn skal passe med ingredienserne."""

import json

from engine.ai_output import parse_dishes
from engine.title_check import missing_from_title

from .fakes import dish_json


def test_the_reported_dish_without_pasta_is_caught() -> None:
    names = ["oksekød i tern", "løg", "hakkede tomater", "bouillon"]
    assert missing_from_title("Oksekødgryde med pasta og tomater", names) == ["pasta"]


def test_matching_names_and_other_spellings_pass() -> None:
    assert not missing_from_title("Oksekødgryde med pasta", ["oksekød", "penne"])
    assert not missing_from_title("Spaghetti bolognese", ["hakket oksekød", "spaghetti"])
    assert not missing_from_title("Tomatsuppe", ["passata", "løg"])
    assert not missing_from_title("Kartoffelmos", ["bagekartofler", "mælk"])
    assert not missing_from_title("Kylling i karry med ris", ["kyllingebryst", "basmatiris"])
    assert not missing_from_title("Beef stew with rice", ["beef", "rice"])


def test_words_inside_other_words_do_not_count() -> None:
    # "ris" inde i "pariserbøf" er ikke et løfte om ris
    assert not missing_from_title("Pariserbøf", ["hakket oksekød", "rugbrød"])
    assert not missing_from_title("Wok med grønt", ["broccoli"])


def test_parse_rejects_a_dish_whose_name_promises_too_much() -> None:
    bad = dish_json(
        "Gryde med pasta",
        ingredients=[{"name": "oksekød", "amount": 500, "unit": "g"}],
    )
    good = dish_json(
        "Gryde med pasta",
        ingredients=[
            {"name": "oksekød", "amount": 500, "unit": "g"},
            {"name": "pasta", "amount": 400, "unit": "g"},
        ],
    )
    result = parse_dishes(json.dumps({"dishes": [bad]}), max_minutes=60)
    assert not result.dishes
    assert "pasta" in result.rejected[0][1]
    assert parse_dishes(json.dumps({"dishes": [good]}), max_minutes=60).dishes
