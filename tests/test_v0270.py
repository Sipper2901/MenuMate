"""0.27.0: egne varer lægges selv i den rigtige butik, og stavefejl rettes."""

from __future__ import annotations

from datetime import date

from engine.geo import Location
from engine.lists import build_rows
from engine.models import Offer, PricedOffer
from engine.offerbook import OfferBook
from engine.ownprice import price_one, price_own, read, read_spelling, share_out, spell_prompt
from engine.pricebook import PriceBook
from engine.service import PlanSettings

from .fakes import CHAINS, StoreProvider

IDS = list(CHAINS)[:2]
MAIN, OTHER = (CHAINS[i][0] for i in IDS)


async def _place(prices, text, stores=(MAIN, OTHER), spelled=None):
    found, ok = await price_own(
        [("k", text, "")],
        place=["k"],
        provider=StoreProvider(prices),
        location=Location("5000 Odense C", 55.396, 10.388),
        settings=PlanSettings(),
        today=date(2026, 12, 21),
        prices=PriceBook(),
        stores=stores,
        spelled=spelled,
    )
    assert ok
    return found["k"]


async def test_the_cheapest_store_is_picked():
    prices = {IDS[0]: {"kartofler": 12}, IDS[1]: {"kartofler": 9}}
    for text in ("kartofler", "2 kg kartofler"):
        assert (await _place(prices, text))["at"] == OTHER
    same = {IDS[0]: {"kartofler": 9}, IDS[1]: {"kartofler": 9}}
    assert (await _place(same, "kartofler"))["at"] == MAIN  # lige dyrt: hovedbutikken


async def test_one_cheap_item_is_not_worth_an_extra_store():
    prices = {IDS[1]: {"kartofler": 9}}
    assert (await _place(prices, "kartofler"))["at"] == OTHER
    assert (await _place(prices, "kartofler", stores=(MAIN,)))["at"] == MAIN
    assert (await _place(prices, "batterier"))["at"] == MAIN
    assert (await _place(prices, "kartofler", stores=()))["at"] in {c[0] for c in CHAINS.values()}


def test_an_extra_store_needs_more_than_three_cheaper_items():
    def costs(n):
        cheap = {f"v{i}": {"365": 10.0, "REMA": 9.0, "Lidl": 8.0} for i in range(n)}
        return {**cheap, "dyr": {"REMA": 5.0, "Lidl": 6.0}, "ukendt": {}, "kun": {"Lidl": 3.0}}

    base = ("365", "REMA")
    three = share_out(costs(3), base)
    assert set(three.values()) == {"365", "REMA"} and three["v0"] == "REMA"
    four = share_out(costs(4), base)
    assert four["v0"] == four["v3"] == four["kun"] == "Lidl"
    assert four["dyr"] == "REMA" and four["ukendt"] == "365"
    assert "Lidl" not in share_out(costs(9), base, max_stores=2).values()


def test_amounts_are_read_as_people_write_them():
    def parts(text):
        w = read(text)
        return (w.name, w.amount, w.unit, w.packs)

    for text in ("2 smør", "smør x2", "2 stk smør", "smør 2", "2 * smør", "to smør"):
        assert parts(text) == ("smør", None, None, 2), text
    assert parts("5 appelsiner") == ("appelsiner", 5, "stk", 1)
    assert parts("et halvt kilo mel") == ("mel", 0.5, "kg", 1)
    assert parts("mel 1 kilo") == ("mel", 1, "kg", 1)
    assert parts("2 x 1,5 l cola") == ("cola", 3, "l", 1)
    assert parts("500 mælk") == ("mælk", 0.5, "l", 1)
    assert parts("7up")[0] == "7up" and parts("tomater")[0] == "tomater"


async def test_a_misspelled_item_is_found_with_the_fixed_spelling():
    prices = {IDS[1]: {"kartofler": 9}}
    assert (await _place(prices, "kartxfflr"))["unknown"] == "kartxfflr"
    found = await _place(prices, "kartxfflr", spelled={"kartxfflr": "kartofler"})
    assert found["at"] == OTHER and found["wrote"] == "kartxfflr"
    assert "unknown" not in found


def test_the_ai_may_fix_spelling_but_not_change_the_item():
    names = ["apelsin", "madlavningsfløde", "smør"]
    answer = '```json\n{"Apelsin": "appelsin", "madlavningsfløde": "piskefløde"}\n```'
    assert read_spelling(answer, names) == {
        "apelsin": "appelsin",
        "madlavningsfløde": "madlavningsfløde",
        "smør": "smør",
    }
    for bad in ("", "det ved jeg ikke", "[1]", "{ødelagt}"):
        assert read_spelling(bad, ["smør"]) == {"smør": "smør"}
    assert '["apelsin"]' in spell_prompt(["apelsin"], "da")


