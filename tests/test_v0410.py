"""0.41.0: prisvagt, ugens opgørelse, stemmer og stregkoder (reglerne)."""

from dataclasses import replace
from datetime import date, timedelta

import pytest

from engine.budget import Ledger, Purchase
from engine.models import Offer, PricedOffer
from engine.pricebook import PriceBook, SeenPrice
from engine.smart import (
    clean_barcode,
    find_bargains,
    often_bought,
    package_text,
    read_product,
    saved_on_offer,
    tally,
    week_report,
    winner,
)

TODAY = date(2026, 12, 27)  # en søndag


def offer(name="Kaffe", price=30.0, rate=60.0, unit="kg", **more) -> PricedOffer:
    base = Offer(
        more.pop("id", "o1"), name, "", "b", "Netto", price, None, None, None,
        more.pop("start", TODAY - timedelta(days=2)), more.pop("end", TODAY + timedelta(days=3)),
        more.pop("source", "publication"),
    )  # fmt: skip
    return replace(
        PricedOffer(base, price, rate, unit, "tekst", price / rate, False, False), **more
    )


def book(regular: float = 100.0) -> PriceBook:
    return PriceBook({"kaffe": SeenPrice("kg", regular=regular, regular_seen=TODAY)}, TODAY)


def test_only_really_cheap_offers_are_mentioned():
    def found(o):
        return find_bargains(["kaffe"], {"kaffe": [o]}, book(), TODAY)

    good = found(offer())
    assert [(b.product, b.percent) for b in good] == [("Kaffe", 40)]
    assert found(offer(rate=75.0)) == []  # 25 % er et almindeligt tilbud
    assert found(offer(rate=5.0)) == []  # 95 % er en pakke, der er læst forkert
    assert found(offer(source="business_product")) == []
    assert found(offer(start=TODAY + timedelta(days=1))) == []
    assert found(offer(end=TODAY - timedelta(days=1))) == []
    assert found(offer(multi=True)) == []


def test_what_you_paid_is_not_the_normal_price():
    paid = PriceBook({"dimsedut": SeenPrice("kg", paid=100.0, paid_seen=TODAY)}, TODAY)
    assert find_bargains(["dimsedut"], {"dimsedut": [offer()]}, paid, TODAY) == []


def test_often_bought_needs_three_different_days():
    ledger = Ledger()
    for n, (name, back) in enumerate(
        [("kaffe", 1), ("kaffe", 8), ("kaffe", 15), ("smør", 1), ("smør", 1), ("smør", 1),
         ("salt", 1), ("salt", 8), ("salt", 15), ("te", 200), ("te", 210), ("te", 220)]
    ):  # fmt: skip
        ledger.record_purchase(
            Purchase(str(n), TODAY - timedelta(days=back), name, 10, product=name)
        )
    assert often_bought(ledger, ["laks"], ["salt"], TODAY) == ["laks", "kaffe"]


def test_saving_is_compared_with_the_normal_price():
    assert saved_on_offer(book(), "kaffe", 0.5, "kg", 30.0, TODAY) == 20.0
    assert saved_on_offer(book(), "kaffe", 0.5, "kg", 60.0, TODAY) == 0.0
    assert saved_on_offer(book(), "ukendt ting", 0.5, "kg", 30.0, TODAY) == 0.0


def test_the_week_in_numbers():
    ledger = Ledger()
    ledger.record_purchase(Purchase("a", TODAY, "kaffe", 30, saved=20))
    ledger.record_purchase(Purchase("b", TODAY - timedelta(days=8), "te", 50, saved=9))
    rescued = [
        {"day": "2026-12-22", "name": "fløde", "value": 12.0},
        {"day": "2026-12-15", "name": "laks", "value": 50.0},
    ]
    report = week_report(ledger, rescued, TODAY)
    assert (report["from"], report["to"]) == ("2026-12-21", "2026-12-27")
    assert (report["spent"], report["before"], report["saved"]) == (30, 50, 20)
    assert report["rescued"] == ["fløde"] and report["rescued_value"] == 12.0
    assert Purchase.from_dict(ledger.purchases["a"].to_dict()).saved == 20


def test_votes():
    names = {"a": "Simon", "b": "Emil"}
    votes = {"Laks": {"a": 1, "b": 1, "x": 1}, "Suppe": {"b": -1}}
    rows = tally(votes, ["Suppe", "Laks", "Pizza"], names)
    assert rows[1] == {"dish": "Laks", "up": ["Simon", "Emil"], "down": [], "score": 2}
    assert winner(rows) == "Laks"
    assert winner(tally({}, ["Suppe", "Laks"], names)) is None
    assert winner(tally({"Suppe": {"a": 1}, "Laks": {"b": 1}}, ["Suppe", "Laks"], names)) is None
    # Ingen vil have Suppe, men heller ikke noget andet
    assert winner(tally({"Suppe": {"a": -1}}, ["Suppe", "Laks"], names)) is None


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        ("3017620422003", "3017620422003"),
        ("3017 6204 22003", "3017620422003"),
        ("036000291452", "0036000291452"),
        ("96385074", "96385074"),
        ("3017620422004", None),
        ("123", None),
        ("https://x.dk", None),
        (None, None),
    ],
)
def test_barcodes(raw, code):
    assert clean_barcode(raw) == code


def test_products_from_the_open_database():
    data = {"product": {"product_name": "Tomates", "product_name_da": "Flåede tomater ",
                        "quantity": "400 g ℮"}}  # fmt: skip
    assert read_product(data) == {"name": "Flåede tomater", "amount": "400 g"}
    assert read_product({"product": {"product_name": ""}}) is None
    assert read_product({"status": 0}) is None and read_product([]) is None
    assert package_text("1,5 l") == "1.5 l" and package_text("stor pose") == ""
