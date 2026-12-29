"""Netto, føtex og Bilka: priser fra køen, dagens loft, fejl og madspild. Opdigtede data."""

from __future__ import annotations

from dataclasses import replace
from datetime import date, timedelta
from typing import Any

import pytest

from engine.ai_output import parse_dishes
from engine.geo import Location
from engine.history import History
from engine.models import Store
from engine.pantry import Pantry
from engine.planner import PlannedDinner, PlanRequest, build_prompt
from engine.pricebook import PriceBook
from engine.providers.base import ProviderError
from engine.salling import (
    CALL_SPACING,
    DAILY_CALLS,
    Salling,
    SallingError,
    brand_of,
    parse_feed,
    parse_price,
    parse_waste,
)
from engine.service import PlanSettings, make_plan, waste_first
from engine.units import price_offer

from .fakes import FakeAI, StoreProvider, dish_json

TODAY = date(2026, 12, 20)
NEAR = Store("t1", "n1", "Netto", "Netto", "Vej 1", "5000", "Odense", 55.397, 10.391)

FEED = [
    ("111", "HAKKET OKSEKØD 8-12%", 400, "G", 41.0),
    ("112", "HAKKET OKSEKØD 4-7%", 400, "G", 52.0),
    ("120", "KARTOFLER", 2, "KG", 17.0),
    ("121", "BAGEKARTOFLER", 1, "KG", 12.0),
    ("130", "LETMÆLK", 1, "L", 11.5),
    ("140", "KARTOFFELCHIPS", 200, "G", 15.0),
]


class Api:
    """Et falsk Salling-API."""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.fail: dict[str, SallingError] = {}
        self.clearances: list[dict[str, Any]] = []

    async def __call__(self, path: str) -> Any:
        self.calls.append(path)
        for part, err in self.fail.items():
            if part in path:
                raise err
        if path.startswith("/v2/stores"):
            return [
                {"id": "far", "name": "Netto Langt Væk", "address": {}, "distance_km": 3.2},
                {
                    "id": "near",
                    "name": "Netto Storegade",
                    "address": {"street": "Storegade 1"},
                    "distance_km": 0.1,
                },
            ]
        if "/recommendations/" in path:
            return [
                {"gtins": [e], "description": n, "contents": c, "contentsUnit": u}
                for e, n, c, u, _ in FEED
            ] + [None, {"gtins": []}, {"name": "uden nummer"}]
        if path.startswith("/v2/products/"):
            ean = path.split("/")[3].split("?")[0]
            assert path.endswith("storeId=near") or "storeId=far" in path
            row = next(r for r in FEED if r[0] == ean)
            return {
                "instore": {"price": row[4], "contents": row[2], "contentsUnit": row[3]},
                "webshop": None,
            }
        assert path.startswith("/v1/food-waste/")
        return {"clearances": self.clearances, "store": {}}

    def prices(self) -> list[str]:
        return [c for c in self.calls if c.startswith("/v2/products/")]


class Sleeper:
    def __init__(self) -> None:
        self.naps: list[float] = []

    async def __call__(self, seconds: float) -> None:
        self.naps.append(seconds)


def _today() -> date:
    return TODAY


def _waste(name="HAKKET OKSEKØD 8-12%", price=20.0, before=41.0, stock=3, unit="each", ean="111"):
    return {
        "offer": {
            "ean": ean,
            "newPrice": price,
            "originalPrice": before,
            "percentDiscount": 51,
            "stock": stock,
            "stockUnit": unit,
            "endTime": "2026-12-21T22:59:59.000Z",
        },
        "product": {"description": name, "ean": ean},
    }


@pytest.fixture
def api() -> Api:
    return Api()


@pytest.fixture
def salling(api: Api) -> Salling:
    return Salling(api, sleep=Sleeper())


async def _offers(salling: Salling, *names: str, today: date = TODAY):
    return await salling.offers(list(names), today, "n1", "Netto", NEAR)


def test_brands() -> None:
    assert [brand_of(n) for n in ("Netto", "føtex", "Bilka", "REMA 1000", "Lidl")] == [
        "Netto",
        "føtex",
        "Bilka",
        None,
        None,
    ]


