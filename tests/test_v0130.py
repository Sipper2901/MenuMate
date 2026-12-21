"""0.13.0: travle dage, lært smag og kvitteringer (ren Python)."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest

from engine.busy import busy_days
from engine.history import History
from engine.models import Verdict
from engine.receipt import ReceiptLine, match_lines, parse_receipt
from engine.service import PlanSettings
from engine.taste import ingredient_key, learned_dislikes

TZ = timezone(timedelta(hours=1))
DAY = date(2026, 12, 22)


def window(day: date) -> tuple[datetime, datetime]:
    return (
        datetime.combine(day, datetime.min.time(), tzinfo=TZ) + timedelta(hours=16),
        datetime.combine(day, datetime.min.time(), tzinfo=TZ) + timedelta(hours=20),
    )


# --- travle dage -------------------------------------------------------------------------


def test_events_around_dinner_make_a_day_busy():
    response = {
        "calendar.a": {
            "events": [
                {"start": "2026-12-22T17:00:00+01:00", "end": "2026-12-22T18:00:00+01:00",
                 "summary": "Fodbold"},
                {"start": "2026-12-23T09:00:00+01:00", "end": "2026-12-23T10:00:00+01:00",
                 "summary": "Tandlæge"},
                {"start": "2026-12-24", "end": "2026-12-25", "summary": "Juleaften"},
            ]
        },
        "calendar.b": {"events": [{"start": "2026-12-26T19:30:00", "summary": "Biograf"}]},
        "calendar.c": None,
    }  # fmt: skip
    assert busy_days(response, window) == {"2026-12-22": "Fodbold", "2026-12-26": "Biograf"}


def test_an_event_over_several_days_counts_on_each():
    response = {
        "c": {
            "events": [{"start": "2026-12-22T15:00:00+01:00", "end": "2026-12-24T12:00:00+01:00"}]
        }
    }
    assert list(busy_days(response, window)) == ["2026-12-22", "2026-12-23"]


def test_busy_dates_shorten_the_time_limit():
    settings = PlanSettings(max_minutes=45, day_minutes=((5, 90),), date_minutes=((DAY, 20),))
    assert settings.limit_for(DAY) == 20
    assert settings.limit_for(DAY + timedelta(days=1)) == 45
    saturday = date(2026, 12, 26)
    assert settings.limit_for(saturday) == 90
    assert PlanSettings(max_minutes=10, date_minutes=((DAY, 20),)).limit_for(DAY) == 10


# --- lært smag -----------------------------------------------------------------------------


def test_ingredient_key_drops_the_amount():
    assert ingredient_key("500 g hakket oksekød") == ingredient_key("hakket oksekød")
    assert ingredient_key("2 stk aubergine") == ingredient_key("aubergine")


def make_history(*rows):
    history = History()
    for dish, verdict, who, days in rows:
        history.rate(dish, verdict, DAY, disliked_by=who, served_on=DAY - timedelta(days=days))
    return history


RECIPES = {
    "Svampetoast": ["200 g champignon", "brød"],
    "Svamperisotto": ["ris", "300 g champignon", "parmesan"],
    "Kyllingegryde": ["kylling", "champignon"],
    "Laks i ovn": ["laks", "citron"],
    "Laksefrikadeller": ["laks", "dild"],
}


def test_an_item_in_two_disliked_dishes_is_learned():
    history = make_history(
        ("Svampetoast", Verdict.DISLIKE, ("p2",), 7),
        ("Svamperisotto", Verdict.DISLIKE, ("p2",), 14),
    )
    learned = learned_dislikes(history, RECIPES, ["p1", "p2"])
    assert [(x.item, x.people) for x in learned] == [("champignon", ("p2",))]
    assert set(learned[0].dishes) == {"Svampetoast", "Svamperisotto"}


def test_one_dish_is_not_enough_and_a_hit_clears_it():
    once = make_history(("Svampetoast", Verdict.DISLIKE, (), 7))
    assert learned_dislikes(once, RECIPES, ["p1"]) == []
    cleared = make_history(
        ("Svampetoast", Verdict.DISLIKE, (), 7),
        ("Svamperisotto", Verdict.DISLIKE, (), 14),
        ("Kyllingegryde", Verdict.HIT, (), 21),
    )
    assert learned_dislikes(cleared, RECIPES, ["p1"]) == []


def test_the_whole_household_and_avoid_list():
    history = make_history(
        ("Laks i ovn", Verdict.DISLIKE, (), 7),
        ("Laksefrikadeller", Verdict.DISLIKE, ("p1", "p2"), 14),
    )
    learned = learned_dislikes(history, RECIPES, ["p1", "p2"])
    assert [(x.item, x.people) for x in learned] == [("laks", ())]
    assert learned_dislikes(history, RECIPES, ["p1", "p2"], avoid=["laks"]) == []


# --- kvitteringer --------------------------------------------------------------------------


def test_parse_receipt_reads_danish_numbers_and_dates():
    receipt = parse_receipt(
        'Her er den: {"store": "REMA 1000", "date": "21.12.2026", "total": "1.234,50",'
        ' "items": [{"text": "MÆLK", "price": "12,95"}, {"text": "", "price": 3},'
        ' {"text": "BRØD", "price": null}]}'
    )
    assert receipt.total == pytest.approx(1234.5)
    assert receipt.day == date(2026, 12, 21)
    assert receipt.store == "REMA 1000"
    assert receipt.lines == [ReceiptLine("MÆLK", 12.95)]


def test_parse_receipt_without_total_adds_the_lines_or_fails():
    receipt = parse_receipt('{"items": [{"text": "A", "price": 2}, {"text": "B", "price": 3}]}')
    assert receipt.total == 5
    with pytest.raises(ValueError):
        parse_receipt('{"store": "Netto"}')
    with pytest.raises(ValueError):
        parse_receipt("ingen json")


def test_receipt_lines_match_items_only_when_sure():
    lines = [
        ReceiptLine("HK OKSEKØD 8-12%", 45.0),
        ReceiptLine("KARTOF 2KG", 18.0),
        ReceiptLine("LETMÆLK", 11.0),
        ReceiptLine("SØDMÆLK", 13.0),
    ]
    items = [
        ("a", "hakket oksekød"),
        ("b", "kartofler"),
        ("c", "mælk"),  # passer lige godt til to linjer: ingen pris
        ("d", "piskefløde"),
    ]
    found = match_lines(items, lines)
    assert {k: v.price for k, v in found.items()} == {"a": 45.0, "b": 18.0}
