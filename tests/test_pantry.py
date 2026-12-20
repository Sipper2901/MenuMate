from datetime import date

import pytest

from engine.pantry import Pantry, PantryItem, parse_pantry_text, split_pantry_text

TODAY = date(2026, 12, 20)


@pytest.mark.parametrize(
    ("text", "name", "amount", "unit"),
    [
        ("2 kg kartofler", "kartofler", 2.0, "kg"),
        ("2kg kartofler", "kartofler", 2.0, "kg"),
        ("6 æg", "æg", 6.0, "stk"),
        ("1,5 l mælk", "mælk", 1.5, "l"),
        ("500 g hakket oksekød", "hakket oksekød", 500.0, "g"),
        ("kartofler 2 kg", "kartofler", 2.0, "kg"),
        ("3 dåser hakkede tomater", "hakkede tomater", 3.0, "dåser"),
        ("2 potatoes", "potatoes", 2.0, "stk"),
        ("mælk", "mælk", None, None),
        ("7-korn brød", "7-korn brød", None, None),
        ("hakket oksekød", "hakket oksekød", None, None),
    ],
)
def test_parse_free_text(text, name, amount, unit):
    item = parse_pantry_text(text)
    assert (item.name, item.amount, item.unit) == (name, amount, unit)
    assert item.use_first  # alt, man skriver ind, skal bruges først


@pytest.mark.parametrize("text", ["", "   ", "12", "2 g", "3,5"])
def test_parse_needs_a_name(text):
    with pytest.raises(ValueError):
        parse_pantry_text(text)


def test_split_several_things_but_not_decimal_commas():
    assert split_pantry_text("2 kg kartofler, 6 æg; mælk\n1,5 l fløde") == [
        "2 kg kartofler",
        "6 æg",
        "mælk",
        "1,5 l fløde",
    ]


def test_item_text_is_readable():
    assert PantryItem("kartofler", 2, "kg").text() == "2 kg kartofler"
    assert PantryItem("kartofler", 500, "g").text() == "500 g kartofler"
    assert PantryItem("æg", 6, "stk").text() == "6 stk æg"
    assert PantryItem("hakkede tomater", 3, "dåser").text() == "3 dåser hakkede tomater"
    assert PantryItem("mælk", 1.5, "l").text("en") == "1.5 l mælk"
    assert PantryItem("rødkål").text() == "rødkål"


def test_prompt_items_put_expiring_things_first_and_cap_the_list():
    pantry = Pantry(
        [
            PantryItem("kartofler", 2, "kg"),
            PantryItem("mælk", 1, "l", expires=date(2026, 12, 24)),
            PantryItem("rødkål"),
            PantryItem("sennep", use_first=False),
        ]
    )
    assert pantry.prompt_items(TODAY) == [
        "mælk (1 l, udløber 24.12)",
        "kartofler (2 kg)",
        "rødkål",
    ]
    assert pantry.prompt_items(TODAY, "en")[0] == "mælk (1 l, expires 24/12)"
    many = Pantry([PantryItem(f"vare {i}") for i in range(50)])
    assert len(many.prompt_items(TODAY)) == 30


def test_unused_pantry_items_are_found():
    pantry = Pantry([PantryItem("kartofler", 2, "kg"), PantryItem("rødkål"), PantryItem("mælk")])
    unused = pantry.unused(TODAY, ["kartofler", "løg", "mælk"])
    assert [i.name for i in unused] == ["rødkål"]
