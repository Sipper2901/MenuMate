"""0.20.0: køkkenmaskiner, faste dage, det til hver uge, begrundelser og REMA-listen."""

from __future__ import annotations

import json
from datetime import date
from typing import ClassVar

import pytest

from engine.ai_output import Dish, Ingredient
from engine.geo import Location
from engine.history import History, Verdict
from engine.kitchen import kind_of, label, machines_for, missing_machine, parse_kitchen
from engine.lists import Row
from engine.models import Kind, Person, Sex
from engine.pantry import Pantry, PantryItem
from engine.receipt import receipt_prompt
from engine.rema_list import Line, changes, wanted
from engine.service import PlanSettings, make_plan, replace_dishes
from engine.shopping import ShoppingItem
from engine.themes import (
    can_check,
    clean_themes,
    fits,
    format_themes,
    format_weekly,
    parse_themes,
    parse_weekly,
)
from engine.why import reasons

from .fakes import StoreProvider, dish_json

MONDAY = date(2027, 1, 4)
HERE = Location("5000 Odense C", 55.396, 10.388)


def _row(name: str, amount: float = 500, unit: str = "g") -> dict:
    return {"name": name, "amount": amount, "unit": unit}


def _dish(name: str, *items: str, steps: tuple[str, ...] = ("Lav maden",)) -> Dish:
    return Dish(name, 30, "", tuple(Ingredient(i, 500, "g") for i in items), steps)


# --- køkkenmaskiner ---------------------------------------------------------------------------


def test_machines_are_known_by_type_or_model():
    assert parse_kitchen(None) == ("ovn", "komfur")
    assert parse_kitchen("Ovn, ovn\nOoni Koda 16") == ("Ovn", "Ooni Koda 16")
    assert parse_kitchen([]) == ()  # alt er slettet
    keys = {
        "Ooni Koda 16": "pizza",
        "pizzaovn": "pizza",
        "mikroovn": "micro",
        "ovn": "oven",
        "Bosch varmluftsovn": "oven",
        "gaskomfur": "hob",
        "Ninja Airfryer": "airfryer",
        "Weber gasgrill": "grill",
        "Instant Pot Duo": "pressure",
    }
    for text, key in keys.items():
        kind = kind_of(text)
        assert kind is not None and kind.key == key, text
    assert kind_of("Bimby TM6") is None
    assert label("Ooni Koda 16") == "Ooni Koda 16 (pizzaovn)" and label("pizzaovn") == "pizzaovn"


@pytest.mark.parametrize(
    ("step", "missing"),
    [
        ("Bag i ovnen ved 200 grader", None),
        ("Steg kyllingen i airfryeren i 18 minutter", "airfryer"),
        ("Bag i ovnen eller airfryeren", None),
        ("Bag pizzaen i pizzaovnen", "pizzaovn"),
        ("Gratinér under ovnens grill", None),
        ("Læg bøfferne på grillen", "grill"),
        ("Steg på en grillpande", None),
        ("Lun sovsen i mikroovnen", "mikroovn"),
        ("Blend suppen med en stavblender", None),
    ],
)
def test_dishes_that_need_a_missing_machine_are_found(step, missing):
    assert missing_machine(_dish("Ret", "kylling", steps=(step,)), ("ovn", "komfur")) == missing


def test_without_an_oven_no_oven_dishes():
    dish = _dish("Steg", "flæskesteg", steps=("Sæt stegen i ovnen",))
    assert missing_machine(dish, ("komfur",)) == "ovn"
    assert missing_machine(dish, ()) is None  # intet valgt: ingen kontrol


def test_the_card_shows_special_machines_only():
    dish = _dish("Pizza", "mel", steps=("Rør dejen på komfuret", "Bag i pizzaovnen"))
    assert machines_for(dish, ("ovn", "komfur", "Ooni Koda 16")) == ["Ooni Koda 16"]


# --- tekst om dage og uger --------------------------------------------------------------------


def test_free_text_for_days_and_weeks():
    text = "Fredag = pizza, tirsdag: noget med fisk\nsøndag=steg"
    assert parse_themes(None) == {} and parse_themes("pizza") == {} and parse_weekly(None) == {}
    assert parse_themes(text) == {1: "noget med fisk", 4: "pizza", 6: "steg"}
    assert parse_themes(format_themes(parse_themes(text))) == parse_themes(text)
    assert parse_themes(format_themes({4: "tacos"}, "en")) == {4: "tacos"}
    assert clean_themes({"4": " pizza ", "9": "x", "a": "y", "1": ""}) == {4: "pizza"}
    weekly = parse_weekly("kød = 3, 2 kylling\nfisk\nsuppe x1, is 0")
    assert weekly == {"kød": 3, "kylling": 2, "fisk": 1, "suppe": 1}
    assert parse_weekly(format_weekly(weekly)) == weekly


