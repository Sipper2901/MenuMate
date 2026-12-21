"""0.10.0: normalpriser, prishukommelse, økonomi, måltidspriser, udløb og tilbudsdatoer."""

from datetime import date, timedelta

import pytest

from engine.ai_output import Dish, Ingredient
from engine.budget import Ledger, MealCost, Purchase, month_bounds, price_meal
from engine.geo import Location
from engine.history import History
from engine.mirror import mirror_text
from engine.models import Offer
from engine.offerbook import OfferBook
from engine.pantry import Pantry, PantryItem
from engine.planner import PlannedDinner
from engine.pricebook import MIN_PRICE, OFFER_MARKUP, PriceBook, reference_price
from engine.savings import price_dishes
from engine.service import PlanSettings, make_plan, refresh_menu
from engine.shopping import ShoppingItem, ShoppingList, build_shopping_list, offer_end_text
from engine.units import price_offer

from .fakes import FakeAI, FakeProvider, dish_json

TODAY = date(2026, 12, 21)  # mandag


def priced(business_id: str, name: str, unit_price: float, source: str = "publication"):
    offer = Offer(
        f"o-{business_id}-{name}-{source}",
        name,
        "",
        business_id,
        business_id.upper(),
        unit_price,
        None,
        unit_price,
        "kilogram",
        date(2026, 12, 17),
        date(2026, 12, 24),
        source,
    )
    return price_offer(offer, use_app_price=True, department="fruits-and-vegetables")


def dish(*ingredients: Ingredient, name: str = "Ret", servings: float = 1.0) -> Dish:
    return Dish(name, 30, "", tuple(ingredients), ("x",), servings)


# --- skøn over normalpriser ------------------------------------------------------


def test_estimate_scales_with_the_amount():
    book = PriceBook()
    small = book.estimate("hakket oksekød", 0.3, "kg")
    big = book.estimate("hakket oksekød", 2.0, "kg")
    assert small.source == big.source == "reference"
    assert big.price == pytest.approx(small.price * 2.0 / 0.3, rel=0.01)
    assert big.price > 150  # 2 kg oksekød er ikke 45 kr.


def test_estimate_converts_pieces_and_kilos():
    book = PriceBook()
    # løg står pr. kg i tabellen; 3 løg à ca. 150 g
    assert book.estimate("løg", 3, "stk").price == pytest.approx(max(MIN_PRICE, 3 * 0.15 * 12))
    # æg står pr. stk
    assert book.estimate("æg", 10, "stk").price == pytest.approx(25.0)
    # flertal, adjektiver og stavemåder findes også
    assert reference_price("røde peberfrugter") == reference_price("peberfrugter")
    assert reference_price("Hakkede Tomater (dåse)") == reference_price("hakkede tomater")


def test_unknown_items_cost_at_least_a_typical_package():
    book = PriceBook()
    tiny = book.estimate("ukendt krydderurt", 0.02, "kg", "produce")
    assert tiny.source == "aisle"
    assert tiny.price == 15.0  # en pakke koster noget, selv om man kun bruger lidt
    assert book.estimate("ukendt ting", None, None, "meat_fish").source == "typical"
    assert book.estimate("ukendt ting", 0, "kg").source == "typical"


def test_memory_prefers_regular_prices_and_marks_up_offers():
    book = PriceBook()
    book.observe({"gulerødder": [priced("rema", "Gulerødder", 8.0)]}, TODAY)
    assert book.remembered("gulerødder") == (pytest.approx(8.0 * OFFER_MARKUP), "kg")
    book.observe(
        {
            "gulerødder": [
                priced("rema", "Gulerødder", 14.0, "business_product"),
                priced("foetex", "Gulerødder", 11.0, "business_product"),
            ]
        },
        TODAY,
    )
    assert book.remembered("gulerødder") == (11.0, "kg")  # billigste faste pris
    est = book.estimate("Gulerødder", 2.0, "kg")
    assert est.source == "memory" and est.price == 22.0
    entry = book.seen["gulerødder"]
    assert entry.store == "FOETEX" and entry.offer == 8.0


