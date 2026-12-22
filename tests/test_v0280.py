"""0.28.0: hvad der er købt, pr. kategori og butik."""

from __future__ import annotations

import json
from datetime import date

import pytest

from engine.budget import Ledger, Purchase
from engine.pricebook import PriceBook, reference_price
from engine.purchases import Bought, categorise, line_amount, overview, sort_lines, sort_prompt
from engine.receipt import ReceiptLine, match_lines
from engine.stores import same_store

DAY = date(2026, 12, 10)


@pytest.mark.parametrize(
    ("name", "guess", "category"),
    [
        ("hakket oksekød", "", "meat"),
        ("pepperoni", "meat", "cold_cuts"),
        ("mayonnaise", "", "sauces"),
        ("pizzasauce", "pantry", "sauces"),
        ("stødt nellike", "", "spices"),
        ("smør", "", "dairy"),
        ("usaltet smør", "", "dairy"),
        ("peberfrugt", "", "produce"),
        ("appelsiner", "", "produce"),
        ("appelsinjuice", "", "drinks"),
        ("frosne ærter", "", "frozen"),
        ("abrikosmarmelade", "", "pantry"),
        ("toiletpapir", "", "household"),
        ("dims", "vrøvl", "other"),
        ("dims", "snacks", "snacks"),
    ],
)
def test_categories(name, guess, category):
    assert categorise(name, guess) == category


@pytest.mark.parametrize(
    ("text", "name", "amount", "unit", "expected"),
    [
        ("MAYONNAISE 375 G", "mayonnaise", None, None, (0.375, "kg")),
        ("2 X 500 G HK OKSEKØD", "hakket oksekød", None, None, (1.0, "kg")),
        ("50 G KARRY", "karry", None, None, (0.05, "kg")),
        ("6 LURPAK", "smør", 6, "stk", (1.5, "kg")),
        ("ANANAS 3-PAK", "ananas", None, None, (3.0, "stk")),
        ("COLA 1,5 L", "cola", None, None, (1.5, "l")),
        ("PEPPERONI", "pepperoni", None, None, (1.0, "stk")),
        ("LETMÆLK", "letmælk", 1, "l", (1.0, "l")),
        ("LØG", "løg", "mange", "kg", (1.0, "stk")),
    ],
)
def test_amounts_on_a_line(text, name, amount, unit, expected):
    assert line_amount(text, name, amount, unit) == expected


def test_the_answer_is_put_on_the_right_lines():
    lines = [("KART. 2 KG", 18.5), ("??", 5.0), ("SÆBE", 12.0)]
    answer = {
        "items": [
            {"n": 3, "name": "sæbe", "category": "household"},
            {"n": 1, "name": "Kartofler", "amount": 9, "unit": "kg", "category": "produce"},
            {"n": 9, "name": "findes ikke"},
            "vrøvl",
        ]
    }
    potato, unknown, soap = sort_lines(lines, json.dumps(answer))
    assert (potato.name, potato.amount, potato.unit) == ("kartofler", 2.0, "kg")
    assert potato.pantry_item().name == "kartofler"
    assert unknown.name == "" and unknown.pantry_item() is None
    assert soap.category == "household" and soap.pantry_item() is None
    assert [x.name for x in sort_lines(lines, "det ved jeg ikke")] == ["", "", ""]
    assert "2. ??" in sort_prompt([t for t, _ in lines])


def test_a_receipt_does_not_erase_what_was_bought_elsewhere():
    ledger = Ledger()
    ledger.record_purchase(Purchase("a", DAY, "løg", 10.0, "REMA 1000"))
    ledger.record_purchase(Purchase("b", DAY, "smør", 15.0, "Netto"))
    receipt = ledger.add_receipt(DAY, 100.0, "Rema")
    assert ledger.spent_between(DAY, DAY) == (115.0, 100.0, 15.0)
    # Smørret stod alligevel på bonen
    ledger.purchases["b"].receipt = receipt.id
    assert ledger.spent_between(DAY, DAY) == (100.0, 100.0, 0)
    ledger.remove_receipt(receipt.id)
    assert ledger.spent_between(DAY, DAY) == (25.0, 0, 25.0)


