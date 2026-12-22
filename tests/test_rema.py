"""REMA 1000's egne priser: læsning, søgning, daglig hentning og brug på indkøbslisten.

Eksempelsvarene følger formen på REMA's produkt-API, men varer og priser er opdigtede."""

from __future__ import annotations

import time
from datetime import date, timedelta

import pytest

from engine.geo import Location
from engine.history import History
from engine.pantry import Pantry
from engine.pricebook import PriceBook
from engine.providers.base import ProviderError
from engine.rema import Catalog, RemaPrices, fetch_catalog, parse_page
from engine.service import PlanSettings, make_plan
from engine.shopping import ShoppingItem
from engine.units import price_offer

from .fakes import FakeAI, StoreProvider, dish_json

TODAY = date(2026, 12, 20)
HOME = Location("5000 Odense C", 55.396, 10.388)

PRODUCTS = [
    ("HK. OKSEKØD 8-12%", "400 GR. / DANSK", 42.0),
    ("HK. OKSEKØD 4-7%", "400 GR. / DANSK", 49.0),
    ("ØKO. HK. OKSEKØD", "400 GR. / DANSK", 65.0),
    ("HK. GRISEKØD 8-12%", "500 GR. / DANSK", 30.0),
    ("HK. GRIS & KALV", "500 GR. / DANSK", 38.0),
    ("KYLLINGEBRYSTFILET", "450 GR. / DANSK", 45.0),
    ("KYLLINGEBRYST M. CHILI", "400 GR. / MARINERET", 40.0),
    ("KYLLINGESALAT", "150 GR. / PÅLÆG", 14.0),
    ("KARTOFLER", "2 KG. / DANMARK KL. 1", 18.0),
    ("KARTOFFELMOS", "500 GR. / KØL", 15.0),
    ("LØG", "1 KG. / DANMARK KL. 1", 9.0),
    ("RØDLØG", "500 GR. / DANMARK KL. 1", 8.0),
    ("HVIDLØG", "3 STK. / SPANIEN", 10.0),
    ("TOMATER", "500 GR. / SPANIEN KL. 1", 14.0),
    ("HAKKEDE TOMATER", "400 GR. / ITALIEN", 6.0),
    ("CHERRY TOMATER", "250 GR. / SPANIEN", 12.0),
    ("LETMÆLK", "1 LTR. / ARLA", 13.0),
    ("SKUMMETMÆLK", "1 LTR. / ARLA", 12.0),
    ("KOKOSMÆLK", "400 ML. / THAILAND", 9.0),
    ("KAKAOMÆLK", "1 LTR. / ARLA", 5.0),
    ("TUN I OLIE", "185 GR. / MSC", 13.0),
    ("TUN I VAND", "185 GR. / MSC", 12.0),
    ("RAPSOLIE", "1 LTR. / DANSK", 22.0),
    ("JASMIN RIS", "1 KG. / THAILAND", 16.0),
    ("GRØDRIS", "1 KG. / ITALIEN", 10.0),
    ("FRILANDSGRIS NAKKEKOTELET", "400 GR. / DANSK", 50.0),
    ("RØD PEBER", "1 STK. / SPANIEN", 7.0),
    ("SORT PEBER", "50 GR. / HEL", 12.0),
    ("PERSILLE", "1 BDT. / DANMARK", 10.0),
    ("CITRON", "1 STK. / SPANIEN", 4.0),
    ("CITRON", "1000 GR. / CHEASY, YOGHURT", 2.0),
    ("ÆG M/L", "10 STK. / SKRABE", 25.0),
    ("PÅSKEÆG", "100 GR. / SLIK", 5.0),
    ("PENNE", "500 GR. / ITALIEN", 8.0),
    ("PASTASAUCE", "400 GR. / ITALIEN", 5.0),
    ("KATTEMAD M. LAKS", "400 GR.", 5.0),
    ("LAKSEFILET", "250 GR. / NORGE", 45.0),
]


def _price(value: float, start="2024-01-01", end="2050-12-31", **extra) -> dict:
    return {"price": value, "starting_at": f"{start}T00:00:00", "ending_at": f"{end}T23:59:59"} | {
        "is_campaign": False,
        "is_advertised": False,
        **extra,
    }