def test_memory_forgets_old_prices_and_survives_a_round_trip():
    book = PriceBook()
    book.observe({"laks": [priced("rema", "Laks", 150.0, "business_product")]}, TODAY)
    again = PriceBook.from_dict(book.to_dict())
    assert again.remembered("laks") == (150.0, "kg")
    again.today = TODAY + timedelta(days=400)
    assert again.remembered("laks") is None
    again.prune(TODAY + timedelta(days=400))
    assert again.seen == {}
    # Rod i gemte data må ikke vælte noget
    broken = PriceBook.from_dict({"x": {"unit": "kg", "regular": "abc", "regular_seen": "nej"}})
    assert broken.remembered("x") is None
    assert PriceBook.from_dict(None).seen == {}


def test_observe_ignores_unusable_offers():
    book = PriceBook()
    bad = priced("rema", "Laks", 0.0)
    assert book.observe({"laks": [bad]}, TODAY) == 0
    assert book.observe({"laks": []}, TODAY) == 0


def test_shopping_list_items_without_price_get_a_guess():
    shopping = build_shopping_list(
        # 800 g er en hel bakke, så der købes præcis det, menuen bruger.
        [dish(Ingredient("hakket oksekød", 800, "g"), Ingredient("trøffel", 10, "g"))],
        1.0,
        Pantry(),
        {},
    )
    meat = next(i for i in shopping.items if i.name == "hakket oksekød")
    assert meat.price is None and meat.guess == pytest.approx(76.0)
    assert meat.guess_source == "reference"
    assert shopping.guessed_total == pytest.approx(76.0 + 20.0)
    # og det gemmes
    again = ShoppingList.from_list(shopping.to_list())
    assert again.guessed_total == shopping.guessed_total
    # ældre lister uden skøn bruger stadig det faste beløb
    old = ShoppingItem.from_dict({"name": "laks", "amount": 1.0, "unit": "kg", "display": "laks"})
    assert old.guess is None and ShoppingList([old]).guessed_total == 45.0


def test_the_price_book_reaches_dish_prices():
    book = PriceBook()
    book.observe({"hakket oksekød": [priced("rema", "Oksekød", 70.0, "business_product")]}, TODAY)
    cost = price_dishes([dish(Ingredient("hakket oksekød", 450, "g"))], 1.0, Pantry(), {})["Ret"]
    remembered = price_dishes(
        [dish(Ingredient("hakket oksekød", 450, "g"))], 1.0, Pantry(), {}, prices=book
    )["Ret"]
    assert cost.estimated == pytest.approx(42.75)
    assert remembered.estimated == pytest.approx(31.5)


# --- ekstra opslag efter normalpriser -----------------------------------------


class SortingProvider(FakeProvider):
    """Butikkens faste pris på gulerødder kommer kun med, når de billigste vises først."""

    def __init__(self) -> None:
        super().__init__()
        self.sorts: list[str | None] = []

    async def search_offers(
        self, location, business_ids, queries, department, limit=24, *, sort=None
    ):
        self.sorts.append(sort)
        found = await super().search_offers(location, business_ids, queries, department, limit)
        if sort == "unit_price_asc" and business_ids:
            regular = Offer(
                "carrots-regular",
                "Danske gulerødder",
                "1 kg",
                business_ids[0],
                "Kæden",
                12.0,
                None,
                12.0,
                "kilogram",
                None,
                None,
                "business_product",
            )
            for query in queries:
                if "gulerød" in query:
                    found.setdefault(query, []).append(regular)
        return found


async def test_items_without_offers_are_looked_up_again_cheapest_first(family):
    provider = SortingProvider()
    carrots = [{"name": "gulerødder", "amount": 800, "unit": "g"}]
    ai = FakeAI([dish_json("Gulerodssuppe", ingredients=carrots)])
    book = PriceBook()
    outcome = await make_plan(
        ask=ai,
        provider=provider,
        location=Location(near="Odense"),
        persons=family,
        pantry=Pantry(),
        history=History(),
        settings=PlanSettings(dinners=1, radius_km=2),
        today=TODAY,
        prices=book,
    )
    assert "unit_price_asc" in provider.sorts
    item = next(i for i in outcome.shopping.items if i.name == "gulerødder")
    assert item.price is not None and not item.on_offer  # butikkens faste pris
    assert item.offer_ends is None
    assert book.seen["gulerødder"].regular == 12.0


async def test_offerbook_passes_the_sort_on():
    provider = SortingProvider()
    book = OfferBook(provider, Location(near="x"), ["b"], TODAY)
    await book.lookup(["kartofler"], cheapest_first=True)
    await book.lookup(["kartofler"])
    assert provider.sorts == ["unit_price_asc", None]


# --- hvornår tilbuddet slutter -------------------------------------------------------


