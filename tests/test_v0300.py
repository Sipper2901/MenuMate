"""0.30.0: linjerne på en kvittering findes i butikkens sortiment."""

from __future__ import annotations

from datetime import date

import pytest

from engine.pricebook import PriceBook
from engine.purchases import Bought, parse_amount
from engine.receipt_shelf import identify
from engine.rema import Catalog, ShelfItem, ShelfPrice

DAY = date(2026, 12, 22)
RANGE = [
    ("STØDT NELLIKER", "20 GR.", 11.95),
    ("KANEL STØDT", "30 GR.", 11.95),
    ("INGEFÆR STØDT", "18 GR.", 12.0),
    ("KOKOSMEL", "200 GR.", 14.95),
    ("PEPPERONI", "80 GR.", 14.95),
    ("SMØR", "200 GR.", 14.95),
    ("RUGBRØD", "1 KG.", 14.95),
    ("KOSMETIKSPEJL", "1 STK.", 14.95),
    ("KONDENSERET MÆLK", "397 GR.", 16.95),
    ("APPELSIN", "1.5 LTR.", 16.95),
    ("CHORIZO", "90 GR.", 9.95),
    ("TACO SKALLER", "150 GR.", 9.95),
    ("LETMÆLK", "1 LTR.", 10.0),
    ("MINIMÆLK", "1 LTR.", 10.0),
]
CATALOG = Catalog(
    [
        ShelfItem(str(i), name, size, (ShelfPrice(price, None, None),))
        for i, (name, size, price) in enumerate(RANGE)
    ],
    DAY,
)


@pytest.mark.parametrize(
    ("text", "price", "guess", "expected"),
    [
        ("KUKOSHELM", 14.95, "bouillon", ("kokosmel", 0.2, "kg", "baking")),
        ("KUKOSHELM", 14.95, "", ("kokosmel", 0.2, "kg", "baking")),
        ("STOOT NELL.", 11.95, "nelliker", ("stødt nelliker", 0.02, "kg", "spices")),
        ("INGEFÆR STOOT", 12, "hakket ingefær", ("stødt ingefær", 0.018, "kg", "spices")),
        ("KONDENSERET M.", 16.95, "kondenseret mælk", ("kondenseret mælk", 0.397, "kg", "baking")),
        ("TAGA CHURIZO", 9.95, "chorizo", ("chorizo", 0.09, "kg", "cold_cuts")),
        ("2 LETMÆLK", 20, "letmælk", ("letmælk", 2.0, "l", "dairy")),
        ("MÆLK", 10, "mælk", None),  # let- eller minimælk?
        ("6 LURPAK", 42, "smør", None),  # prisen findes ikke
        ("VASKEPULVER", 14.95, "vaskepulver", None),
    ],
)
def test_a_line_is_found_by_price_and_text(text, price, guess, expected):
    found = identify(Bought(text, price, guess), DAY, CATALOG)
    assert (found and (found.name, found.amount, found.unit, found.category)) == expected


def test_amounts_as_people_write_them():
    assert parse_amount("200 g") == (0.2, "kg") and parse_amount("1,5 l") == (1.5, "l")
    assert parse_amount("3") == parse_amount("3 stk.") == (3.0, "stk")
    assert parse_amount("en smule") is None and parse_amount("0 g") is None


def test_a_wrong_price_can_be_forgotten():
    book = PriceBook()
    book.learn_receipt("dims", 1, "stk", 14.95, DAY, sized=False)
    book.forget_paid("dims", 1, 20.0)
    assert book.remembered("dims") == (14.95, "stk")
    book.forget_paid("dims", 1, 14.95)
    assert book.remembered("dims") is None
