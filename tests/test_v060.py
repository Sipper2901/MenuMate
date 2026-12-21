"""Rettelser og nyt i 0.6.0: én vare ét sted, ingen "0 stk", stykpris, ens retter,
næringsindhold og kernetemperatur."""

from datetime import date

from engine.ai_output import Dish, Ingredient
from engine.doneness import core_temps
from engine.history import History, RepeatRules
from engine.ingredients import format_amount, shopping_amount
from engine.lists import build_rows, looks_like_ours, split_store
from engine.nutrition import dish_nutrition, lookup
from engine.pantry import Pantry
from engine.planner import PlanRequest, build_prompt, generate_dishes
from engine.savings import main_ingredient
from engine.shopping import ShoppingItem, aggregate_needs, build_shopping_list
from engine.similarity import protein_of, too_similar

from .fakes import FakeAI, dish_json

TODAY = date(2026, 12, 21)


def dish(name: str, *ingredients: tuple[str, float, str]) -> Dish:
    return Dish(name, 30, "", tuple(Ingredient(*i) for i in ingredients), ("trin",))


# --- én vare står ét sted -----------------------------------------------------


def test_same_item_in_grams_and_pieces_is_merged():
    dishes = [
        dish("Laks", ("broccoli", 2, "stk")),
        dish("Kylling", ("broccoli", 210, "g")),
        dish("Kylling 2", ("broccoli", 310, "g")),
    ]
    needs = [n for n in aggregate_needs(dishes, 4.0) if n.name == "broccoli"]
    assert len(needs) == 1
    assert needs[0].unit == "stk"
    assert needs[0].amount == 4  # 2 stk + 520 g (1,3 stk) = 3,3 stk, købt hele


def test_heavy_item_in_grams_wins_over_pieces():
    dishes = [dish("A", ("kartofler", 1000, "g")), dish("B", ("kartofler", 2, "stk"))]
    needs = [n for n in aggregate_needs(dishes, 4.0) if n.name == "kartofler"]
    assert len(needs) == 1
    assert needs[0].unit == "kg"
    assert abs(needs[0].amount - 1.24) < 1e-6


def test_lists_never_share_a_key():
    items = [
        ShoppingItem("broccoli", 3, "stk", "3 stk broccoli", store="REMA 1000"),
        ShoppingItem("broccoli", 0.5, "kg", "500 g broccoli", store="365discount"),
    ]
    rows = build_rows(items, main_store="REMA 1000")
    keys = [r.key for r in rows]
    assert len(set(keys)) == 2
    assert "broccoli" in keys


# --- ingen "0 stk citron" ------------------------------------------------------


def test_small_pieces_are_fractions_not_zero():
    assert format_amount(0.13, "stk") == "¼ stk"
    assert format_amount(0.5, "stk") == "½ stk"
    assert format_amount(0.7, "stk") == "¾ stk"
    assert format_amount(0.5, "stk", "en") == "½ pcs"
    assert format_amount(2, "stk") == "2 stk"


def test_pieces_are_bought_whole():
    assert shopping_amount(0.13, "stk") == 1
    assert shopping_amount(2.08, "stk") == 2
    assert shopping_amount(2.4, "stk") == 3
    assert shopping_amount(0.3, "kg") == 0.3


def test_lemon_for_juice_is_never_zero_on_the_list():
    shopping = build_shopping_list(
        [dish("Laks", ("citron", 0.25, "stk")), dish("Fisk", ("Citron", 0, "stk"))],
        2.0,
        Pantry(),
        {},
    )
    lemons = [i for i in shopping.items if i.name.casefold() == "citron"]
    assert len(lemons) == 1
    assert lemons[0].display == "1 stk citron"


# --- stykpris i stedet for "ca." ----------------------------------------------


def test_price_text_shows_the_price_per_piece():
    item = ShoppingItem(
        "kartofler",
        1.5,
        "kg",
        "1,5 kg kartofler",
        price=24.0,
        packages=2,
        unit_price=12.0,
        price_unit="kg",
    )
    assert item.price_text() == "12,00 kr. pr. stk · køb 2 · 12,00 kr./kg"
    single = ShoppingItem(
        "citron", 1, "stk", "1 stk citron", price=5.0, unit_price=5.0, price_unit="stk"
    )
    assert single.price_text() == "5,00 kr. pr. stk"
    loose = ShoppingItem("løg", 0.5, "kg", "500 g løg", price=6.0, unit_price=12.0, price_unit="kg")
    assert loose.price_text("en") == "12.00 kr./kg"
    assert ShoppingItem("salt", None, None, "salt").price_text() == ""


# --- butik i parentes fra den anden liste --------------------------------------


def test_external_item_goes_to_the_store_it_names():
    stores = ["REMA 1000", "Lidl", "365discount"]
    assert split_store("2 stk tomater (Lidl)", stores) == ("Lidl", "2 stk tomater")
    assert split_store("mælk (rema)", stores) == ("REMA 1000", "mælk")
    assert split_store("mælk", stores) == (None, "mælk")
    item = ShoppingItem("løg", 1, "stk", "1 stk løg", store="REMA 1000")
    rows = build_rows(
        [item], external=[("u1", "kaffe (Lidl)")], main_store="REMA 1000", stores=["Lidl"]
    )
    assert {r.text: r.store for r in rows}["kaffe (Lidl)"] == "Lidl"


