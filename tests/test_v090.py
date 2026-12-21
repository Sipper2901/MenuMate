"""0.9.0: navne med parentes, lager med +/−, liter/kilo, ekstra butikker og dagenes priser."""

from datetime import date

import pytest

from engine.ai_output import Dish, Ingredient, parse_dishes
from engine.ingredients import clean_name, is_staple, package_size
from engine.models import Offer
from engine.pantry import Pantry, PantryItem, parse_pantry_text, step_pantry_item
from engine.savings import allocate_costs, apply_final_list, price_dishes
from engine.shopping import build_shopping_list, typical_price
from engine.stores import StorePlan, stores_line
from engine.units import price_offer


def priced(business_id: str, name: str, price: float, unit: str = "kilogram"):
    offer = Offer(
        f"o-{business_id}-{name}",
        name,
        "",
        business_id,
        business_id.upper(),
        price,
        None,
        price,
        unit,
        date(2026, 12, 17),
        date(2026, 12, 27),
        "publication",
    )
    return price_offer(offer, use_app_price=True, department="fruits-and-vegetables")


# --- navne med butik eller note i parentes -----------------------------------


def test_clean_name_drops_store_and_notes():
    assert clean_name("rugbrød (brug allerede hjemme)") == "rugbrød"
    assert clean_name("kartofler (REMA 1000)") == "kartofler"
    assert clean_name("salat (forskellige blandinger, f.eks. iceberg") == "salat"
    assert clean_name("(REMA 1000)") == "(REMA 1000)"  # intet navn tilbage: behold det


def test_ai_ingredients_and_stored_menus_are_cleaned():
    raw = (
        '[{"name": "Madder", "minutes": 20, "ingredients": ['
        '{"name": "rugbrød (brug allerede hjemme)", "amount": 2, "unit": "stk"},'
        '{"name": "COMBINO Pasta (Lidl)", "amount": 200, "unit": "g"}],'
        ' "steps": ["Smør"]}]'
    )
    dishes = parse_dishes(raw, max_minutes=60).dishes
    assert [i.name for i in dishes[0].ingredients] == ["rugbrød", "pasta"]  # mærkenavnet ryger også
    old = Ingredient.from_dict({"name": "æg (brug allerede hjemme)", "amount": 2, "unit": "stk"})
    assert old.name == "æg"


def test_pantry_items_without_amount_keep_things_off_the_list():
    dish = Dish(
        "Madder",
        20,
        "",
        (
            Ingredient("rugbrød", 2, "stk"),
            Ingredient("leverpostej", 210, "g"),
            Ingredient("æg", 2, "stk"),
            Ingredient("tomater", 100, "g"),
        ),
        ("x",),
        1.0,
    )
    pantry = Pantry([PantryItem("Rugbrød"), PantryItem("Leverpostej"), PantryItem("æg", 10, "stk")])
    shopping = build_shopping_list([dish], 1.0, pantry, {})
    assert [i.name for i in shopping.to_buy] == ["tomater"]


def test_spice_variants_count_as_staples():
    staples = ["karry", "kanel"]
    assert is_staple("Karrypulver", staples)
    assert is_staple("stødt kanel", staples)
    assert not is_staple("citronsaft", staples)


# --- lageret ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "shown"),
    [
        ("2 mælk", "2 l mælk"),
        ("2 stk mælk", "2 l mælk"),
        ("500 mælk", "500 ml mælk"),
        ("0,5 l fløde", "500 ml fløde"),
        ("2 mel", "2 kg mel"),
        ("6 æg", "6 stk æg"),
        ("rugbrød", "rugbrød"),
        ("3 dåser tomater", "3 dåser tomater"),
    ],
)
def test_pantry_text_uses_litres_and_kilos(text, shown):
    assert parse_pantry_text(text).text() == shown


def test_old_pantry_with_pieces_of_milk_becomes_litres():
    item = PantryItem.from_dict({"name": "mælk", "amount": 2, "unit": "stk"})
    assert (item.amount, item.unit) == (2.0, "l")
    assert package_size("letmælk") == (1.0, "l")


def test_plus_and_minus_steps():
    milk = PantryItem("mælk", 1.0, "l")
    assert milk.step() == (0.5, "l")
    assert step_pantry_item(milk, 0.5).amount == 1.5
    assert step_pantry_item(milk, -250, "ml").amount == pytest.approx(0.75)
    with pytest.raises(ValueError):
        step_pantry_item(milk, 1, "kg")


