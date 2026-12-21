"""Version 0.7.0: lager med forbrug, foretrukne varer, valgte dage, rester, kokken og status."""

import random
from datetime import date, timedelta

import pytest

from engine.ai_output import Dish, Ingredient
from engine.chef import chef_name, phrase
from engine.pantry import Pantry, PantryItem, Use, consume
from engine.planner import leftovers_source, menu_days, with_leftovers
from engine.preferences import (
    apply_preferences,
    parse_preferences,
    prompt_line,
    remove_preference,
    set_preference,
)
from engine.progress import listening, report

MONDAY = date(2026, 12, 21)


def dish(name: str, minutes: int = 30, *ingredients: Ingredient) -> Dish:
    return Dish(name, minutes, "", tuple(ingredients), ("Lav den",))


# --- lageret ------------------------------------------------------------------


def test_using_eggs_counts_down():
    pantry = Pantry([PantryItem("æg", 10, "stk")])
    taken = consume(pantry, [Use("æg", 2, "stk")])
    assert pantry.get("æg").amount == 8
    assert [(t.name, t.amount) for t in taken] == [("æg", 2)]


def test_grams_and_pieces_are_converted():
    pantry = Pantry([PantryItem("løg", 4, "stk"), PantryItem("kartofler", 1, "kg")])
    consume(pantry, [Use("løg", 300, "g"), Use("kartofler", 520, "g")])
    assert pantry.get("løg").amount == pytest.approx(2)  # et løg vejer ca. 150 g
    assert pantry.get("kartofler").amount == pytest.approx(0.48)


def test_used_up_is_removed_and_can_be_put_back():
    pantry = Pantry([PantryItem("mælk", 1, "l", expires=date(2026, 12, 24))])
    taken = consume(pantry, [Use("mælk", 2, "l")])
    assert pantry.get("mælk") is None
    for item in taken:
        pantry.add(item)
    back = pantry.get("mælk")
    assert back.amount == pytest.approx(1) and back.expires == date(2026, 12, 24)


def test_unknown_amounts_and_small_units_are_left_alone():
    pantry = Pantry([PantryItem("mel"), PantryItem("salt", 1, "kg")])
    assert consume(pantry, [Use("mel", 200, "g"), Use("salt", 1, "tsk")]) == []
    assert pantry.get("mel") is not None and pantry.get("salt").amount == 1


def test_other_units_keep_their_name():
    pantry = Pantry([PantryItem("hakkede tomater", 3, "dåser")])
    consume(pantry, [Use("hakkede tomater", 1, "stk")])
    item = pantry.get("hakkede tomater")
    assert item.amount == pytest.approx(2) and item.unit == "dåser"


# --- foretrukne varer -----------------------------------------------------------


def test_preferred_items_are_parsed_and_used():
    prefs = parse_preferences("mælk = skummælk\nhavregryn, grovvalsede havregryn -> øko havregryn")
    assert [p.preferred for p in prefs] == ["skummælk", "øko havregryn"]
    d = dish(
        "Grød",
        10,
        Ingredient("Mælk", 5, "dl"),
        Ingredient("kokosmælk", 2, "dl"),
        Ingredient("frisk mælk", 1, "dl"),
        Ingredient("grovvalsede havregryn", 100, "g"),
    )
    names = [i.name for i in apply_preferences(d, prefs).ingredients]
    assert names == ["skummælk", "kokosmælk", "skummælk", "øko havregryn"]


def test_english_menu_keeps_the_english_name():
    d = dish("Porridge", 10, Ingredient("milk", 5, "dl", name_da="mælk"))
    changed = apply_preferences(d, parse_preferences("mælk = skummælk")).ingredients[0]
    assert changed.name == "milk" and changed.name_da == "skummælk"


def test_preferences_can_be_added_changed_and_removed():
    text = set_preference("", "mælk", "skummælk")
    text = set_preference(text, "mælk", "letmælk")
    assert parse_preferences(text)[0].preferred == "letmælk"
    text, changed = remove_preference(text, "mælk")
    assert changed and parse_preferences(text) == ()
    assert remove_preference(text, "mælk")[1] is False
    assert "letmælk" in prompt_line(parse_preferences("mælk = letmælk"), "da")


# --- dage og rester ---------------------------------------------------------------


def test_only_weekdays():
    days = menu_days(MONDAY + timedelta(days=2), 5, (0, 1, 2, 3, 4))
    assert [d.weekday() for d in days] == [2, 3, 4, 0, 1]  # onsdag til tirsdag, uden weekend
    assert menu_days(MONDAY, 3) == [MONDAY, date(2026, 12, 22), date(2026, 12, 23)]


def test_leftovers_day_is_chosen_and_falls_back_to_random():
    days = menu_days(MONDAY, 5, (0, 1, 2, 3, 4))
    assert leftovers_source(days, "off") is None
    assert leftovers_source(days, "2") == date(2026, 12, 23)  # onsdag
    # Fredag har ingen dag efter på menuen, så der vælges en tilfældig dag
    picked = leftovers_source(days, "4", random.Random(1))
    assert picked in days[:-1]
    assert leftovers_source([MONDAY], "random") is None


