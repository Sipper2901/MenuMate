"""Pakker og bakker: man køber hele pakker, og resten kommer på lageret."""

from __future__ import annotations

import pytest

from engine.ai_output import Dish, Ingredient
from engine.packs import MEAT_PACKS_KG, is_meat_tray, pack_plan
from engine.pantry import Pantry
from engine.shopping import ShoppingItem, build_shopping_list


def dish(*ingredients: Ingredient) -> Dish:
    return Dish("Ret", 30, "", tuple(ingredients), ("x",), 1.0)


def test_meat_comes_in_450_700_and_800_gram_trays():
    assert MEAT_PACKS_KG == (0.45, 0.7, 0.8)
    assert pack_plan("hakket oksekød", 0.5, "kg").packs == (0.7,)
    assert pack_plan("hakket oksekød", 0.45, "kg").packs == (0.45,)
    assert pack_plan("kyllingebryst", 0.75, "kg").packs == (0.8,)
    assert sorted(pack_plan("hakket svinekød", 0.9, "kg").packs) == [0.45, 0.45]
    assert sorted(pack_plan("svinemørbrad", 1.5, "kg").packs) == [0.7, 0.8]
    big = pack_plan("hakket oksekød", 5.0, "kg")
    assert big.total >= 5.0


def test_not_everything_is_a_meat_tray():
    assert is_meat_tray("hakket oksekød") and is_meat_tray("kyllingelår")
    assert not is_meat_tray("bacon")
    assert not is_meat_tray("laks")
    assert not is_meat_tray("kartofler")
    assert pack_plan("kartofler", 1.0, "kg") is None


def test_other_items_use_the_usual_package():
    assert pack_plan("mælk", 0.4, "l").packs == (1.0,)
    assert pack_plan("piskefløde", 0.3, "l").packs == (0.25, 0.25)
    assert pack_plan("mælk", 2, "stk") is None  # forkert enhed


def test_the_list_buys_a_whole_tray_and_notes_the_rest():
    shopping = build_shopping_list(
        [dish(Ingredient("hakket oksekød", 500, "g"))], 1.0, Pantry(), {}
    )
    meat = next(i for i in shopping.items if i.name == "hakket oksekød")
    assert meat.amount == pytest.approx(0.5)
    assert meat.bought_amount == pytest.approx(0.7)
    assert meat.leftover == pytest.approx(0.2)
    assert meat.display == "700 g hakket oksekød"
    assert "200 g kommer på lageret" in meat.note
    # skønnet er for hele bakken
    assert meat.guess == pytest.approx(0.7 * 95)
    again = ShoppingItem.from_dict(meat.to_dict())
    assert again.bought_amount == pytest.approx(0.7)


def test_an_exact_tray_has_no_rest():
    shopping = build_shopping_list(
        [dish(Ingredient("hakket oksekød", 800, "g"))], 1.0, Pantry(), {}
    )
    meat = next(i for i in shopping.items if i.name == "hakket oksekød")
    assert meat.bought_amount is None and meat.leftover == 0


def test_two_trays_are_written_as_trays():
    shopping = build_shopping_list(
        [dish(Ingredient("hakket oksekød", 850, "g"))], 1.0, Pantry(), {}
    )
    meat = next(i for i in shopping.items if i.name == "hakket oksekød")
    assert meat.display == "2 × 450 g hakket oksekød"


def _offer(name: str, price: float, size: float, unit: str):
    from dataclasses import replace

    from engine.models import Offer
    from engine.units import price_offer

    offer = Offer(
        f"o-{name}", name, "", "rema", "REMA 1000", price, None, price / size, "kilogram",
        None, None, "publication",
    )  # fmt: skip
    base = price_offer(offer, use_app_price=True, department="meat-and-fish")
    return replace(
        base, price=price, unit_price=price / size, unit=unit, package_amount=size,
        multi=False, suspicious=False,
    )  # fmt: skip


def test_offers_show_what_goes_in_the_basket():
    offers = {
        "hakket oksekød": [_offer("Hakket oksekød 400 g", 35.0, 0.4, "kg")],
        "broccoli": [_offer("Broccoli", 15.0, 1.0, "stk")],
    }
    shopping = build_shopping_list(
        [dish(Ingredient("hakket oksekød", 420, "g"), Ingredient("broccoli", 5, "stk"))],
        1.0,
        Pantry(),
        offers,
    )
    meat = next(i for i in shopping.items if i.name == "hakket oksekød")
    assert meat.display == "2 × 400 g hakket oksekød"
    assert "menuen bruger 420 g" in meat.note
    assert "380 g tilovers" in meat.note
    assert meat.bought_amount == pytest.approx(0.8)
    broccoli = next(i for i in shopping.items if i.name == "broccoli")
    assert broccoli.display == "5 stk broccoli"
