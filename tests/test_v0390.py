"""0.39.0: "oksekød" er hakket oksekød, aldrig nudler med oksekødssmag."""

from datetime import date

import pytest

from engine.geo import Location
from engine.matcher import name_matches
from engine.ownprice import price_own, usual
from engine.pricebook import PriceBook
from engine.rema import Catalog, RemaPrices, ShelfItem, ShelfPrice, match_score
from engine.service import PlanSettings

from .fakes import CHAINS, StoreProvider

TODAY = date(2026, 12, 27)


@pytest.mark.parametrize(
    ("wanted", "product"),
    [
        ("oksekød", "Cupnudler oksekød"),
        ("oksekød", "Instant kopnudler m. oksekødssmag, Cup Noodles"),
        ("oksekød", "Yum Yum oksekødssmag"),
        ("kylling", "Kopnudel m. kylling"),
        ("kylling", "Ramen kylling"),
        ("hakket oksekød", "HK. OKSEKØD, 35% GRØNT"),
        ("hakket oksekød", "DANISH CROWN Hakket oksekød med 35 % grøntsager"),
    ],
)
def test_another_product_with_the_same_word(wanted, product):
    assert not name_matches(wanted, product)
    assert match_score(wanted, product) != 0


def test_noodles_and_beef_are_still_found():
    for wanted, product in (
        ("nudler", "Cupnudler oksekød"),
        ("nudler", "Ægnudler"),
        ("kopnudler", "Instant kopnudler m. chili"),
        ("hakket oksekød", "Hakket Oksekød 8-12%"),
        ("gulerødder", "Dansk grønt: gulerødder eller løg"),
    ):
        assert name_matches(wanted, product), product
    assert match_score("nudler", "Hvedenudler") is not None
    assert match_score("oksekød", "Cupnudler oksekød") is None


@pytest.mark.parametrize(
    ("written", "meant"),
    [
        ("oksekød", "hakket oksekød"),
        ("Oksekød", "hakket oksekød"),
        ("øko oksekød", "øko hakket oksekød"),
        ("oksekød 8-12%", "hakket oksekød 8-12%"),
        ("hakket oksekød", "hakket oksekød"),
        ("oksekød i tern", "oksekød i tern"),
        ("oksekødspålæg", "oksekødspålæg"),
    ],
)
def test_beef_on_the_list_is_minced(written, meant):
    assert usual(written) == meant


async def _own(text):
    rema = next(i for i, c in CHAINS.items() if "REMA" in c[0].upper())
    items = [
        ("CUPNUDLER OKSEKØD", "65 GR.", 5.88, 90.46),
        ("HK. OKSEKØD 8-12%", "400 GR.", 44, 110),
    ]
    shelf = RemaPrices(None)
    shelf._loaded = True
    shelf.catalog = Catalog(
        [
            ShelfItem(str(i), n, d, (ShelfPrice(p, None, None, False, u, "kilogram"),))
            for i, (n, d, p, u) in enumerate(items)
        ],
        TODAY,
    )
    found, ok = await price_own(
        [("k", text, CHAINS[rema][0])],
        provider=StoreProvider({}),
        location=Location("5000 Odense C", 55.396, 10.388),
        settings=PlanSettings(),
        today=TODAY,
        prices=PriceBook(),
        shelves=(shelf,),
    )
    assert ok
    return found["k"]


async def test_own_item_becomes_minced_beef_and_not_noodles():
    found = await _own("oksekød")
    assert found["text"] == "1 × 400 g hakket oksekød"
    assert found["price"] == 44 and found["wrote"] == "oksekød"
    assert "hakket oksekød" in (await _own("500 g oksekød"))["text"]