def test_big_dish_gets_leftovers_the_next_day():
    days = menu_days(MONDAY, 4)
    dishes = [dish("Lasagne", 70), dish("Suppe", 20), dish("Pasta", 15)]
    planned = with_leftovers(dishes, days, date(2026, 12, 22))
    assert [p.day for p in planned] == days
    tuesday, wednesday = planned[1], planned[2]
    assert tuesday.dish.name == "Lasagne" and not tuesday.is_leftovers
    assert wednesday.dish.name == "Lasagne" and wednesday.leftovers_from == tuesday.day
    assert {p.dish.name for p in planned} == {"Lasagne", "Suppe", "Pasta"}


# --- kokken og status ---------------------------------------------------------------


def test_chef_name_and_phrases():
    assert chef_name("", "da") == "Kokken"
    assert chef_name("  Bent  ", "da") == "Bent"
    assert phrase("ai", "Bent", "da", 1).startswith("Bent ")
    assert phrase("market", "Kokken", "en", 2).startswith("Kokken ")


def test_progress_only_reaches_a_listener():
    report("stores", radius="5")  # ingen modtager: der sker ingenting
    seen = []
    with listening(lambda step, values: seen.append((step, values))):
        report("got", have=2, want=7)
    report("list")
    assert seen == [("got", {"have": 2, "want": 7})]


# --- mælk (0.7.1) -----------------------------------------------------------------


def test_plain_milk_becomes_your_milk_and_others_are_left_alone():
    from engine.milk import apply_milk, other_milks

    d = dish(
        "Pandekager",
        20,
        Ingredient("mælk", 5, "dl"),
        Ingredient("kokosmælk", 2, "dl"),
        Ingredient("kærnemælk", 1, "dl"),
        Ingredient("Økologisk sødmælk", 1, "dl"),
    )
    changed = apply_milk(d, "letmaelk")
    assert [i.name for i in changed.ingredients] == [
        "letmælk",
        "kokosmælk",
        "kærnemælk",
        "Økologisk sødmælk",
    ]
    # Sødmælk skiftes ikke af sig selv: den gives besked om
    assert other_milks(changed, "letmaelk") == ["Økologisk sødmælk"]
    assert other_milks(changed, "soedmaelk") == ["letmælk"]
    assert apply_milk(d, "none") is d and other_milks(d, "none") == []


def test_other_milk_can_be_swapped_in_one_dish():
    from engine.milk import apply_milk, swap_milk

    d = dish("Grød", 10, Ingredient("skummælk", 5, "dl"))
    assert swap_milk(d, "skummælk", "letmaelk").ingredients[0].name == "letmælk"
    english = dish("Porridge", 10, Ingredient("milk", 5, "dl", name_da="mælk"))
    milk = apply_milk(english, "skummaelk", "en").ingredients[0]
    assert milk.name == "skimmed milk" and milk.name_da == "skummælk"


# --- undgå-listen (0.7.2) ---------------------------------------------------------


def test_avoided_things_are_found_also_by_their_group():
    from engine.avoid import avoided_in, parse_avoid

    avoid = parse_avoid("svampe, Koriander ,svampe")
    assert avoid == ("svampe", "Koriander")
    assert avoided_in(dish("Pasta", 20, Ingredient("champignon", 200, "g")), avoid) == "svampe"
    assert avoided_in(dish("Suppe", 20, Ingredient("frisk koriander", 1, "bundt")), avoid)
    assert avoided_in(dish("Gryde", 20, Ingredient("kartofler", 500, "g")), avoid) is None
    # Korte ord tæller kun som hele ord eller sidst i et sammensat ord
    onions = parse_avoid("løg")
    for plain in ("løg", "Løg", "gule løg", "hakket løg"):
        assert avoided_in(dish("A", 10, Ingredient(plain, 1, "stk")), onions) == "løg"
    # "Løg" er kun almindelige løg
    for other in (
        "rødløg",
        "røde løg",
        "skalotteløg",
        "forårsløg",
        "perleløg",
        "purløg",
        "løgpulver",
        "hvidløg",
        "Hvidløg",
        "hvidløgsfed",
        "hakket hvidløg",
    ):
        assert avoided_in(dish("C", 10, Ingredient(other, 2, "stk")), onions) is None, other
    garlic = parse_avoid("hvidløg")
    assert avoided_in(dish("D", 10, Ingredient("løg", 1, "stk")), garlic) is None
    assert avoided_in(dish("D", 10, Ingredient("rødløg", 1, "stk")), garlic) is None
    assert avoided_in(dish("E", 10, Ingredient("hvidløg", 2, "fed")), garlic) == "hvidløg"


def test_dishes_with_avoided_things_are_rejected():
    import asyncio
    import json

    from engine.history import History, RepeatRules
    from engine.planner import PlanRequest, generate_dishes

    from .fakes import dish_json

    answer = json.dumps(
        {
            "dishes": [
                dish_json(
                    "Champignonsuppe", 20, [{"name": "champignon", "amount": 300, "unit": "g"}]
                ),
                dish_json("Kartoffelmos", 20),
            ]
        }
    )
    prompts = []

    async def ask(prompt: str) -> str:
        prompts.append(prompt)
        return answer

    request = PlanRequest(dinners=1, avoid=("svampe",))
    result = asyncio.run(
        generate_dishes(ask, request, History(), RepeatRules(), MONDAY, max_attempts=1)
    )
    assert [d.name for d in result.dishes] == ["Kartoffelmos"]
    assert any("svampe" in why for _, why in result.rejected)
    assert "svampe" in prompts[0]