def test_the_code_checks_what_it_can():
    salmon, beef = _dish("Laks med ris", "laks"), _dish("Bøf", "oksekød")
    soup = _dish("Tomatsuppe", "tomater")
    chicken = _dish("Hønsekødssuppe", "kylling")
    assert fits(salmon, "fisk") and fits(salmon, "noget med fisk") and not fits(beef, "fisk")
    assert fits(beef, "kød") and fits(chicken, "kød") and not fits(salmon, "kød")
    assert fits(beef, "oksekød") and not fits(chicken, "oksekød")
    assert fits(soup, "vegetar") and not fits(beef, "kødfrit")
    assert fits(soup, "suppe") and fits(chicken, "supper") and not fits(beef, "pizza")
    assert fits(beef, "noget fra Napoli med ost") and not can_check("noget fra Napoli med ost")


# --- en hel menu ------------------------------------------------------------------------------


class Chef:
    """Svarer med retter, der passer til det, prompten kræver."""

    BY_THEME: ClassVar = {
        "pizza": [("Pizza Margherita", "ost"), ("Pizza med skinke", "skinke")],
        "fisk": [("Laks i fad", "laks"), ("Torsk med sennep", "torsk")],
        "suppe": [("Kyllingesuppe", "kylling"), ("Græskarsuppe", "græskar")],
    }
    REST: ClassVar = [
        ("Frikadeller", "hakket svinekød"),
        ("Chili con carne", "hakket oksekød"),
        ("Omelet", "æg"),
        ("Linsegryde", "linser"),
        ("Lammesteg", "lammekød"),
        ("Kalkunwok", "kalkun"),
        ("Bagte kartofler", "kartofler"),
    ]

    def __init__(self) -> None:
        self.prompts: list[str] = []

    async def __call__(self, prompt: str) -> str:
        self.prompts.append(prompt)
        must = prompt.partition("skal være eller passe til: ")[2].partition(".")[0]
        rows = self.BY_THEME.get(must, []) if must else self.REST
        return json.dumps({"dishes": [dish_json(n, 30, [_row(i)]) for n, i in rows]})


@pytest.fixture
def people():
    return [Person("a", "Ida", Sex.FEMALE, 35, MONDAY, Kind.ADULT)]


async def _plan(people, chef, pantry=None, history=None, previous=None, **settings):
    return await make_plan(
        ask=chef,
        provider=StoreProvider({"n1": {"laks": 90}}),
        location=HERE,
        persons=people,
        pantry=pantry or Pantry(),
        history=history or History(),
        settings=PlanSettings(**{"dinners": 5, **settings}),
        today=MONDAY,
        start=MONDAY,
        previous=previous,
    )


async def test_fixed_days_and_weekly_wishes(people):
    chef = Chef()
    out = await _plan(
        people, chef, themes=((4, "pizza"),), weekly=(("fisk", 1), ("suppe", 1), ("kylling", 1))
    )
    names = {p.day.weekday(): p.dish.name for p in out.dinners}
    assert len(names) == 5 and names[4] == "Pizza Margherita"
    assert "Laks i fad" in names.values()
    # Kyllingesuppen tæller både som suppe og kylling, så der spørges ikke om kylling
    assert "Kyllingesuppe" in names.values() and len(chef.prompts) == 4
    assert out.why["Pizza Margherita"][0] == "Fast dag: pizza"
    assert out.why["Laks i fad"][0] == "Hver uge: fisk"
    assert sorted(p.day for p in out.dinners) == [p.day for p in out.dinners]


async def test_a_dish_that_ignores_the_day_is_rejected_and_the_menu_is_still_full(people):
    out = await _plan(people, Chef(), themes=((0, "sushi"),))
    assert len(out.dinners) == 5
    assert any("«sushi»" in n for n in out.notes)
    assert not any(r[0].startswith("Fast dag") for r in out.why.values())


async def test_the_same_pizza_is_not_repeated_but_another_is(people):
    chef = Chef()
    first = await _plan(people, chef, themes=((4, "pizza"),))
    history = History()
    history.record_served("Pizza Margherita", date(2027, 1, 1))
    again = await _plan(
        people, chef, history=history, previous=first.dinners, themes=((4, "pizza"),)
    )
    assert "Pizza med skinke" in [p.dish.name for p in again.dinners]
    assert any("Lav en anden udgave end disse: Pizza Margherita" in p for p in chef.prompts)


async def test_vegetarians_are_not_given_fish(people):
    chef = Chef()
    await _plan(people, chef, dinners=2, diets=("vegetarian",), weekly=(("fisk", 1), ("kød", 2)))
    assert not any("passe til: " in p for p in chef.prompts)