def test_own_items_wait_until_they_are_shared_out():
    def rows(placed):
        return {
            r.text: (r.store, r.pending)
            for r in build_rows(
                [],
                manual=["smør", "kaffe"],
                manual_stores={"manual:smør": "Netto"},
                external=[("1", "te"), ("2", "te (REMA)")],
                main_store="365discount",
                stores=("365discount", "REMA 1000"),
                placed=placed,
            )
        }

    fixed = {"smør": ("Netto", False), "te (REMA)": ("REMA 1000", False)}
    assert rows({}) == {**fixed, "kaffe": ("", True), "te": ("", True)}
    assert rows({"kaffe": "Lidl", "te": "365discount", "smør": "Lidl"}) == {
        **fixed,
        "kaffe": ("Lidl", False),
        "te": ("365discount", False),
    }


def _offer(name, price, unit="kg", size=1.0):
    offer = Offer(
        name, name, "", "r", "REMA 1000", price, None, None, None, None, None, "business_product"
    )
    return PricedOffer(offer, price, price / size, unit, "tekst", size, False, False)


def test_a_found_item_is_written_like_the_menus():
    def one(text, *offers):
        return price_one(
            text, "REMA 1000", list(offers), PlanSettings(), PriceBook(), date(2026, 12, 21)
        )

    smor = one("Smør", _offer("Smør", 14.95, size=0.2))
    assert smor["text"] == "1 × 200 g smør" and "wrote" not in smor
    clove = one("Stødt nelike", _offer("Stødt nelliker", 11.95, size=0.02))
    assert clove["text"] == "1 × 20 g stødt nelliker" and clove["wrote"] == "Stødt nelike"
    ginger = one("stødt ingefær", _offer("Ingefær stødt", 12, size=0.018))
    assert ginger["text"] == "1 × 18 g stødt ingefær" and "wrote" not in ginger
    # Juice er billigst pr. enhed, men er hverken øko eller en appelsin
    juice, orange = _offer("Appelsin", 16.95, "l", 1.5), _offer("Øko. appelsiner", 20)
    assert one("øko appelsin", juice, orange)["text"] == "1 × 1 kg øko appelsiner"
    assert one("2 pk smør", _offer("Smør", 14.95, size=0.2))["text"] == "2 × 200 g smør"


def test_organic_oranges_are_never_juice_or_ordinary_oranges():
    juice, plain = _offer("Appelsin", 16.95, "l", 1.5), _offer("Appelsiner", 12)
    organic = _offer("Økologiske appelsiner", 20)

    def one(text, *offers):
        return price_one(
            text, "REMA 1000", list(offers), PlanSettings(), PriceBook(), date(2026, 12, 21)
        )

    assert one("øko appelsin", juice, plain, organic)["text"] == "1 × 1 kg øko appelsiner"
    assert "price" not in one("øko appelsin", juice, plain)
    assert "price" not in one("appelsin", juice)
    assert one("appelsinjuice", _offer("Appelsinjuice", 16.95, "l", 1.5))["price"] == 16.95
    five = one("5 øko appelsiner", juice, organic)
    assert five["text"] == "1 × 1 kg øko appelsiner" and five["wrote"] == "5 øko appelsiner"
    assert one("3 opvasketabs", _offer("Opvasketabs", 30))["text"].startswith("3 × 1 kg")


async def test_the_offer_book_knows_organic_and_drinks():
    def raw(name, price, unit):
        return Offer(
            name, name, "", "n1", "Netto", price, None, price, unit, None, None, "business_product",
            matched=True,
        )  # fmt: skip

    book = OfferBook(StoreProvider({}), Location("x", 55.4, 10.4), ["n1"], date(2026, 12, 21))
    offers = [
        raw("Appelsin 1 l", 9, "liter"),
        raw("Appelsiner 1 kg", 12, "kilogram"),
        raw("Øko. appelsiner 1 kg", 20, "kilogram"),
    ]
    found = [p.offer.name for p in book._evaluate("øko appelsin", offers, None)]
    assert found == ["Øko. appelsiner 1 kg"]
    found = [p.offer.name for p in book._evaluate("appelsin", offers, None)]
    assert found == ["Appelsiner 1 kg", "Øko. appelsiner 1 kg"]
