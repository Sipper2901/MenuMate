"""0.42.0: «Har I stadig det?» og perioder uden aftensmad (reglerne)."""

from datetime import date, timedelta

import pytest

from engine.aisles import classify
from engine.pantry import PantryItem, parse_pantry_text
from engine.planner import bad_skip_dates, parse_skip_dates
from engine.stockcheck import DEFAULT_DAYS, StockChecks, group, valid_days

TODAY = date(2026, 12, 27)


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("hakket oksekød", "meat_fish"),
        ("rugbrød", "bakery"),
        ("agurk", "produce"),
        ("mælk", "dairy"),
        ("2 kg kartofler", "sturdy"),
        ("rødløg", "sturdy"),
        ("6 æg", "sturdy"),
        ("4 æbler", "sturdy"),
        ("pasta", "pantry"),
        ("toiletpapir", "pantry"),
        ("noget mærkeligt", "pantry"),
        ("laks på frost", "frozen"),
        ("frosne ærter", "frozen"),
    ],
)
def test_the_time_depends_on_the_item(text, kind):
    assert group(parse_pantry_text(text)) == kind


def test_apples_are_not_nappies():
    assert classify("æbler") == classify("røde æbler") == "produce"
    assert classify("bleer") == "household"


def _names(checks, items, day, days=DEFAULT_DAYS, dated=True):
    return [i.name for i in checks.due(items, days, day, dated=dated)]


def test_items_are_asked_about_when_their_time_has_passed():
    checks = StockChecks()
    items = [parse_pantry_text(x) for x in ("500 g oksekød", "1 l mælk", "pasta")]
    checks.sync(items, TODAY)
    assert _names(checks, items, TODAY + timedelta(days=2)) == []
    assert _names(checks, items, TODAY + timedelta(days=3)) == ["oksekød"]
    assert _names(checks, items, TODAY + timedelta(days=10)) == ["oksekød", "mælk"]
    checks.confirm("oksekød", TODAY + timedelta(days=3))
    checks.later("mælk", TODAY + timedelta(days=10))
    assert _names(checks, items, TODAY + timedelta(days=5)) == []
    assert _names(checks, items, TODAY + timedelta(days=17)) == ["oksekød", "mælk"]
    off = {**DEFAULT_DAYS, "dairy": 0}
    assert _names(checks, items, TODAY + timedelta(days=17), off) == ["oksekød"]


def test_more_of_an_item_starts_over_but_less_does_not():
    checks = StockChecks()
    checks.sync([PantryItem("mælk", 1, "l")], TODAY - timedelta(days=9))
    checks.sync([PantryItem("mælk", 500, "ml")], TODAY)
    assert checks.checks["mælk"].since == TODAY - timedelta(days=9)
    checks.sync([PantryItem("mælk", 2, "l")], TODAY)
    assert checks.checks["mælk"].since == TODAY
    checks.sync([], TODAY)
    assert checks.checks == {}


def test_moving_to_the_freezer_starts_over():
    checks = StockChecks()
    checks.sync([PantryItem("kylling", 1, "kg")], TODAY - timedelta(days=9))
    frozen = PantryItem("kylling", 1, "kg", frozen=True)
    checks.sync([frozen], TODAY)
    assert checks.due_on(frozen, DEFAULT_DAYS, dated=True) == TODAY + timedelta(days=90)


def test_your_own_date_wins_also_over_a_best_before_date():
    checks = StockChecks()
    item = PantryItem("ost", expires=TODAY + timedelta(days=60))
    checks.sync([item], TODAY)
    assert checks.due_on(item, DEFAULT_DAYS, dated=True) is None
    assert checks.due_on(item, DEFAULT_DAYS, dated=False) == TODAY + timedelta(days=21)
    checks.set_date("ost", TODAY + timedelta(days=2))
    assert checks.due_on(item, {}, dated=True) == TODAY + timedelta(days=2)
    again = StockChecks()
    again.load(checks.to_dict())
    assert again.checks == checks.checks
    again.load({"x": {"since": "vrøvl"}, "y": None})
    assert again.checks == {}


def test_the_times_are_checked():
    assert valid_days({"dairy": "14", "pantry": "x", "bakery": -4, "andet": 3}) == {
        **DEFAULT_DAYS,
        "dairy": 14,
        "bakery": 0,
    }
    assert valid_days(None) == DEFAULT_DAYS


@pytest.mark.parametrize(
    ("text", "count"),
    [
        ("28.12.2026,29.12.2026", 2),
        ("28.12.2026, 29.12.2026", 2),
        ("28.12-30.12", 3),
        ("30.12-2.1", 4),
        ("30.12.2026 - 02.01.2027", 4),
        ("30.12-02.01.2027", 4),
        ("28.12 til 29.12, 31.12", 3),
        ("2026-12-28 - 2026-12-29", 2),
        ("", 0),
    ],
)
def test_days_and_periods_without_dinner(text, count):
    assert len(parse_skip_dates(text, TODAY)) == count
    assert bad_skip_dates(text) == []


@pytest.mark.parametrize("text", ["31.02", "juleaften", "24.12 hej", "27.12.2026-21.12.2026"])
def test_dates_that_make_no_sense_are_told(text):
    assert bad_skip_dates(text)