def _products(filler: int = 400) -> list[dict]:
    rows = [
        {"id": i, "name": n, "underline": d, "prices": [_price(p)]}
        for i, (n, d, p) in enumerate(PRODUCTS, 1)
    ]
    rows += [
        {"id": 10000 + i, "name": f"FYLD {i}", "underline": "1 STK.", "prices": [_price(99)]}
        for i in range(filler)
    ]
    return rows


def _page(rows: list[dict], page: int, size: int = 100) -> dict:
    last = -(-len(rows) // size)
    return {
        "data": rows[(page - 1) * size : page * size],
        "meta": {"pagination": {"current_page": page, "last_page": last}},
    }


class Shop:
    def __init__(self, rows: list[dict] | None = None) -> None:
        self.rows = rows if rows is not None else _products()
        self.calls: list[int] = []
        self.fail = False

    async def __call__(self, page: int) -> dict:
        self.calls.append(page)
        if self.fail:
            raise ProviderError("REMA 1000 svarede HTTP 503")
        return _page(self.rows, page)


@pytest.fixture
async def catalog() -> Catalog:
    return await fetch_catalog(Shop(), TODAY)


def _names(catalog: Catalog, query: str) -> set[str]:
    return {i.name for i in catalog.find(query, TODAY)}


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("hakket oksekød", {"HK. OKSEKØD 8-12%", "HK. OKSEKØD 4-7%", "ØKO. HK. OKSEKØD"}),
        ("hakket svinekød", {"HK. GRISEKØD 8-12%"}),
        ("hakket kalv og flæsk", {"HK. GRIS & KALV"}),
        ("kyllingebryst", {"KYLLINGEBRYSTFILET"}),
        ("kyllingebrystfilet", {"KYLLINGEBRYSTFILET"}),
        ("kartofler", {"KARTOFLER"}),
        ("kartoffel", {"KARTOFLER"}),
        ("løg", {"LØG"}),
        ("rødløg", {"RØDLØG"}),
        ("hvidløg", {"HVIDLØG"}),
        ("tomater", {"TOMATER"}),
        ("friske tomater", {"TOMATER"}),
        ("hakkede tomater", {"HAKKEDE TOMATER"}),
        ("cherrytomater", {"CHERRY TOMATER"}),
        ("mælk", {"LETMÆLK", "SKUMMETMÆLK"}),
        ("skummælk", {"SKUMMETMÆLK"}),
        ("letmælk", {"LETMÆLK"}),
        ("kokosmælk", {"KOKOSMÆLK"}),
        ("olie", {"RAPSOLIE"}),
        ("tun i vand", {"TUN I VAND"}),
        ("ris", {"JASMIN RIS"}),
        ("rød peberfrugt", {"RØD PEBER"}),
        ("peberfrugt", {"RØD PEBER"}),
        ("citron", {"CITRON"}),
        ("æg", {"ÆG M/L"}),
        ("pasta", {"PENNE"}),
        ("laks", {"LAKSEFILET"}),
        ("chili", set()),
        ("oksemørbrad", set()),
        ("kamel", set()),
        ("", set()),
    ],
)
async def test_find(catalog, query, expected):
    assert _names(catalog, query) == expected


async def test_citron_is_the_fruit_not_the_yoghurt(catalog):
    assert [i.detail for i in catalog.find("citron", TODAY)] == ["1 STK. / SPANIEN"]


async def test_package_and_unit_price(catalog):
    def priced(query):
        return price_offer(catalog.find(query, TODAY)[0].offer_on(TODAY, "r1", "REMA 1000"))

    meat = priced("hakket svinekød")
    assert (meat.price, meat.package_amount, meat.unit, meat.unit_price) == (30, 0.5, "kg", 60)
    assert priced("letmælk").unit == "l"
    herb = priced("persille")
    assert (herb.unit, herb.unit_price, herb.rankable) == ("stk", 10, True)
    assert priced("æg").package_amount == 10


