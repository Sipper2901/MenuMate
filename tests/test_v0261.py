"""0.26.1: rettelser fra den store gennemgang af koden."""

from __future__ import annotations

from datetime import date

import pytest

from engine.ai_output import Dish, Ingredient, _parse_ingredient, _to_minutes, _to_number
from engine.aisles import classify
from engine.avoid import avoided_in
from engine.budget import price_meal
from engine.diet import violation
from engine.doneness import core_temps
from engine.geo import Location
from engine.history import History
from engine.ingredients import ingredient_text
from engine.matcher import name_matches
from engine.models import Person, Sex
from engine.names import same_item
from engine.packs import is_meat_tray
from engine.pantry import Pantry, PantryItem, parse_pantry_text, split_pantry_text
from engine.planner import PlannedDinner
from engine.pricebook import PriceBook
from engine.providers.base import ProviderError
from engine.recipes import make_recipe
from engine.salling import Salling
from engine.service import PlanSettings, make_plan, refresh_menu
from engine.shopping import ShoppingItem, ShoppingList, build_shopping_list
from engine.themes import fits
from engine.title_check import missing_from_steps, missing_from_title
from engine.units import parse_package

from .fakes import FakeAI, FakeProvider, dish_json

HOME = Location(latitude=55.3959, longitude=10.3883)
MONDAY = date(2026, 12, 21)
PEOPLE = [Person("p1", "Simon", Sex.MALE, 35, MONDAY)]


def dish(name: str, *rows: tuple[str, float, str], steps=("Steg det",)) -> Dish:
    return Dish(name, 20, "", tuple(Ingredient(*r) for r in rows), tuple(steps))


async def test_fixed_days_and_own_recipes_together() -> None:
    """Faste dage gav en fejl, så snart der var gemt en egen opskrift."""
    outcome = await make_plan(
        ask=FakeAI([dish_json("Kartoffelsuppe"), dish_json("Kyllingegryde")]),
        provider=FakeProvider(),
        location=HOME,
        persons=PEOPLE,
        pantry=Pantry(),
        history=History(),
        settings=PlanSettings(
            dinners=2,
            themes=((0, "pizza"),),
            own_recipes=(make_recipe("Fars pizza", 30, "500 g mel\n200 g ost", "Bag i ovnen"),),
            own_count=1,
        ),
        today=MONDAY,
        start=MONDAY,
    )
    assert outcome.dinners[0].dish.name == "Fars pizza"
    assert len(outcome.dinners) == 2


def test_roasted_is_not_rice() -> None:
    assert missing_from_title("Kylling med ristede rodfrugter", ["kylling", "gulerod"]) == []
    assert missing_from_title("Kylling med ris", ["kylling"]) == ["ris"]
    assert missing_from_title("Risotto", ["løg"]) == ["ris"]


@pytest.mark.parametrize(
    ("wanted", "other"),
    [
        ("løg", "Hvidløg"),
        ("løg", "Forårsløg"),
        ("mælk", "kokosmælk"),
        ("kartofler", "kartoffelmel"),
        ("tomater", "Hakkede tomater"),
        ("tomater", "tomatpuré"),
        ("fløde", "flødeost"),
        ("smør", "peanutsmør"),
        ("kylling", "kyllingebouillon"),
        ("peber", "peberfrugt"),
    ],
)
def test_similar_words_are_other_goods(wanted: str, other: str) -> None:
    assert not name_matches(wanted, other)


def test_garlic_cloves_are_not_whole_garlics() -> None:
    dishes = [dish(f"Ret {c}", ("hvidløg", 2, "fed")) for c in "abcde"]
    items = build_shopping_list(dishes, 4, Pantry(), {}).items
    assert [i.display for i in items] == ["1 stk hvidløg"]
    assert ingredient_text("hvidløg", 3.2, "fed") == "3 fed hvidløg"
    assert ingredient_text("garlic", 1, "cloves", "en") == "1 clove garlic"


def test_pantry_in_another_unit_and_used_only_once() -> None:
    onions = Pantry([PantryItem("løg", 1, "kg")])
    item = build_shopping_list([dish("Ret", ("løg", 3, "stk"))], 4, onions, {}).items[0]
    assert item.covered_by_pantry
    meat = Pantry([PantryItem("hakket oksekød", 500, "g")])
    both = dish("Ret", ("hakket oksekød", 500, "g"), ("oksekød", 400, "g"))
    items = {i.name: i for i in build_shopping_list([both], 4, meat, {}).items}
    assert items["hakket oksekød"].covered_by_pantry
    assert not items["oksekød"].covered_by_pantry


def test_the_exact_item_is_found_first() -> None:
    pantry = Pantry([PantryItem("basmatiris", 1, "kg"), PantryItem("ris", 2, "kg")])
    found = pantry.find("ris")
    assert found is not None and found.name == "ris"


def test_adding_without_an_amount_keeps_the_amount() -> None:
    pantry = Pantry([PantryItem("kartofler", 2, "kg")])
    pantry.add(PantryItem("kartofler"))
    assert pantry.items[0].amount == 2
    pantry = Pantry([PantryItem("løg", 1, "kg")])
    pantry.add(PantryItem("løg", 2, "stk"))
    assert pantry.items[0].amount == pytest.approx(1.3)


