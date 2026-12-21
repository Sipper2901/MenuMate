"""Version 0.8.0: kokken siger mange forskellige ting, og de skifter."""

import itertools
import random

from engine.chef import PHRASES, PhraseBag


def test_many_phrases_in_both_languages():
    for phases in PHRASES.values():
        assert len(phases["ai"]) >= 30 and len(phases["market"]) >= 15 and len(phases["shop"]) >= 8
        for options in phases.values():
            assert len(set(options)) == len(options)
            assert all(o.startswith("{chef} ") for o in options)
    assert {k: len(v) for k, v in PHRASES["da"].items()} == {
        k: len(v) for k, v in PHRASES["en"].items()
    }


def test_no_phrase_comes_again_before_all_have_been_shown():
    bag = PhraseBag(random.Random(1))
    count = len(PHRASES["da"]["ai"])
    first = [bag.next("ai", "Bent", "da") for _ in range(count)]
    assert len(set(first)) == count
    assert all(p.startswith("Bent ") for p in first)
    # Heller ikke to ens lige efter hinanden, når runden starter forfra
    second = bag.next("ai", "Bent", "da")
    assert second != first[-1]


def test_never_the_same_twice_in_a_row():
    bag = PhraseBag(random.Random(7))
    shown = [bag.next("shop", "Kokken", "en") for _ in range(200)]
    assert all(a != b for a, b in itertools.pairwise(shown))


# --- tid pr. dag ------------------------------------------------------------------

from datetime import date  # noqa: E402

from engine.ai_output import Dish  # noqa: E402
from engine.planner import (  # noqa: E402
    PlanRequest,
    assign_days,
    build_prompt,
    fit_to_days,
    time_limits,
    with_leftovers,
)
from engine.service import PlanSettings, _slow_notes  # noqa: E402

MONDAY = date(2026, 12, 21)


def quick(name: str, minutes: int) -> Dish:
    return Dish(name, minutes, "", (), ("Lav den",))


def test_same_time_every_day_by_default():
    settings = PlanSettings(max_minutes=30)
    assert {settings.limit_for(MONDAY.replace(day=21 + i)) for i in range(7)} == {30}
    weekend = PlanSettings(max_minutes=30, day_minutes=((5, 90), (6, 90)))
    assert weekend.limit_for(MONDAY) == 30 and weekend.limit_for(date(2026, 12, 26)) == 90


def test_quick_dishes_go_on_the_busy_days():
    settings = PlanSettings(max_minutes=20, day_minutes=((5, 90), (6, 90)))
    dishes = [quick("Langtidsstegt", 80), quick("Omelet", 15), quick("Pasta", 20)]
    dishes += [quick("Gryde", 70), quick("Salat", 10), quick("Wok", 20), quick("Suppe", 18)]
    planned = assign_days(dishes, MONDAY, (), settings.limit_for)
    by_day = {p.day.weekday(): p.dish for p in planned}
    assert {by_day[5].name, by_day[6].name} == {"Langtidsstegt", "Gryde"}
    assert all(p.dish.minutes <= settings.limit_for(p.day) for p in planned)
    assert _slow_notes(settings, planned) == []


def test_too_slow_is_noted():
    settings = PlanSettings(max_minutes=20)
    planned = assign_days([quick("Flæskesteg", 120)], MONDAY, (), settings.limit_for)
    assert "Flæskesteg" in _slow_notes(settings, planned)[0]


def test_big_dish_with_leftovers_respects_the_time():
    settings = PlanSettings(max_minutes=20, day_minutes=((5, 120),))
    days = [date(2026, 12, 21 + i) for i in range(7)]
    saturday = date(2026, 12, 26)
    dishes = [
        quick(n, m) for n, m in [("A", 15), ("B", 100), ("C", 20), ("D", 10), ("E", 20), ("F", 18)]
    ]
    planned = with_leftovers(dishes, days, saturday, settings.limit_for)
    sat = next(p for p in planned if p.day == saturday)
    assert sat.dish.name == "B"
    assert next(p for p in planned if p.day == date(2026, 12, 27)).leftovers_from == saturday


def test_the_ai_is_told_how_many_of_each():
    assert time_limits([20, 20, 90, 20]) == ((20, 3), (90, 1))
    request = PlanRequest(max_minutes=90, time_limits=((20, 5), (90, 2)))
    prompt = build_prompt(request, 7, avoid=[], already=[])
    assert "5 retter på højst 20 minutter" in prompt and "2 retter på højst 90" in prompt
    same = build_prompt(PlanRequest(max_minutes=30), 7, avoid=[], already=[])
    assert "højst tage 30 minutter" in same
    assert fit_to_days([], [MONDAY], lambda d: 30) == {}


# --- bruges gerne og krydring -----------------------------------------------------


def test_favorites_and_seasoning_in_the_prompt():
    request = PlanRequest(
        favorites=("kylling", "citron"), always=("hvidløg",), seasoning="bold", spice="mild"
    )
    prompt = build_prompt(request, 7, avoid=[], already=[])
    assert "kylling, citron" in prompt and "tit" in prompt
    assert "alle retter" in prompt and "hvidløg" in prompt
    assert "meget krydret" in prompt and "ikke om chili" in prompt
    plain = build_prompt(PlanRequest(), 7, avoid=[], already=[])
    assert "krydret og fuld af smag" not in plain and "Vi kan godt lide" not in plain
    en = build_prompt(PlanRequest(language="en", seasoning="light"), 3, avoid=[], already=[])
    assert "mild and simple" in en


def test_after_a_full_round_it_is_random_but_not_the_latest():
    bag = PhraseBag(random.Random(3))
    count = len(PHRASES["en"]["market"])
    [bag.next("market", "X", "en") for _ in range(count)]
    later = [bag.next("market", "X", "en") for _ in range(300)]
    assert len(set(later)) > count // 2  # mange forskellige
    for i in range(1, len(later)):
        assert later[i] not in later[max(0, i - PhraseBag.RECENT) : i]
