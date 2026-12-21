"""0.12.0: egne opskrifter og betalte priser i motoren."""

import random
from datetime import date

from engine.ai_output import Dish
from engine.history import History, RepeatRules
from engine.pricebook import PriceBook
from engine.recipes import make_recipe, parse_ingredients, parse_steps, pick_own, recipe_from_dict

TODAY = date(2026, 12, 21)


def test_ingredient_text_is_read() -> None:
    found = parse_ingredients("500 g hakket svinekød\n2 løg, 1 dl fløde\nsalt")
    assert [(i.name, i.amount, i.unit) for i in found] == [
        ("hakket svinekød", 500, "g"),
        ("løg", 2, "stk"),
        ("fløde", 1, "dl"),
        ("salt", 1, "stk"),
    ]
    assert parse_steps("1. Rør\n2) Steg\n- Server\n\n") == ["Rør", "Steg", "Server"]


def test_recipe_survives_saving() -> None:
    recipe = make_recipe("Frikadeller", 40, "500 g hakket svinekød\n1 løg", "Rør\nSteg")
    again = recipe_from_dict(recipe.to_dict())
    assert again == recipe and again.own


def _recipe(name: str, minutes: int = 30) -> Dish:
    return make_recipe(name, minutes, "800 g kartofler\n2 løg")


def test_pick_own_respects_time_history_and_avoid() -> None:
    history = History()
    history.record_served("Nylig ret", TODAY)
    recipes = [
        _recipe("Nylig ret"),
        _recipe("For lang", 90),
        _recipe("Med svampe"),
        _recipe("God ret"),
    ]
    recipes[2] = make_recipe("Med svampe", 30, "300 g champignon svampe\n1 løg")
    chosen = pick_own(
        recipes,
        3,
        history=history,
        rules=RepeatRules(),
        today=TODAY,
        max_minutes=45,
        avoid=("svampe",),
        rng=random.Random(1),
    )
    assert [d.name for d in chosen] == ["God ret"]


def test_paid_price_is_used_before_shop_prices() -> None:
    book = PriceBook(today=TODAY)
    assert book.learn_paid("kartofler", 2, "kg", 20.0, TODAY)
    assert book.remembered("kartofler") == (10.0, "kg")
    assert book.estimate("kartofler", 1, "kg").source == "memory"
    assert book.estimate("kartofler", 1, "kg").price == 10.0
    # gram regnes om
    assert book.learn_paid("hakket oksekød", 500, "g", 45.0, TODAY)
    assert book.remembered("hakket oksekød") == (90.0, "kg")
    again = PriceBook.from_dict(book.to_dict())
    assert again.seen["kartofler"].paid == 10.0
    assert not book.learn_paid("salt", None, None, 5.0, TODAY)