def test_overview_adds_up_to_what_was_spent():
    ledger = Ledger()
    first = ledger.add_receipt(DAY, 60.0, "REMA 1000")
    first.lines = [
        Bought("OKSE", 50.0, "hakket oksekød", 0.5, "kg", "meat"),
        Bought("KETCH", 20.0, "ketchup", 1.0, "stk", "sauces"),
    ]
    second = ledger.add_receipt(date(2026, 12, 12), 45.0, "REMA 1000")
    second.lines = [Bought("OKSE", 45.0, "Hakket oksekød", 0.5, "kg", "meat")]
    ledger.add_receipt(DAY, 30.0, "Netto", no_date=True)
    ledger.record_purchase(
        Purchase("a", DAY, "1 kg løg", 10.0, "Netto", product="løg", qty=1, unit="kg")
    )
    ledger.record_purchase(Purchase("b", DAY, "ketchup", 22.0, "REMA 1000"))  # står på bonen
    ledger.record_purchase(Purchase("c", DAY, "æg", 25.0, "Lidl", True))
    month = (date(2026, 12, 1), date(2026, 12, 31))
    data = overview(ledger, *month)
    assert data["total"] == ledger.spent_between(*month)[0] == 160.0
    shown = {c["name"]: c for c in data["categories"]}
    assert shown["Kød"]["total"] == 95.0 and shown["Kød"]["items"][0]["amount"] == "1 kg"
    assert shown["Kød"]["items"][0]["count"] == 2
    assert shown["Dressing og sovs"]["count"] == 1
    assert shown["Mejeri og æg"]["items"][0]["estimated"]
    assert sum(c["total"] for c in data["categories"]) + data["rest"] == data["total"]
    assert data["store_count"] == 2 and data["trips"] == 3 and data["missing_dates"] == 1
    assert data["stores"][0]["dates"] == ["2026-12-10", "2026-12-12"]
    assert overview(ledger, date(2026, 11, 1), date(2026, 11, 30))["total"] == 0
    again = Ledger.from_dict(json.loads(json.dumps(ledger.to_dict())))
    assert overview(again, *month) == data


def test_own_items_need_all_their_words_on_the_line():
    clove = [ReceiptLine("STØDT NELL. stødt nellike", 12.0)]
    assert match_lines([("k", "stødt kanel")], clove, whole=["k"]) == {}
    assert match_lines([("k", "stødt nelliker")], clove, whole=["k"])["k"].price == 12.0


def test_store_names_in_another_order():
    assert same_store("discount 365", "365discount")
    assert not same_store("discount", "REMA 1000")


def test_things_that_are_not_food_stay_out_of_the_pantry():
    for name in ("bæreposer", "kattemad", "affaldsposer", "køkkenrulle"):
        assert Bought("x", 5.0, name, 1, "stk", categorise(name)).pantry_item() is None, name
    assert categorise("flødeis") == "frozen" and categorise("pålægschokolade") == "snacks"
    assert line_amount("ØL 24 X 33 CL", "øl") == (7.92, "l")
    assert line_amount("7 UP 1,5 L", "sodavand") == (1.5, "l")


def test_prices_are_learned_from_receipts_but_not_from_offers_or_guesses():
    book = PriceBook()

    def learn(name, amount, unit, total, day=DAY, sized=True):
        return book.learn_receipt(name, amount, unit, total, day, sized=sized)

    # En vare, ingen kender: prisen pr. pakke
    assert learn("chorizo dims", 1, "stk", 9.95, sized=False)
    assert book.estimate("chorizo dims", 1, "stk").price == 9.95
    normal, unit = reference_price("smør")
    assert learn("smør", 0.5, unit, round(normal * 0.5 * 1.1, 2))
    better = book.estimate("smør", 1, unit)
    assert better.source == "memory" and better.price == pytest.approx(normal * 1.1, abs=0.1)
    assert not learn("smør", 1, unit, normal * 0.4)  # tilbud
    assert not learn("smør", 1, unit, normal * 9)  # læst forkert
    assert not learn("smør", 1, unit, normal, sized=False)  # vægten er et gæt
    assert not learn("smør", 1, unit, normal, day=date(2026, 11, 1))  # ældre end den, vi har
    assert not learn("appelsiner", 1, "stk", 5.0, sized=False)  # ét stk eller et net?
    assert book.estimate("smør", 1, unit) == better
    sized, guessed = sort_lines(
        [("OKSE 500 G", 45.0), ("SMØR", 15.0)],
        '{"items": [{"n": 1, "name": "oksekød"}, {"n": 2, "name": "smør"}]}',
    )
    assert sized.sized and not guessed.sized


def test_overview_knows_how_far_back_there_is_something_to_see():
    ledger = Ledger()
    assert overview(ledger, DAY, DAY)["oldest"] is None
    ledger.add_receipt(date(2026, 10, 3), 50.0, "Netto")
    ledger.record_purchase(Purchase("a", DAY, "æg", 25.0, "Lidl", True))
    data = overview(ledger, DAY, DAY)
    assert data["oldest"] == "2026-10-03" and (data["total"], data["actual"]) == (25.0, 0)