def test_campaign_price_is_used_only_while_it_runs():
    row = {
        "id": 1,
        "name": "SMØR",
        "underline": "200 GR.",
        "prices": [
            _price(24),
            _price(15, "2026-12-18", "2026-12-24", is_campaign=True),
            _price(1, "2020-01-01", "2020-01-07", is_campaign=True),
        ],
    }
    item = parse_page(_page([row], 1))[0][0]
    now = item.offer_on(TODAY, "r1", "REMA 1000")
    assert (now.price, now.source, now.valid_until) == (15, "publication", date(2026, 12, 24))
    later = item.offer_on(date(2026, 12, 25), "r1", "REMA 1000")
    assert (later.price, later.source, later.valid_until) == (24, "business_product", None)


@pytest.mark.parametrize(
    "data", [None, [], {}, {"data": {}}, {"data": []}, {"data": [], "meta": 1}]
)
def test_unexpected_answer_is_refused(data):
    with pytest.raises(ProviderError):
        parse_page(data)


def test_broken_products_are_skipped():
    rows = [
        None,
        {"id": 1},
        {"id": 2, "name": "X", "prices": None},
        {"id": 3, "name": "Y", "prices": [None, {"price": "abc"}, {"price": 0}]},
        {"id": 4, "name": "Z", "prices": [{"price": "7.5"}]},
    ]
    assert [i.id for i in parse_page(_page(rows, 1))[0]] == ["4"]


async def test_too_few_products_is_an_error():
    with pytest.raises(ProviderError):
        await fetch_catalog(Shop(_products(0)), TODAY)


async def test_fetched_once_a_day_and_saved():
    shop, saved = Shop(), []

    async def save(data):
        saved.append(data)

    prices = RemaPrices(shop, save=save)
    first = await prices.get(TODAY)
    pages = len(shop.calls)
    assert sorted(shop.calls) == list(range(1, pages + 1)) and pages == 5
    assert await prices.get(TODAY) is first
    assert len(shop.calls) == pages
    await prices.get(TODAY + timedelta(days=1))
    assert len(shop.calls) == 2 * pages and len(saved) == 2
    again = Catalog.from_dict(saved[0])
    assert again.items == first.items and again.fetched == TODAY


async def test_failure_uses_the_saved_prices_then_estimates():
    old = (await fetch_catalog(Shop(), TODAY)).to_dict()
    shop, now = Shop(), [0.0]
    shop.fail = True

    async def load():
        return old

    prices = RemaPrices(shop, load=load, clock=lambda: now[0])
    tomorrow = TODAY + timedelta(days=1)
    assert (await prices.get(tomorrow)).fetched == TODAY
    assert prices.status(tomorrow) == "old"
    await prices.get(tomorrow)
    assert len(shop.calls) == 1  # der spørges ikke igen med det samme
    now[0] = 4000
    shop.fail = False
    assert (await prices.get(tomorrow)).fetched == tomorrow
    assert prices.status(tomorrow) == "ok"

    shop.fail = True
    much_later = TODAY + timedelta(days=60)
    assert await prices.get(much_later) is None
    assert prices.status(much_later) == "none"


async def test_damaged_saved_file_is_ignored():
    async def load():
        return {"fetched": "i går", "items": 3}

    assert (await RemaPrices(Shop(), load=load).get(TODAY)).fetched == TODAY


# --- hele vejen til indkøbslisten ---------------------------------------------------------------

DISH = dish_json(
    "Bøf med kartofler",
    ingredients=[
        {"name": "hakket oksekød", "amount": 500, "unit": "g"},
        {"name": "kartofler", "amount": 800, "unit": "g"},
    ],
)


async def _plan(family, shelf, tjek, **settings):
    return await make_plan(
        ask=FakeAI([DISH]),
        provider=StoreProvider(tjek),
        location=HOME,
        persons=family,
        pantry=Pantry(),
        history=History(),
        settings=PlanSettings(dinners=1, **settings),
        today=TODAY,
        prices=PriceBook(),
        shelves=(shelf,),
    )


def _item(outcome, name) -> ShoppingItem:
    return next(i for i in outcome.shopping.to_buy if i.name == name)


async def test_shopping_list_gets_the_real_price(family):
    outcome = await _plan(family, RemaPrices(Shop()), {"n1": {"løg": 5}})
    beef = _item(outcome, "hakket oksekød")
    assert beef.store == "REMA 1000" and not beef.on_offer
    assert beef.price == beef.packages * 42
    assert beef.price_text().startswith("REMA-pris: Hk. oksekød 8-12%")
    assert _item(outcome, "kartofler").price == 18
    assert outcome.shopping.unpriced == 0


