"""0.32.0: + og − på lageret følger pakken fra kvitteringen."""

from datetime import date

import pytest

from custom_components.menumate.engine.budget import Ledger
from custom_components.menumate.engine.pantry import PantryItem
from custom_components.menumate.engine.purchases import Bought, pack_size, pack_sizes


@pytest.mark.parametrize(
    ("text", "name", "amount", "unit", "sized", "pack"),
    [
        ("6 LURPAK", "smør", 1.2, "kg", True, (0.2, "kg")),
        ("SMØR 200 G", "smør", 0.2, "kg", True, (0.2, "kg")),
        ("2 X HK. OKSEKØD 400G", "hakket oksekød", 0.8, "kg", True, (0.4, "kg")),
        ("ØL 24 X 33 CL", "øl", 7.92, "l", True, (0.33, "l")),
        ("3 PAK PASTA", "pasta", 1.5, "kg", True, (0.5, "kg")),
        ("LETMÆLK", "letmælk", 6.0, "l", False, (1.0, "l")),
        ("ÆG 10 STK", "æg", 10.0, "stk", False, None),
        ("UKENDT", "", None, None, False, None),
    ],
)
def test_one_pack(text, name, amount, unit, sized, pack):
    assert pack_size(Bought(text, 10.0, name, amount, unit, sized=sized)) == pack


def test_the_latest_receipt_decides():
    ledger = Ledger()
    new = ledger.add_receipt(date(2026, 12, 20), 50)
    old = ledger.add_receipt(date(2026, 12, 1), 50)
    old.lines = [
        Bought("SMØR", 20, "smør", 0.25, "kg", sized=True),
        Bought("RIS", 9, "ris", 1, "kg"),
    ]
    new.lines = [Bought("2 SMØR", 40, "Smør", 0.4, "kg", sized=True)]
    assert pack_sizes(ledger, ["smør", "ris", "salt"]) == {"smør": (0.2, "kg"), "ris": (1.0, "kg")}


def test_the_step_is_in_the_unit_of_the_item():
    pack = (0.2, "kg")
    assert PantryItem("smør", 1.2, "kg").step(pack) == (0.2, "kg")
    assert PantryItem("smør", 600, "g").step(pack) == (200.0, "g")
    assert PantryItem("smør").step(pack) == (0.2, "kg")
    assert PantryItem("smør", 2, "stk").step(pack) == (1.0, "stk")  # kan ikke regnes om
    assert PantryItem("smør", 1.2, "kg").step() == (0.5, "kg")