async def test_prices_come_from_the_queue(salling, api) -> None:
    first = await _offers(salling, "hakket oksekød", "kartofler")
    assert first == {"hakket oksekød": [], "kartofler": []}
    assert api.prices() == []  # der ventes ikke på de langsomme opslag
    assert salling.stores["Netto"]["name"] == "Netto Storegade"  # den nærmeste
    # Én pris til hver ingrediens, før den næstbedste vare
    assert list(salling.queue) == ["111|near", "120|near", "112|near"]

    assert await salling.fill(_today) == 3
    assert salling._sleep.naps == [CALL_SPACING, CALL_SPACING]
    found = await _offers(salling, "hakket oksekød", "kartofler")
    assert [(o.name, o.price) for o in found["hakket oksekød"]] == [
        ("Hakket oksekød 8-12%", 41.0),
        ("Hakket oksekød 4-7%", 52.0),
    ]
    potato = price_offer(found["kartofler"][0])
    assert (potato.unit_price, potato.package_amount, potato.unit) == (8.5, 2, "kg")
    assert found["kartofler"][0].id == "salling-120" and not salling.queue


async def test_saved_and_reused(api) -> None:
    saved: list[dict] = []

    async def save(data):
        saved.append(data)

    async def load():
        return saved[-1]

    first = Salling(api, save=save, sleep=Sleeper())
    await _offers(first, "letmælk")
    await first.fill(_today)
    count = len(api.calls)
    again = Salling(api, load=load, sleep=Sleeper())
    assert (await _offers(again, "letmælk"))["letmælk"][0].price == 11.5
    assert len(api.calls) == count and again.calls_today(TODAY) == 1
    # Efter 10 dage bruges prisen stadig, men den slås op igen
    later = TODAY + timedelta(days=12)
    assert (await _offers(again, "letmælk", today=later))["letmælk"][0].price == 11.5
    assert list(again.queue) == ["130|near"]
    # Efter 45 dage er den for gammel
    assert (await _offers(again, "letmælk", today=TODAY + timedelta(days=60)))["letmælk"] == []


async def test_daily_limit(salling, api) -> None:
    await _offers(salling, "letmælk", "kartofler")
    salling._calls = (TODAY, DAILY_CALLS - 1)
    assert await salling.fill(_today) == 1
    assert len(salling.queue) == 1
    assert await salling.fill(_today) == 0  # først i morgen
    assert await salling.fill(lambda: TODAY + timedelta(days=1)) == 1


async def test_check_by_hand_leaves_the_queue_alone(salling, api) -> None:
    """Tjekket må ikke tage køen fra det job, der er ved at hente priserne i baggrunden."""
    await _offers(salling, "hakket oksekød", "kartofler")
    waiting = list(salling.queue)
    seen = []

    async def fetch(path):
        seen.append(list(salling.queue))
        return await api(path)

    salling._fetch = fetch
    assert [o.price for o in await salling.price_now("letmælk", "Netto", TODAY)] == [11.5]
    assert seen == [waiting] and list(salling.queue) == waiting


async def test_item_the_store_does_not_carry(salling, api) -> None:
    await _offers(salling, "hakket oksekød")
    api.fail["/v2/products/111"] = SallingError("x", 404)
    await salling.fill(_today)
    found = await _offers(salling, "hakket oksekød")
    assert [o.price for o in found["hakket oksekød"]] == [52.0] and not salling.queue


@pytest.mark.parametrize(
    ("status", "text"), [(403, "ikke adgang til Products EAN"), (500, "svarede ikke")]
)
async def test_errors_stop_the_queue_and_are_noted(salling, api, status, text) -> None:
    await _offers(salling, "hakket oksekød", "kartofler", "letmælk")
    api.fail["/v2/products/"] = SallingError("x", status)
    assert await salling.fill(_today) == 0
    assert len(api.prices()) <= 3 and salling.queue
    assert text in salling.problem("da")
    api.fail.clear()
    assert await salling.fill(_today) == 4
    assert salling.problem("da") is None


async def test_429_is_respected(api) -> None:
    now = [0.0]
    salling = Salling(api, sleep=Sleeper(), clock=lambda: now[0])
    await _offers(salling, "letmælk")
    api.fail["/v2/products/"] = SallingError("x", 429, 300)
    await salling.fill(_today)
    api.fail.clear()
    now[0] = 200
    await salling.fill(_today)
    assert len(api.prices()) == 1
    now[0] = 301
    assert await salling.fill(_today) == 1


async def test_no_stores_or_catalog_is_not_an_error(salling, api) -> None:
    api.fail["/v2/stores"] = SallingError("x", 500)
    assert await _offers(salling, "letmælk") == {}
    assert await salling.offers(["letmælk"], TODAY, "l1", "Lidl", NEAR) == {}


async def test_chosen_store(api) -> None:
    salling = Salling(api, sleep=Sleeper(), chosen=["far"])
    await _offers(salling, "letmælk")
    assert salling.stores["Netto"]["id"] == "far"