async def test_a_cheaper_offer_still_wins(family):
    outcome = await _plan(family, RemaPrices(Shop()), {"r1": {"kartofler": 3}})
    potatoes = _item(outcome, "kartofler")
    assert potatoes.on_offer and potatoes.unit_price == 3


async def test_not_used_when_other_stores_are_the_favourites(family):
    shop = Shop()
    outcome = await _plan(family, RemaPrices(shop), {"n1": {"løg": 5}}, favorite_stores=("Netto",))
    assert shop.calls == []
    assert _item(outcome, "hakket oksekød").price is None


async def test_menu_is_made_even_if_rema_is_down(family):
    shop = Shop()
    shop.fail = True
    outcome = await _plan(family, RemaPrices(shop), {"n1": {"løg": 5}})
    assert _item(outcome, "hakket oksekød").guess > 0
    assert any("REMA 1000's priser kunne ikke hentes" in n for n in outcome.notes)


async def test_lookup_is_fast_enough_for_the_event_loop():
    rows = _products(0) * 110
    for i, row in enumerate(rows):
        rows[i] = {**row, "id": i, "name": f"{row['name']} VARIANT{i}"}
    catalog = await fetch_catalog(Shop(rows), TODAY)
    start = time.perf_counter()
    for query in ("hakket oksekød", "kartofler", "mælk", "ris", "tomater", "løg", "peberfrugt"):
        catalog.find(query, TODAY)
    assert time.perf_counter() - start < 3


async def test_loose_weight_is_not_a_pack(family):
    rows = _products()
    rows += [
        {"id": 9001, "name": "LØSE KARTOFLER", "underline": "0.07 KG.", "prices": [_price(0.63)]},
        {"id": 9002, "name": "GULERØDDER", "underline": "0,1 KG.", "prices": [_price(1.2)]},
    ]
    outcome = await _plan(family, RemaPrices(Shop(rows)), {"n1": {"løg": 5}})
    potatoes = _item(outcome, "kartofler")
    assert potatoes.offer_name == "Løse kartofler"
    assert potatoes.packages is None and "×" not in potatoes.display
    assert potatoes.price == pytest.approx(potatoes.amount * 9, abs=0.02)
    assert "0,63" not in potatoes.price_text() and "9,00 kr./kg" in potatoes.price_text()
    catalog = await RemaPrices(Shop(rows)).get(TODAY)
    carrots = price_offer(catalog.find("gulerødder", TODAY)[0].offer_on(TODAY, "r1", "REMA 1000"))
    assert (carrots.package_amount, carrots.unit_price) == (None, 12)
    # Små pakker i gram er stadig pakker
    pepper = price_offer(catalog.find("sort peber", TODAY)[0].offer_on(TODAY, "r1", "REMA 1000"))
    assert pepper.package_amount == 0.05


# --- fedtfattig: magert hakket kød ----------------------------------------------------------------


async def test_low_fat_picks_the_leanest_minced_meat(family):
    usual = await _plan(family, RemaPrices(Shop()), {"n1": {"løg": 5}})
    assert _item(usual, "hakket oksekød").offer_name == "Hk. oksekød 8-12%"
    lean = await _plan(family, RemaPrices(Shop()), {"n1": {"løg": 5}}, diets=("low_fat",))
    beef = _item(lean, "hakket oksekød")
    assert beef.offer_name == "Hk. oksekød 4-7%" and beef.price == beef.packages * 49
    assert _item(lean, "kartofler").price == 18  # andre varer er uændrede


async def test_low_fat_still_takes_another_kind_on_offer(family):
    rows = _products()
    rows.append(
        {
            "id": 9003,
            "name": "HK. OKSEKØD 15-18%",
            "underline": "400 GR.",
            "prices": [_price(40), _price(25, "2026-12-18", "2026-12-24", is_campaign=True)],
        }
    )
    outcome = await _plan(family, RemaPrices(Shop(rows)), {"n1": {"løg": 5}}, diets=("low_fat",))
    beef = _item(outcome, "hakket oksekød")
    assert beef.offer_name == "Hk. oksekød 15-18%" and beef.on_offer
