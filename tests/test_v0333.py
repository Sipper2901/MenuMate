"""0.33.3: trin, som AI'en pakker ind i felter, vises som almindelig tekst."""

import json

import pytest

from engine.ai_output import Dish, parse_dishes, step_text

from .fakes import dish_json


@pytest.mark.parametrize(
    ("raw", "text"),
    [
        ("Kog ris.", "Kog ris."),
        ({"step": "Kog ris."}, "Kog ris."),
        ({"step": 1, "text": "Kog ris."}, "Kog ris."),
        ({"step": "1", "instruction": "Kog ris."}, "Kog ris."),
        ("{'step': 'Kog ris.'}", "Kog ris."),
        ('{"step": "Kog ris."}', "Kog ris."),
        ("{ikke et felt}", "{ikke et felt}"),
        ({"step": 1}, ""),
        (None, ""),
    ],
)
def test_step_text(raw, text):
    assert step_text(raw) == text


def test_packed_steps_from_the_ai_and_from_a_saved_menu():
    raw = dish_json("Kartoffelsuppe", 25)
    plain = parse_dishes(json.dumps({"dishes": [raw]}), max_minutes=45).dishes[0]
    packed = {**raw, "steps": [{"step": s} for s in raw["steps"]]}
    assert parse_dishes(json.dumps({"dishes": [packed]}), max_minutes=45).dishes[0] == plain
    # En menu, der er gemt med fejlen, bliver læselig igen uden at blive lavet om
    saved = {**plain.to_dict(), "steps": [str({"step": s}) for s in plain.steps]}
    assert Dish.from_dict(saved) == plain