async def test_leftovers_never_take_a_fixed_day(people):
    out = await _plan(people, Chef(), themes=((1, "pizza"), (3, "fisk")), leftovers="0")
    names = {p.day.weekday(): p for p in out.dinners}
    assert names[1].dish.name.startswith("Pizza") and names[3].dish.name == "Laks i fad"
    assert not names[1].is_leftovers and not names[3].is_leftovers


async def test_swapping_keeps_the_fixed_day_unless_you_wish(people):
    chef = Chef()
    out = await _plan(people, chef, themes=((4, "pizza"),), weekly=(("fisk", 1),))
    fish = next(p.day for p in out.dinners if p.dish.name == "Laks i fad")

    async def swap(day, wishes=""):
        return await replace_dishes(
            ask=chef,
            provider=StoreProvider({"n1": {}}),
            location=HERE,
            persons=people,
            pantry=Pantry(),
            history=History(),
            settings=PlanSettings(themes=((4, "pizza"),), weekly=(("fisk", 1),)),
            today=MONDAY,
            current=out.dinners,
            days=[day],
            wishes=wishes,
        )

    friday = out.dinners[4].day
    assert (await swap(friday)).dinners[4].dish.name == "Pizza med skinke"
    assert not (await swap(friday, "noget hurtigt")).dinners[4].dish.name.startswith("Pizza")
    new = await swap(fish)
    assert next(p.dish.name for p in new.dinners if p.day == fish) == "Torsk med sennep"
    assert new.why == {"Torsk med sennep": ["Hver uge: fisk"]}


async def test_kitchen_and_reasons(people):
    chef = Chef()
    history = History()
    history.record_served("Omelet", date(2026, 1, 1))
    history.rate("Omelet", Verdict.HIT, date(2026, 1, 1))
    pantry = Pantry([PantryItem("linser", 500, "g", expires=date(2027, 1, 9))])
    out = await _plan(people, chef, pantry=pantry, history=history, kitchen=("ovn", "Ooni Koda 16"))
    assert "Vores køkken har: ovn, Ooni Koda 16 (pizzaovn)" in chef.prompts[0]
    assert "udnytter: Ooni Koda 16 (pizzaovn)" in chef.prompts[0]
    assert out.why["Omelet"] == ["I har givet den et hit"]
    assert out.why["Linsegryde"][0].startswith("Bruger fra lageret: linser (")
    assert out.why["Frikadeller"] == ["Kokkens eget valg"]


# --- REMA-listen ------------------------------------------------------------------------------


def _item(name: str, **kw) -> ShoppingItem:
    return ShoppingItem(name, 1000, "g", f"1 kg {name}", **kw)


def _rows() -> list[Row]:
    rema = {"store": "REMA 1000", "business_id": "r"}
    return [
        Row("a", "a", "REMA 1000", "", _item("ris", offer_id="rema-77", packages=2, **rema)),
        Row("b", "b", "REMA 1000", "", _item("kartofler", offer_id="rema-78", **rema)),
        Row("c", "c", "Netto", "", _item("laks", store="Netto", offer_id="n")),
        Row("d", "toiletpapir", "", ""),
        Row("e", "e", "REMA 1000", "", _item("salt", covered_by_pantry=True, **rema)),
        Row("f", "kaffe", "REMA 1000", ""),
    ]


def test_only_open_rema_items_are_sent():
    lines = wanted(_rows(), {"f"})
    # Løsvægt uden antal sendes som tekst, så mængden kan læses
    assert lines == [Line("ris", 2, 77), Line("1 kg kartofler"), Line("toiletpapir")]
    assert "1 kg laks" in [x.name for x in wanted(_rows(), {"f"}, everything=True)]


def test_nothing_is_doubled_and_bought_items_stay_bought():
    lines = [Line("ris", 2, 77), Line("kaffe"), Line("mælk", 1, 5), Line("smør", 1, 6)]
    present = [
        {"id": 1, "store_item_id": 77, "amount": "1", "bought": False},
        {"id": 2, "store_item_id": None, "name": "Kaffe", "amount": "1", "bought": False},
        {"id": 3, "store_item_id": 5, "amount": "1", "bought": True},
        {"id": 4, "store_item_id": 6, "amount": "1", "bought": True},
    ]
    found = changes(lines, present, sent=["5"])
    # Mælken er sendt og købt i denne menu; smørret er købt i en tidligere uge
    assert [(c.line.name, c.item_id) for c in found] == [("ris", 1), ("smør", 4)]


def test_several_pictures_are_one_receipt():
    assert "3 billeder" in receipt_prompt("da", 3) and "billeder" not in receipt_prompt("da")


def test_what_is_at_home_is_not_also_a_reason_as_an_offer():
    why = reasons(
        _dish("Suppe", "kartofler", "løg"),
        pantry=Pantry([PantryItem("kartofler", 1, "kg")]),
        history=History(),
        today=MONDAY,
        on_offer=["kartofler", "løg"],
    )
    assert why == ["Bruger fra lageret: kartofler", "På tilbud: løg"]