def test_offer_end_text():
    thursday = date(2026, 12, 24)
    assert offer_end_text(thursday, None, "da") == "tilbud til og med tor. 24.12"
    assert offer_end_text(thursday, None, "da", short=True) == "tilbud t.o.m. tor. 24.12"
    assert offer_end_text(thursday, None, "en") == "offer until Thu 24.12"
    assert offer_end_text(thursday, thursday, "da") == "tilbuddet slutter i dag"
    assert (
        offer_end_text(thursday, thursday - timedelta(days=1), "da") == "tilbuddet slutter i morgen"
    )
    assert offer_end_text(thursday, thursday + timedelta(days=1), "da").startswith(
        "tilbuddet sluttede"
    )
    assert offer_end_text(None, TODAY) == ""


def test_only_offers_from_publications_have_an_end_date():
    on_offer = ShoppingItem("laks", 1, "kg", "laks", on_offer=True, valid_until=date(2026, 12, 24))
    regular = ShoppingItem("laks", 1, "kg", "laks", on_offer=False, valid_until=date(2027, 6, 30))
    assert on_offer.offer_ends == date(2026, 12, 24)
    assert regular.offer_ends is None


def test_mirror_text_includes_the_end_date():
    assert mirror_text("500 g laks", "REMA 1000", "tilbud t.o.m. tor. 24.12") == (
        "500 g laks (REMA 1000, tilbud t.o.m. tor. 24.12)"
    )
    assert mirror_text("Mælk", "", "") == "Mælk"
    assert mirror_text("Mælk", "", "tilbud t.o.m. tor. 24.12") == "Mælk (tilbud t.o.m. tor. 24.12)"


# --- økonomi ---------------------------------------------------------------------------


def test_purchases_count_once_and_can_be_undone():
    ledger = Ledger()
    p = Purchase("m|1", TODAY, "laks", 50.0, "REMA", estimated=False)
    assert ledger.record_purchase(p)
    assert not ledger.record_purchase(p)  # samme vare igen
    assert not ledger.record_purchase(Purchase("m|2", TODAY, "x", 0.0))  # gratis tæller ikke
    assert ledger.spent_between(TODAY, TODAY) == (50.0, 0.0, 50.0)
    assert ledger.forget_purchase("m|1")
    assert ledger.spent_between(TODAY, TODAY)[0] == 0.0


def test_a_week_with_receipts_counts_with_the_receipts():
    ledger = Ledger()
    monday = date(2026, 12, 7)
    ledger.record_purchase(Purchase("a", monday, "laks", 80.0))
    ledger.record_purchase(Purchase("b", monday + timedelta(days=7), "kød", 120.0))
    ledger.add_receipt(monday + timedelta(days=1), 450.0, "REMA")  # uge 50 har kvittering
    first, last = month_bounds(monday)
    total, actual, estimated = ledger.spent_between(first, last)
    assert (actual, estimated) == (450.0, 120.0)
    assert total == 570.0
    weeks = {w["week"]: w for w in ledger.weeks(first, last)}
    assert weeks["2026-W50"]["source"] == "actual"
    assert weeks["2026-W51"]["source"] == "estimated"
    assert weeks["2026-W49"]["from"] == "2026-12-01"  # ugen starter i november


def test_summary_with_budget():
    ledger = Ledger()
    ledger.add_receipt(TODAY, 3000.0)
    data = ledger.summary(TODAY, budget=3400.0, planned=500.0)
    assert data["spent"] == 3000.0 and data["remaining"] == 400.0
    assert data["after_list"] == -100.0 and data["status"] == "tight"
    assert data["days_left"] == 11 and data["per_day_left"] == pytest.approx(400 / 11, abs=0.01)
    over = Ledger()
    over.add_receipt(TODAY, 3500.0)
    assert over.summary(TODAY, budget=3400.0)["status"] == "over"
    assert Ledger().summary(TODAY)["budget"] is None
    assert "remaining" not in Ledger().summary(TODAY)


def test_receipts_validate_and_can_be_removed():
    ledger = Ledger()
    with pytest.raises(ValueError):
        ledger.add_receipt(TODAY, 0)
    with pytest.raises(ValueError):
        ledger.add_receipt(TODAY, -5)
    r = ledger.add_receipt(TODAY, 1e9)  # tastefejl: lægges ikke ind som en milliard
    assert r.amount == 100_000.0
    assert ledger.remove_receipt(r.id)
    assert not ledger.remove_receipt(r.id)