@pytest.mark.parametrize("data", [None, 3, {"x": 1}, "tekst"])
def test_strange_answers(data) -> None:
    with pytest.raises(ProviderError):
        parse_feed(data)
    with pytest.raises(ProviderError):
        parse_waste(data, "i", "s", "Netto")
    assert parse_price(data) == (None, "")


# --- madspild ----------------------------------------------------------------------------------


async def test_waste(salling, api) -> None:
    api.clearances = [
        _waste(),
        _waste("LØSE GULERØDDER", 6, 12, 0.19, "kg", "2"),
        _waste("VINGUMMI MIX", 5, 10, 4, ean="3"),
        _waste("UDSOLGT LAKS", 5, 10, 0, ean="4"),
        None,
        {"offer": {}, "product": {}},
    ]
    await _offers(salling, "letmælk")
    found = await salling.refresh_waste()
    assert [w.name for w in found] == ["Hakket oksekød 8-12%", "Løse gulerødder"]
    beef = salling.waste_for("hakket oksekød")
    assert beef.percent == 51
    assert beef.text() == "Hakket oksekød 8-12% 20,00 kr. · før 41,00 kr. · 3 stk tilbage · " + (
        "til og med 21.12"
    )
    assert salling.waste_for("gulerødder").text().startswith("Løse gulerødder 6,00 kr./kg")
    assert salling.waste_for("gulerødder").stock is None
    assert salling.waste_for("kylling") is None
    assert salling.waste_hints(["Netto"], "da")[0] == "Hakket oksekød 8-12%"
    assert salling.waste_hints(["REMA 1000"], "da") == []

    calls = len(api.calls)
    await salling.refresh_waste()
    assert len(api.calls) == calls  # svaret er stadig nyt
    api.fail["/v1/food-waste/"] = SallingError("x", 500)
    assert await salling.refresh_waste(force=True) == []  # gamle tal vises ikke


def _planned(*names: str) -> list[PlannedDinner]:
    parsed = parse_dishes(
        '{"dishes": ['
        + ",".join(
            __import__("json").dumps(
                dish_json(n, ingredients=[{"name": n.split()[-1], "amount": 500, "unit": "g"}])
            )
            for n in names
        )
        + "]}",
        max_minutes=60,
    )
    assert len(parsed.dishes) == len(names), parsed
    return [PlannedDinner(TODAY + timedelta(days=i), d) for i, d in enumerate(parsed.dishes)]


def test_dishes_with_waste_come_first() -> None:
    plan = _planned("Ret med torsk", "Ret med kylling", "Ret med pasta", "Ret med laks")
    moved = waste_first(plan, ("Laks 200 g",))
    assert [p.dish.name for p in moved] == [
        "Ret med laks",
        "Ret med kylling",
        "Ret med pasta",
        "Ret med torsk",
    ]
    assert [p.day for p in moved] == [p.day for p in plan]
    assert waste_first(plan, ("Skinke",)) == plan


def test_prompt_mentions_waste() -> None:
    text = build_prompt(PlanRequest(food_waste=("Laks 200 g",)), 3, avoid=[], already=[])
    assert "kort dato: Laks 200 g" in text
    assert "kort dato" not in build_prompt(PlanRequest(), 3, avoid=[], already=[])


# --- hele vejen til listen -----------------------------------------------------------------------


async def test_shopping_list(family, salling, api) -> None:
    async def plan(**extra):
        dish = dish_json(
            "Bøf med kartofler",
            ingredients=[
                {"name": "hakket oksekød", "amount": 500, "unit": "g"},
                {"name": "kartofler", "amount": 800, "unit": "g"},
            ],
        )
        return await make_plan(
            ask=FakeAI([dish]),
            provider=StoreProvider({"n1": {"løg": 5}}),
            location=Location("5000 Odense C", 55.396, 10.388),
            persons=family,
            pantry=Pantry(),
            history=History(),
            settings=replace(PlanSettings(dinners=1), **extra),
            today=TODAY,
            prices=PriceBook(),
            shelves=(salling,),
        )

    outcome = await plan()
    assert outcome.shopping.unpriced == 2 and outcome.notes == [
        n for n in outcome.notes if "Salling" not in n
    ]
    await salling.fill(_today)
    outcome = await plan()
    beef = next(i for i in outcome.shopping.to_buy if i.name == "hakket oksekød")
    assert beef.price == beef.packages * 41 and beef.store == "Netto" and not beef.on_offer
    assert beef.price_text().startswith("Netto-pris: Hakket oksekød 8-12%")
    # Er Netto ikke en af de faste butikker, bruges der ingen opslag på den
    salling.queue.clear()
    calls = len(api.calls)
    await plan(favorite_stores=("Lidl",))
    assert len(api.calls) == calls and not salling.queue