def test_pantry_text_with_commas_and_fractions() -> None:
    assert split_pantry_text("kartofler 2, æg 6") == ["kartofler 2", "æg 6"]
    assert split_pantry_text("2 kg kartofler,6 æg") == ["2 kg kartofler", "6 æg"]
    assert split_pantry_text("1,5 l mælk") == ["1,5 l mælk"]
    item = parse_pantry_text("1½ kg kartofler")
    assert (item.name, item.amount, item.unit) == ("kartofler", 1.5, "kg")


def test_numbers_from_the_ai() -> None:
    assert [_to_number(x) for x in ("1/2", "1½", "½", "1,5", "2-3")] == [0.5, 1.5, 0.5, 1.5, 2]
    assert _to_minutes("1 time 30 min") == 90
    assert _to_minutes("1½ time") == 90
    assert _to_minutes("45 min") == _to_minutes(45) == 45
    assert _parse_ingredient({"name": "oksekød", "amount": "500 g"}) == Ingredient(
        "oksekød", 500, "g"
    )
    assert _parse_ingredient("1/2 dl mælk") == Ingredient("mælk", 0.5, "dl")
    size = parse_package("1½ l")
    assert size is not None and size.amount == 1.5


@pytest.mark.parametrize(
    ("name", "aisle"),
    [
        ("rucola", "produce"),
        ("kødboller", "meat_fish"),
        ("hakkebøffer", "meat_fish"),
        ("hakket persille", "produce"),
        ("tun i vand", "pantry"),
        ("frosne kødboller", "frozen"),
    ],
)
def test_aisles(name: str, aisle: str) -> None:
    assert classify(name) == aisle


def test_chopped_parsley_is_not_minced_meat() -> None:
    assert not is_meat_tray("hakket persille")
    assert is_meat_tray("hakket oksekød") and is_meat_tray("hakket kød")
    assert fits(dish("Hamburger", ("oksebøf", 500, "g")), "hamburger")
    noodles = dish("Nudler", ("kylling", 400, "g"), ("fiskesauce", 2, "spsk"))
    assert not fits(noodles, "fisk")


def test_avoid_and_diet_catch_more_and_guess_less() -> None:
    assert avoided_in(dish("Ret", ("æggeblommer", 2, "stk")), ["æg"])
    assert avoided_in(dish("Ret", ("tunfisk", 200, "g")), ["tun"])
    assert avoided_in(dish("Ret", ("bacon", 200, "g")), ["svinekød"])
    assert not avoided_in(dish("Ret", ("muskatnød", 1, "tsk")), ["nødder"])
    assert violation(dish("Ret", ("lam", 400, "g")), ["vegetarian"])
    assert not violation(dish("Vegetariske frikadeller", ("linser", 400, "g")), ["vegetarian"])
    assert not violation(dish("Ret", ("bøftomater", 400, "g")), ["vegetarian"])


@pytest.mark.parametrize("name", ["oksefars", "kalvefars", "hakkebøffer", "svinefars"])
def test_minced_meat_is_always_75_degrees(name: str) -> None:
    assert [t.temp for t in core_temps(dish("Ret", (name, 500, "g")))] == ["75 °C"]


def test_a_meal_does_not_pay_for_the_rest_of_the_pack() -> None:
    item = ShoppingItem(
        "hakket oksekød", 0.5, "kg", "700 g hakket oksekød", price=70.0, bought_amount=0.7
    )
    cost, _ = price_meal(
        dish("Ret", ("hakket oksekød", 500, "g")), 4, ShoppingList([item]), PriceBook()
    )
    assert cost == 50.0


async def test_one_broken_price_does_not_block_the_queue() -> None:
    async def fetch(path: str):
        if "dårlig" in path or "%" in path:
            raise ProviderError("HTTP 400")
        return {"instore": {"price": 10}}

    async def sleep(_seconds: float) -> None:
        return None

    salling = Salling(fetch, sleep=sleep)
    salling.queue = {"dårlig|1": None, "111|1": None, "222|1": None}
    assert await salling.fill(lambda: MONDAY) == 2
    assert list(salling.queue) == ["dårlig|1"]


async def test_days_already_eaten_are_not_bought_again() -> None:
    dinners = [
        PlannedDinner(date(2026, 12, 21), dish("Mandag", ("pasta", 500, "g"))),
        PlannedDinner(date(2026, 12, 23), dish("Onsdag", ("ris", 300, "g"))),
    ]
    outcome = await refresh_menu(
        provider=FakeProvider(),
        location=HOME,
        persons=PEOPLE,
        pantry=Pantry(),
        settings=PlanSettings(),
        today=date(2026, 12, 23),
        current=dinners,
        done={date(2026, 12, 21)},
    )
    assert [i.name for i in outcome.shopping.items] == ["ris"]
    assert len(outcome.dinners) == 2


def test_steps_do_not_ask_for_what_is_there() -> None:
    steps = ["Vend kartoffel- og gulerødderne i olie.", "Smør rugbrødet med leverpostej."]
    assert missing_from_steps(steps, ["kartofler", "gulerødder", "rugbrød"]) == []
    assert missing_from_steps(["Smelt smør på panden."], ["rugbrød"]) == ["smør"]


def test_stock_does_not_give_a_core_temperature() -> None:
    rows = (("hakket oksekød", 500, "g"), ("oksebouillon", 2, "dl"))
    assert [t.key for t in core_temps(dish("Hakkebøffer", *rows))] == ["minced"]


def test_fresh_salmon_is_the_same_purchase() -> None:
    assert same_item("fersk laksefilet") == "laksefilet"
    assert same_item("frisk basilikum") == "frisk basilikum"