def test_ledger_round_trip_prune_and_bad_data():
    ledger = Ledger()
    ledger.record_purchase(Purchase("a", TODAY, "laks", 50.0))
    ledger.add_receipt(TODAY, 100.0, "Netto", "jul")
    ledger.record_meal(MealCost(TODAY, "Suppe", 40.0, 4.0, 0.25))
    again = Ledger.from_dict(ledger.to_dict())
    assert again.to_dict() == ledger.to_dict()
    assert again.meal_on(TODAY).per_portion == 10.0
    again.prune(TODAY + timedelta(days=500))
    assert again.to_dict() == {"purchases": [], "receipts": [], "meals": []}
    broken = Ledger.from_dict(
        {
            "purchases": [{"id": "x", "day": "nej"}, "rod", {"day": "2026-12-01"}],
            "receipts": [{"day": "2026-12-01", "amount": "NaN"}],
            "meals": [{"day": "2026-12-01", "portions": "x"}],
        }
    )
    assert broken.purchases == {}
    assert broken.receipts[0].amount == 0.0
    assert broken.meals["2026-12-01"].portions == 0.0
    assert Ledger.from_dict(None).to_dict() == {"purchases": [], "receipts": [], "meals": []}


def test_meal_price_uses_list_prices_then_estimates():
    meal = dish(
        Ingredient("laks", 400, "g"),
        Ingredient("kartofler", 800, "g"),
        Ingredient("salt", 1, "tsk"),
        Ingredient("olivenolie", 2, "spsk"),
        servings=4.0,
    )
    shopping = ShoppingList(
        [ShoppingItem("laks", 0.8, "kg", "800 g laks", price=120.0, on_offer=True)]
    )
    cost, guessed = price_meal(meal, 4.0, shopping, PriceBook())
    # laks: 120 kr. for 0,8 kg -> 60 kr. for 0,4 kg; kartofler: 0,8 kg à 15 kr. = 12 kr.
    assert cost == pytest.approx(72.0)
    assert guessed == pytest.approx(12 / 72, abs=0.001)
    # dobbelt så mange portioner koster dobbelt
    assert price_meal(meal, 8.0, shopping, PriceBook())[0] == pytest.approx(144.0)
    assert price_meal(meal, 0.0, shopping, PriceBook()) == (0.0, 0.0)


# --- lager, der udløber ------------------------------------------------------------------


def test_pantry_expiring():
    pantry = Pantry(
        [
            PantryItem("mælk", 1, "l", expires=TODAY + timedelta(days=1)),
            PantryItem("fløde", 0.25, "l", expires=TODAY - timedelta(days=1)),
            PantryItem("ost", 0.3, "kg", expires=TODAY + timedelta(days=10)),
            PantryItem("rugbrød"),
        ]
    )
    assert [i.name for i in pantry.expiring(TODAY, 2)] == ["fløde", "mælk"]
    assert [i.name for i in pantry.expiring(TODAY, 0)] == ["fløde"]
    assert pantry.expiring(TODAY, -1) == []


async def test_refresh_keeps_working_with_a_price_book(family):
    current = [PlannedDinner(TODAY, dish(Ingredient("kartofler", 500, "g"), name="Kartofler"))]
    book = PriceBook()
    outcome = await refresh_menu(
        provider=FakeProvider(),
        location=Location(near="Odense"),
        persons=family,
        pantry=Pantry(),
        settings=PlanSettings(dinners=1, radius_km=2),
        today=TODAY,
        current=current,
        prices=book,
    )
    assert outcome.shopping.items
    assert book.seen  # de priser, der blev set, er husket


# --- 0.10.1: butikker under kvitteringer -------------------------------------------------


def test_receipts_by_store_in_the_month():
    ledger = Ledger()
    ledger.add_receipt(TODAY, 100.0, "Netto")
    ledger.add_receipt(TODAY, 250.0, "REMA 1000")
    ledger.add_receipt(TODAY, 50.0, "Netto")
    ledger.add_receipt(TODAY, 20.0)
    ledger.add_receipt(TODAY - timedelta(days=40), 999.0, "Lidl")  # sidste måned
    data = ledger.summary(TODAY)
    assert data["receipts_by_store"] == {"REMA 1000": 250.0, "Netto": 150.0, "": 20.0}
    assert list(data["receipts_by_store"]) == ["REMA 1000", "Netto", ""]
