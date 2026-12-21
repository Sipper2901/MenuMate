import json
from datetime import date

from engine.ai_output import Ingredient, parse_dishes
from engine.diet import Diet, violation
from engine.geo import Location
from engine.history import History
from engine.ingredients import format_amount
from engine.pantry import Pantry
from engine.service import PlanSettings, make_plan

from .fakes import FakeAI, FakeProvider

TODAY = date(2026, 12, 20)
HOME = Location(latitude=55.3959, longitude=10.3883)


def english_dish(name="Potato soup", **kw):
    return {
        "name": name,
        "minutes": 25,
        "description": "Warm and filling.",
        "ingredients": kw.get(
            "ingredients",
            [
                {"name": "potatoes", "name_da": "kartofler", "amount": 800, "unit": "g"},
                {"name": "onions", "name_da": "løg", "amount": 2, "unit": "pcs"},
            ],
        ),
        "steps": ["Peel the potatoes.", "Boil them for 20 minutes.", "Serve."],
    }


def parse(dishes, **kw):
    return parse_dishes(json.dumps({"dishes": dishes}), max_minutes=45, language="en", **kw)


def test_english_ingredients_keep_the_danish_name_for_matching():
    result = parse([english_dish()])
    assert not result.rejected
    ingredient = result.dishes[0].ingredients[0]
    assert ingredient.name == "potatoes"
    assert ingredient.match_name == "kartofler"
    # Uden et dansk navn bruges det viste navn
    assert Ingredient("kartofler", 1, "kg").match_name == "kartofler"
    again = Ingredient.from_dict(ingredient.to_dict())
    assert again.match_name == "kartofler"


def test_english_dish_without_danish_names_is_rejected_with_a_reason():
    bad = english_dish(ingredients=[{"name": "potatoes", "amount": 800, "unit": "g"}])
    result = parse([bad])
    assert not result.dishes
    assert result.rejected and "name_da" in result.rejected[0][1]


def test_english_units_are_understood_and_shown_in_english():
    result = parse([english_dish()])
    onions = result.dishes[0].ingredients[1]
    assert onions.unit == "pcs"
    assert format_amount(2, "stk", "en") == "2 pcs"
    assert format_amount(1.5, "kg", "en") == "1.5 kg"
    assert format_amount(1.5, "kg", "da") == "1,5 kg"


def test_diet_checks_work_on_english_names_too():
    meat = parse([english_dish("Beef stew", ingredients=[
        {"name": "minced beef", "name_da": "hakket oksekød", "amount": 500, "unit": "g"}])]
    ).dishes[0]  # fmt: skip
    assert violation(meat, {Diet.VEGETARIAN}, "en")
    assert violation(meat, {Diet.VEGAN}, "en")
    ham = parse([english_dish("Ham sandwich", ingredients=[
        {"name": "ham", "name_da": "skinke", "amount": 200, "unit": "g"}])]
    ).dishes[0]  # fmt: skip
    assert violation(ham, {Diet.NO_PORK}, "en")
    soup = parse([english_dish()]).dishes[0]
    assert violation(soup, {Diet.VEGETARIAN, Diet.VEGAN, Diet.NO_PORK}, "en") is None


async def test_a_whole_english_menu_has_english_text_and_still_finds_offers(family):
    ai = FakeAI([english_dish("Potato soup"), english_dish("Onion stew")])
    outcome = await make_plan(
        ask=ai,
        provider=FakeProvider(),
        location=HOME,
        persons=family,
        pantry=Pantry(),
        history=History(),
        settings=PlanSettings(dinners=2, radius_km=2, language="en"),
        today=TODAY,
    )
    prompt = ai.prompts[0]
    assert "Always answer in English" in prompt and "name_da" in prompt
    assert "Svar KUN" not in prompt
    assert [d.dish.name for d in outcome.dinners] == ["Potato soup", "Onion stew"]
    items = {i.name: i for i in outcome.shopping.items}
    # Tilbud findes på det danske navn, og listen viser begge navne
    assert items["kartofler"].offer_id is not None
    assert "potatoes" in items["kartofler"].display and "kartofler" in items["kartofler"].display
    assert "pcs" in items["løg"].display or "onions" in items["løg"].display
    # Tilbudsmærkerne følger med, også når navnene er engelske
    cost = outcome.dish_costs["Potato soup"]
    assert cost.status_of("kartofler")[0] == "offer"