def test_recognises_items_menumate_wrote_itself():
    chains = ["føtex", "REMA 1000", "365discount"]
    assert looks_like_ours("3 stk tomater (føtex)", chains)
    assert looks_like_ours("520 g broccoli (365discount)", chains)
    assert looks_like_ours("1,25 kg KYLLINGEBRYSTFILET (REMA 1000)", chains)
    assert not looks_like_ours("tomater (føtex)", chains)  # skrevet af en person
    assert not looks_like_ours("2 stk gaver (mormor)", chains)
    assert not looks_like_ours("kaffe", chains)


# --- ens retter ----------------------------------------------------------------

CHICKEN_MASH = dish(
    "Kyllingebryst med kartoffel-broccoli-mos og ristede tomater",
    ("kyllingebrystfilet", 420, "g"),
    ("kartofler", 520, "g"),
    ("broccoli", 210, "g"),
    ("stilktomater", 160, "g"),
)


def test_near_identical_dishes_are_too_similar():
    twin = dish(
        "Kyllingebryst med kartoffel-broccoli-mos og ristede stilktomater",
        *[(i.name, i.amount, i.unit) for i in CHICKEN_MASH.ingredients],
    )
    salmon = dish("Laksefilet med kartofler og broccoli", ("laksefilet", 310, "g"))
    pasta = dish("Pasta med hakket oksekød", ("hakket oksekød", 300, "g"), ("pasta", 200, "g"))
    assert too_similar(CHICKEN_MASH, twin)
    assert not too_similar(CHICKEN_MASH, salmon)
    assert not too_similar(CHICKEN_MASH, pasta)


def test_main_ingredient_is_the_protein_not_the_potatoes():
    assert protein_of(CHICKEN_MASH) == "kylling"
    assert main_ingredient(CHICKEN_MASH) == "kylling"
    assert protein_of(dish("Æggekage", ("SKRABEÆG", 4, "stk"))) == "æg"


async def test_planner_rejects_twins_and_too_much_of_one_protein():
    chicken = [{"name": "kyllingebryst", "amount": 400, "unit": "g"}]
    ai = FakeAI(
        [
            dish_json("Kylling i karry med ris", ingredients=chicken),
            dish_json("Kylling i karry med ris og ærter", ingredients=chicken),
            dish_json("Kyllingespyd med salat", ingredients=chicken),
            dish_json("Kyllingesuppe", ingredients=chicken),
            dish_json("Kartoffelsuppe med porrer"),
            dish_json("Laks i ovn", ingredients=[{"name": "laks", "amount": 400, "unit": "g"}]),
        ]
    )
    result = await generate_dishes(ai, PlanRequest(dinners=4), History(), RepeatRules(), TODAY)
    names = [d.name for d in result.dishes]
    assert "Kylling i karry med ris og ærter" not in names
    assert sum(1 for d in result.dishes if protein_of(d) == "kylling") <= 2
    assert "Laks i ovn" in names


def test_prompt_asks_for_variety_and_core_temperature():
    prompt = build_prompt(PlanRequest(), 3, avoid=[], already=[])
    assert "hovedproteiner" in prompt
    assert "kernetemperatur" in prompt


# --- næringsindhold ------------------------------------------------------------


def test_nutrition_per_100_g_and_per_portion():
    result = dish_nutrition(
        dish(
            "Pasta med kødsauce",
            ("MADVÆRKET Hakket oksekød", 500, "g"),
            ("COMBINO Pasta i bronzeform", 400, "g"),
            ("hakkede tomater", 1, "dåse"),
            ("olivenolie", 2, "spsk"),
            ("salt", 1, "tsk"),
        )
    )
    assert result is not None
    per100 = result["per_100g"]
    assert 100 < per100["kcal"] < 200
    assert 6 < per100["protein"] < 12
    assert result["per_portion"]["kcal"] > 500
    assert result["coverage"] == 1.0


def test_nutrition_is_left_out_when_too_little_is_known():
    assert (
        dish_nutrition(dish("Mystisk", ("noget helt ukendt", 900, "g"), ("løg", 1, "stk"))) is None
    )


def test_lookup_finds_the_food_inside_brand_names():
    assert lookup("Fersk laksefilet") == "laks"
    assert lookup("PARBOILED RIS") == "ris"
    assert lookup("hvidløg") == "hvidløg"
    assert lookup("frilandsæg") == "æg"


# --- kernetemperatur -----------------------------------------------------------


def test_core_temperatures():
    texts = [t.text() for t in core_temps(CHICKEN_MASH)]
    assert texts == ["Kylling/fjerkræ: 75 °C (gennemstegt)"]
    mince = core_temps(dish("Bolognese", ("MADVÆRKET Hakket oksekød", 300, "g")))
    assert mince[0].temp == "75 °C"
    salmon = core_temps(dish("Laks", ("Fersk laksefilet", 300, "g")))
    assert salmon[0].key == "salmon"
    assert (
        core_temps(dish("Kartoffelsuppe", ("kartofler", 1, "kg"), ("røget laks", 100, "g"))) == []
    )
