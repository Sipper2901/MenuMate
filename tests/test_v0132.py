"""0.13.2: rene varenavne, bouillon, kold mad, varer i fremgangsmåden, dage uden mad, bakker."""

from __future__ import annotations

from datetime import date

import pytest

from engine.ai_output import Dish, Ingredient, tidy_name
from engine.cold import is_cold
from engine.history import History, RepeatRules
from engine.ingredients import is_staple
from engine.packs import format_packs, pack_plan, parse_packs
from engine.planner import PlanRequest, assign_days, build_prompt, generate_dishes, parse_skip_dates
from engine.title_check import missing_from_steps

from .fakes import FakeAI, dish_json

TODAY = date(2026, 12, 21)


def test_offer_names_become_plain_item_names():
    assert tidy_name("KYLLINGEBRYSTFILET") == "kyllingebrystfilet"
    assert tidy_name("PARBOILED RIS") == "parboiled ris"
    assert tidy_name("COMBINO Pasta i bronzeform") == "pasta"
    assert tidy_name("Arla Lærkevang SKYR") == "skyr"
    assert tidy_name("Løg") == "løg"
    assert tidy_name("fersk laksefilet") == "fersk laksefilet"


def test_compound_bouillon_is_a_staple_but_coconut_milk_is_not():
    assert is_staple("oksebouillon") and is_staple("hønsebouillon")
    assert not is_staple("kokosmælk")
    assert not is_staple("oksebouillon", staples=("salt",))


def _dish(name: str, steps: tuple[str, ...]) -> Dish:
    return Dish(name, 20, "", (Ingredient("rugbrød", 4, "stk"),), steps)


def test_cold_dishes_have_no_heat_in_the_steps():
    assert is_cold(_dish("Rugbrød med pålæg", ("Smør rugbrødet", "Læg pålæg på")))
    assert not is_cold(_dish("Leverpostej med bacon", ("Steg baconen", "Lun leverpostejen")))
    assert not is_cold(_dish("Laks", ("Bag laksen i ovnen",)))


def _cold_json(name: str) -> dict:
    return dish_json(name, 15, steps=["Smør brødet", "Læg pålæg på", "Server"])


async def test_at_most_the_chosen_number_of_cold_dishes():
    dishes = [_cold_json(f"Smørrebrød {n}") for n in ("med æg", "med sild", "med ost")]
    dishes += [dish_json(f"Varm ret {n}") for n in ("med kylling", "med laks", "med okse")]
    ai = FakeAI(dishes)
    result = await generate_dishes(
        ai, PlanRequest(dinners=4, max_cold=1), History(), RepeatRules(), TODAY
    )
    assert sum(1 for d in result.dishes if is_cold(d)) == 1
    assert "Højst 1 af retterne må være kold mad" in ai.prompts[0]
    none = build_prompt(PlanRequest(max_cold=0), 3, avoid=[], already=[])
    assert "Alle retter skal være varm aftensmad" in none


def test_items_in_the_method_but_not_in_the_ingredients():
    steps = ["Damp broccolien", "Server med ris og en grøn salat", "Krydr med paprika og salt"]
    assert missing_from_steps(steps, ["kyllingebrystfilet", "parboiled ris", "broccoli"]) == [
        "salat"
    ]
    assert missing_from_steps(["Steg laksen", "Kog kartoflerne"], ["laksefilet", "kartofler"]) == []


def test_skip_dates_every_year_or_once():
    found = parse_skip_dates("24.12, 31.12; 2027-01-05 1.1.2026 32.13 x", TODAY)
    assert found == (date(2026, 12, 24), date(2026, 12, 31), date(2027, 1, 5))
    assert parse_skip_dates("", TODAY) == ()
    assert parse_skip_dates("24.12", date(2026, 12, 25)) == ()  # næste juleaften er for langt væk


def test_assign_days_uses_the_given_days():
    days = [date(2026, 12, 21), date(2026, 12, 23)]
    dishes = [Dish(f"Ret {i}", 30, "", (), ("x",)) for i in range(3)]
    planned = assign_days(dishes, days[0], days=days)
    assert [p.day for p in planned] == days


def test_meat_tray_sizes_can_be_changed():
    assert parse_packs("500, 1000") == (0.5, 1.0)
    assert parse_packs("400g 600 g") == (0.4, 0.6)
    assert parse_packs("") == (0.45, 0.7, 0.8)
    assert parse_packs("hej") == (0.45, 0.7, 0.8)
    assert format_packs((0.45, 0.7)) == "450, 700"
    assert pack_plan("hakket oksekød", 0.6, "kg", (0.5, 1.0)).packs == (1.0,)
    assert pack_plan("hakket oksekød", 0.9, "kg", (0.5,)).total == pytest.approx(1.0)