def test_plus_and_minus_on_items_without_amount():
    bread = PantryItem("rugbrød")
    assert step_pantry_item(bread, -1).amount == 0  # brugt op: fjernes
    one = step_pantry_item(bread, 1)
    assert (one.amount, one.unit) == (1, "stk")
    milk = step_pantry_item(PantryItem("mælk"), 1.0, "l")
    assert (milk.amount, milk.unit) == (1.0, "l")
    assert PantryItem("mælk").step() == (1.0, "l")


# --- ekstra butikker ----------------------------------------------------------


def test_extra_store_with_one_item_is_dropped():
    dish = Dish(
        "Ret",
        30,
        "",
        (Ingredient("kartofler", 1000, "g"), Ingredient("gulerødder", 500, "g")),
        ("x",),
        1.0,
    )
    offers = {
        "kartofler": [priced("lidl", "Kartofler", 5.0), priced("rema", "Kartofler", 9.0)],
        "gulerødder": [priced("rema", "Gulerødder", 8.0)],
    }
    prefer = frozenset({"rema", "coop"})
    plain = build_shopping_list([dish], 1.0, Pantry(), offers, prefer=prefer)
    assert {i.business_id for i in plain.to_buy} == {"lidl", "rema"}
    dropped = build_shopping_list([dish], 1.0, Pantry(), offers, prefer=prefer, min_extra=3)
    assert {i.business_id for i in dropped.to_buy} == {"rema"}


def test_extra_store_without_a_favorite_offer_becomes_unpriced():
    dish = Dish("Ret", 30, "", (Ingredient("pasta", 500, "g"),), ("x",), 1.0)
    offers = {"pasta": [priced("lidl", "Pasta", 10.0)]}
    shopping = build_shopping_list(
        [dish], 1.0, Pantry(), offers, prefer=frozenset({"rema"}), min_extra=3
    )
    assert shopping.to_buy[0].business_id is None
    assert shopping.to_buy[0].price is None


def test_stores_line_leaves_out_unused_store():
    plan = StorePlan(
        allowed_ids=("rema", "365", "lidl"),
        allowed_names=("REMA 1000", "365discount", "Lidl"),
        favorite_ids=("rema", "365"),
        favorite_names=("REMA 1000", "365discount"),
        restricted=True,
    )
    old, new = stores_line(plan, ["rema"])
    assert "Lidl" in old and "Lidl" not in new
    assert new.startswith("Indkøb i 2 butikker")
    assert stores_line(plan, ["rema", "lidl"]) is None


# --- dagenes priser -----------------------------------------------------------


def test_unknown_items_get_a_typical_price_not_the_average_offer():
    dish = Dish(
        "Laks",
        30,
        "",
        (Ingredient("laks", 300, "g"), Ingredient("tomater", 200, "g")),
        ("x",),
        1.0,
    )
    offers = {"laks": [priced("rema", "Laks", 200.0)]}
    cost = price_dishes([dish], 1.0, Pantry(), offers)["Laks"]
    # 200 g tomater skønnes efter en kilopris (ca. 35 kr./kg), ikke som laksens pris.
    assert cost.estimated - cost.cost == pytest.approx(7.0)
    assert cost.estimated - cost.cost < typical_price("produce")


def test_days_add_up_to_the_shopping_total():
    potato = Ingredient("kartofler", 600, "g")
    dishes = [
        Dish("A", 30, "", (potato, Ingredient("laks", 300, "g")), ("x",), 1.0),
        Dish(
            "B",
            30,
            "",
            (Ingredient("kartofler", 300, "g"), Ingredient("løg", 1, "stk")),
            ("x",),
            1.0,
        ),
        Dish("C", 30, "", (Ingredient("rugbrød", 1, "stk"),), ("x",), 1.0),
    ]
    offers = {
        "kartofler": [priced("rema", "Kartofler", 10.0)],
        "laks": [priced("rema", "Laks", 150.0)],
    }
    pantry = Pantry([PantryItem("rugbrød")])
    shopping = build_shopping_list(dishes, 2.0, pantry, offers)
    costs = price_dishes(dishes, 2.0, pantry, offers)
    final = apply_final_list(costs, dishes, shopping, household_units=2.0)
    assert sum(c.estimated for c in final.values()) == pytest.approx(shopping.total_with_guess)
    assert final["C"].estimated == 0  # kun lagervarer
    shares = allocate_costs(dishes, shopping, 2.0)
    # Kartoflerne deles 2:1 efter, hvor meget hver ret bruger.
    potato_price = next(i.price for i in shopping.to_buy if i.name == "kartofler")
    laks_price = next(i.price for i in shopping.to_buy if i.name == "laks")
    assert shares["A"][0] == pytest.approx(laks_price + potato_price * 2 / 3)
