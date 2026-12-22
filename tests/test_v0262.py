"""0.26.2: fejl fundet i en rigtig samtale med en lokal model."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import date

from engine.ai_output import Dish, Ingredient, parse_dishes
from engine.doneness import safe_temps
from engine.history import History, RepeatRules
from engine.models import Offer, PricedOffer
from engine.offerbook import FeaturedOffer, worth_mentioning
from engine.planner import PlanRequest, build_prompt, generate_dishes
from engine.steps import scaled_steps

from .fakes import FakeAI, dish_json

TODAY = date(2026, 12, 22)


def featured(query, name, price, store, source="publication", unit="kg") -> FeaturedOffer:
    offer = Offer(
        id=f"{store}-{name}",
        name=name,
        description="",
        business_id=store,
        business_name=store,
        price=price,
        app_price=None,
        unit_price=price,
        base_unit="kilogram",
        valid_from=None,
        valid_until=None,
        source=source,
    )
    return FeaturedOffer(query, PricedOffer(offer, price, price, unit, "tekst", 1.0, False, False))


def test_misspelled_spoon_does_not_drop_the_item():
    raw = {
        "name": "Æg med leverpostej på rugbrød",
        "minutes": 15,
        "ingredients": [
            {"name": "æg", "amount": 4, "unit": "stk"},
            {"name": "leverpostej", "amount": 200, "unit": "g"},
            {"name": "rugbrød", "amount": 4, "unit": "stk"},
            {"name": "olie", "amount": 1, "unit": "spbs"},
        ],
        "steps": ["Varm panden, 5 af 9, med 1 spbs olie"],
    }
    dish = parse_dishes(json.dumps({"dishes": [raw]}), max_minutes=45).dishes[0]
    assert (dish.ingredients[-1].name, dish.ingredients[-1].unit) == ("olie", "spsk")
    assert dish.steps == ("Varm panden, 5 af 9, med 1 spsk olie",)


def test_steps_follow_the_household():
    dish = Dish(
        "Æg",
        15,
        "",
        (
            Ingredient("æg", 4, "stk"),
            Ingredient("leverpostej", 200, "g"),
            Ingredient("rugbrød", 4, "stk"),
            Ingredient("olie", 1, "spsk"),
            Ingredient("kartofler", 800, "g"),
        ),
        (
            "Pisk 4 æg i skålen",
            "Varm panden på middel varme, 5 af 9, med 1 spsk olie",
            "Steg 200 g leverpostej i 3 min ved 200 °C",
            "Kog 800 g kartofler i 1 l vand i en 3 l gryde med kartofler",
            "Form 12 boller, og server på 4 stk rugbrød",
        ),
    )
    assert scaled_steps(dish, 0.52) == [
        "Pisk 2 æg i skålen",
        "Varm panden på middel varme, 5 af 9, med ½ spsk olie",
        "Steg 100 g leverpostej i 3 min ved 200 °C",
        "Kog 420 g kartofler i 5 dl vand i en 3 l gryde med kartofler",
        "Form 12 boller, og server på 2 stk rugbrød",
    ]
    assert scaled_steps(dish, 1.0) == list(dish.steps)


def test_minced_meat_and_poultry_reach_75():
    step = ("Steg i 8 min til kernetemperatur er 70 °C",)
    minced = Dish("Boller", 30, "", (Ingredient("hakket oksekød", 400, "g"),), step)
    assert safe_temps(minced).steps == ("Steg i 8 min til kernetemperatur er 75 °C",)
    salmon = replace(minced, ingredients=(Ingredient("laksefilet", 400, "g"),))
    assert safe_temps(salmon) is salmon


def test_normal_price_is_not_called_an_offer():
    prompt = build_prompt(
        PlanRequest(
            featured_offers=("Løg 6,00 kr/kg (REMA 1000)",),
            regular_prices=("Broccoli 15,00 kr/stk (REMA 1000)",),
            staples=("karry", "olie"),
            prefer_offers=True,
            max_minutes=45,
        ),
        3,
        avoid=[],
        already=[],
    )
    offers, regular = prompt.split("Disse varer er IKKE på tilbud")
    assert "Løg 6,00" in offers and "Broccoli" not in offers
    assert "Broccoli 15,00" in regular and "karry, olie" in regular
    assert "højst 45" in prompt.splitlines()[-1]


def test_dear_duplicates_and_things_at_home_are_left_out():
    rows = [
        featured("kartofler", "Alexandra", 17.14, "365"),
        featured("kartofler", "Kartofler", 3.5, "REMA"),
        featured("kyllingebryst", "Rose", 75.0, "365"),
        featured("kyllingebryst", "Filet", 84.33, "REMA", "business_product"),
        featured("æg", "Skrabeæg", 1.5, "REMA", unit="stk"),
    ]
    kept = worth_mentioning(rows, ("Æg", "Rugbrød"))
    assert [f.priced.offer.name for f in kept] == ["Kartofler", "Rose", "Filet"]
    assert [f.on_offer for f in kept] == [True, True, False]


async def test_saving_pool_asks_once_and_lists_each_recent_dish_once():
    """Ét kald tog 35 minutter: der må ikke bedes om ekstra eller spørges igen for én ret."""
    ai = FakeAI([dish_json("Laks"), dish_json("Laks"), dish_json("Kylling i karry")])
    result = await generate_dishes(
        ai,
        PlanRequest(dinners=3, stock=("æg",)),
        History(),
        RepeatRules(),
        TODAY,
        recent=["Pasta med kylling", "Pasta med kylling"],
        batch_size=4,
        enough=2,
    )
    assert len(ai.prompts) == 1 and result.complete and len(result.dishes) == 2
    assert "Foreslå 3 " in ai.prompts[0]
    assert ai.prompts[0].count("Pasta med kylling") == 1
