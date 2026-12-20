from datetime import date, timedelta

import pytest

from engine.ai_output import Dish
from engine.history import History, RepeatRules
from engine.models import Verdict
from engine.planner import PlanRequest, assign_days, build_prompt, generate_dishes

from .fakes import FakeAI, dish_json

TODAY = date(2026, 12, 20)  # en søndag


def names(n: int) -> list[str]:
    return [f"Ret nummer {chr(65 + i) * 4}" for i in range(n)]  # tokens er forskellige


async def test_generates_requested_number():
    ai = FakeAI([dish_json(n) for n in names(10)])
    result = await generate_dishes(ai, PlanRequest(dinners=5), History(), RepeatRules(), TODAY)
    assert result.complete
    assert len(result.dishes) == 5
    assert result.attempts == 1


async def test_retries_until_enough():
    # Første svar giver kun to gyldige retter, og anden runde de næste.
    dishes = [dish_json(n) for n in names(6)]
    ai = FakeAI(dishes, per_call=2)
    result = await generate_dishes(ai, PlanRequest(dinners=4), History(), RepeatRules(), TODAY)
    assert result.complete
    assert result.attempts == 2
    assert len(ai.prompts) == 2
    assert "allerede valgt" in ai.prompts[1]


async def test_gives_up_after_max_attempts_but_returns_what_it_has():
    ai = FakeAI([dish_json(names(1)[0])], per_call=1)
    result = await generate_dishes(
        ai, PlanRequest(dinners=3), History(), RepeatRules(), TODAY, max_attempts=2
    )
    assert not result.complete
    assert len(result.dishes) == 1
    assert result.attempts == 2


async def test_blocked_dishes_are_rejected_and_sent_to_ai_as_avoid():
    history = History()
    history.record_served("Lasagne", TODAY - timedelta(days=7))
    history.record_served("Fiskefrikadeller", TODAY - timedelta(days=30))
    history.rate("Fiskefrikadeller", Verdict.DISLIKE, TODAY - timedelta(days=30))
    ai = FakeAI([dish_json("Lasagne"), dish_json("Fiskefrikadeller"), dish_json("Tacos")])
    result = await generate_dishes(
        ai, PlanRequest(dinners=1), history, RepeatRules(), TODAY, max_attempts=1
    )
    assert [d.name for d in result.dishes] == ["Tacos"]
    assert {name for name, _ in result.rejected} == {"Lasagne", "Fiskefrikadeller"}
    assert "Lasagne" in ai.prompts[0]
    assert "Fiskefrikadeller" in ai.prompts[0]


async def test_too_slow_dishes_are_rejected():
    ai = FakeAI([dish_json("Langsom", minutes=90), dish_json("Hurtig", minutes=15)])
    result = await generate_dishes(
        ai, PlanRequest(dinners=1, max_minutes=20), History(), RepeatRules(), TODAY, max_attempts=1
    )
    assert [d.name for d in result.dishes] == ["Hurtig"]
    assert "90 min" in result.rejected[0][1]


async def test_duplicates_within_plan_are_rejected():
    ai = FakeAI(
        [dish_json("Spaghetti bolognese"), dish_json("Bolognese med spaghetti"), dish_json("Wok")]
    )
    result = await generate_dishes(
        ai, PlanRequest(dinners=2), History(), RepeatRules(), TODAY, max_attempts=1
    )
    assert [d.name for d in result.dishes] == ["Spaghetti bolognese", "Wok"]


async def test_extra_avoid_from_previous_plan():
    ai = FakeAI([dish_json("Gammel ret"), dish_json("Ny ret")])
    result = await generate_dishes(
        ai,
        PlanRequest(dinners=1),
        History(),
        RepeatRules(),
        TODAY,
        max_attempts=1,
        extra_avoid=["Gammel ret"],
    )
    assert [d.name for d in result.dishes] == ["Ny ret"]


async def test_handles_fenced_answers():
    ai = FakeAI([dish_json("Omelet")], wrap="fenced")
    result = await generate_dishes(ai, PlanRequest(dinners=1), History(), RepeatRules(), TODAY)
    assert result.complete


def test_prompt_contains_requirements_but_no_personal_data():
    request = PlanRequest(
        dinners=5,
        max_minutes=30,
        adults=2,
        children_ages=(3, 7),
        use_first=("rødkål",),
        liked=("Tacos",),
        featured_offers=("Kartofler 3,00 kr/kg (Netto)",),
        wishes="ingen svampe",
    )
    prompt = build_prompt(request, 6, avoid=["Lasagne"], already=["Wok"])
    assert "30 minutter" in prompt
    assert "2 voksne og 2 børn i alderen 3, 7 år" in prompt
    assert "rødkål" in prompt
    assert "Kartofler 3,00 kr/kg (Netto)" in prompt
    assert "Lasagne" in prompt and "Wok" in prompt and "Tacos" in prompt
    assert "ingen svampe" in prompt
    assert "Svar KUN med gyldig JSON" in prompt
    assert "dansk" in prompt


def _dish(name: str, minutes: int) -> Dish:
    return Dish(name, minutes, "", (), ("trin",))


def test_assign_days_puts_longest_dishes_on_weekend():
    start = date(2026, 12, 21)  # mandag
    dishes = [
        _dish("A", 20),
        _dish("B", 60),
        _dish("C", 15),
        _dish("D", 25),
        _dish("E", 30),
        _dish("F", 25),
        _dish("G", 45),
    ]
    planned = assign_days(dishes, start)
    assert [p.day for p in planned] == [start + timedelta(days=i) for i in range(7)]
    weekend = {p.dish.name for p in planned if p.day.weekday() >= 5}
    assert weekend == {"B", "G"}
    assert sorted(p.dish.name for p in planned) == list("ABCDEFG")


def test_assign_days_without_weekend_keeps_order():
    start = date(2026, 12, 21)  # mandag
    dishes = [_dish("A", 20), _dish("B", 60), _dish("C", 15)]
    assert [p.dish.name for p in assign_days(dishes, start)] == ["A", "B", "C"]


@pytest.mark.parametrize(
    ("adults", "ages", "expected"),
    [
        (2, (), "2 voksne."),
        (1, (), "1 voksen."),
        (1, (4,), "1 voksen og 1 barn i alderen 4 år."),
        (2, (3, 7), "2 voksne og 2 børn i alderen 3, 7 år."),
        (0, (9,), "1 barn i alderen 9 år."),
    ],
)
def test_prompt_household_grammar(adults, ages, expected):
    prompt = build_prompt(PlanRequest(adults=adults, children_ages=ages), 3, avoid=[], already=[])
    assert f"husstand med {expected}" in prompt


def test_pantry_comes_before_the_offers_in_the_prompt():
    request = PlanRequest(
        dinners=3,
        use_first=("kartofler (2 kg)", "mælk (1 l, udløber 24.12)"),
        featured_offers=("Hakket oksekød 60,00 kr/kg (Netto)",),
    )
    prompt = build_prompt(request, 3, avoid=[], already=[])
    assert "VIGTIGT" in prompt and "skal bruges først" in prompt
    assert "kartofler (2 kg), mælk (1 l, udløber 24.12)" in prompt
    assert prompt.index("kartofler (2 kg)") < prompt.index("Hakket oksekød")
    english = build_prompt(
        PlanRequest(dinners=3, use_first=("potatoes (2 kg)",), language="en"),
        3,
        avoid=[],
        already=[],
    )
    assert "IMPORTANT" in english and "potatoes (2 kg)" in english
