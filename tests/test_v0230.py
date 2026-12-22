"""0.23.0: priser på egne varer og tekster om ændringer."""

from __future__ import annotations

from datetime import date

from engine.changes import changes, overview
from engine.geo import Location
from engine.ownprice import price_own, read
from engine.pricebook import PriceBook
from engine.service import PlanSettings

from .fakes import FakeProvider, StoreProvider

TODAY = date(2026, 12, 21)
HERE = Location("5000 Odense C", 55.396, 10.388)


def test_reading_what_people_write():
    def parts(text):
        w = read(text)
        return (w.name, w.amount, w.unit, w.packs)

    assert parts("2 pk kaffe") == ("kaffe", None, None, 2)
    assert parts("3x rugbrød") == ("rugbrød", None, None, 3)
    assert parts("500 g løg") == ("løg", 500, "g", 1)
    assert parts("toiletpapir") == ("toiletpapir", None, None, 1)
    assert read("  ") is None


async def _price(provider, *items, **settings):
    rows = [(f"{t}|{s}", t, s) for t, s in items]
    found, ok = await price_own(
        rows,
        provider=provider,
        location=HERE,
        settings=PlanSettings(**settings),
        today=TODAY,
        prices=PriceBook(),
    )
    return [found[k] for k, *_ in rows], ok


async def test_offer_estimate_or_nothing():
    provider = StoreProvider({"n1": {"kartofler": 10}})
    (offer, amount, guess, unknown), ok = await _price(
        provider, ("kartofler", ""), ("2 kg kartofler", ""), ("løg", ""), ("batterier", "")
    )
    assert ok
    assert offer["price"] > 0 and "guess" not in offer
    assert amount["price"] >= offer["price"]
    assert guess["guess"] > 0 and "price" not in guess
    assert unknown == {"unknown": "batterier", "at": ""}  # ingen pris grebet ud af luften


async def test_the_price_is_from_the_store_it_is_bought_in():
    provider = StoreProvider({"n1": {"kartofler": 10}})
    (any_store,), _ = await _price(provider, ("kartofler", ""))
    (lidl,), _ = await _price(provider, ("kartofler", "Lidl i en anden by"))
    assert "price" in any_store
    assert "price" not in lidl and lidl["guess"] > 0


async def test_without_the_source_there_are_only_estimates():
    (row,), ok = await _price(FakeProvider(fail="groceries"), ("løg", ""))
    assert not ok and row["guess"] > 0


OLD = {
    "menu": {"2026-12-20": "Suppe", "2026-12-21": "Pasta", "2026-12-22": "Laks"},
    "list": {"a": "2 kg kartofler", "b": "mælk"},
}


def test_changes_are_told_shortly():
    new = {
        "menu": {"2026-12-21": "Pasta", "2026-12-22": "Pizza"},
        "list": {"a": "3 kg kartofler", "c": "kaffe"},
    }
    assert changes(OLD, new, TODAY) == [
        "Madplanen er ændret:",
        "• tir 22/12: Pizza",
        "Ny på listen: kaffe",
        "Ændret på listen: 3 kg kartofler",
        "Væk fra listen: mælk",
    ]
    assert changes(OLD, OLD, TODAY) == []
    # Dage, der er gået, er ikke en ændring
    assert (
        changes(OLD, {**OLD, "menu": {k: OLD["menu"][k] for k in list(OLD["menu"])[1:]}}, TODAY)
        == []
    )


def test_a_whole_new_menu_does_not_list_every_item():
    new = {
        "menu": {"2026-12-21": "A", "2026-12-22": "B"},
        "list": {str(i): f"vare {i}" for i in range(20)},
    }
    lines = changes(OLD, new, TODAY)
    assert lines[0] == "Ny madplan:" and lines[-1] == "Indkøbslisten: 20 varer"
    many = changes({"menu": {}, "list": {}}, {"menu": {}, "list": new["list"]}, TODAY)
    assert many[0].endswith("vare 7 og 12 mere")
    assert overview(new, TODAY)[-1] == "Indkøbslisten: 20 varer"
