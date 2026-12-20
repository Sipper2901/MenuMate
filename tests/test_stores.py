"""Butiksvalg: højst X butikker og faste butikker."""

from datetime import date

import pytest

from engine.ai_output import Dish, Ingredient
from engine.geo import Location, NearbyChain
from engine.history import History
from engine.models import Business, Offer, Person, Sex
from engine.pantry import Pantry
from engine.savings import DishCost, choose_cheapest, price_dishes
from engine.service import PlanSettings, make_plan, replace_dishes
from engine.shopping import Need, build_shopping_list, choose_offer
from engine.stores import (
    COMMON_CHAINS,
    clean_favorites,
    plan_stores,
    same_store,
    store_choices,
)
from engine.units import price_offer

from .fakes import FakeAI, StoreProvider, dish_json

TODAY = date(2026, 12, 20)
HOME = Location(latitude=56.1285, longitude=10.1168)
PERSONS = [
    Person("a", "Far", Sex.MALE, 40, TODAY),
    Person("b", "Mor", Sex.FEMALE, 38, TODAY),
]


def chain(business_id: str, name: str, distance: float) -> NearbyChain:
    return NearbyChain(Business(business_id, name), None, distance)


CHAIN_LIST = [chain("n1", "Netto", 0.5), chain("r1", "REMA 1000", 1.0), chain("l1", "Lidl", 2.0)]


# --- navne --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("wanted", "actual", "expected"),
    [
        ("Netto", "Netto", True),
        ("netto", "NETTO", True),
        ("Rema", "REMA 1000", True),
        ("rema1000", "REMA 1000", True),
        ("Lidl", "Netto", False),
        ("", "Netto", False),
        ("fa", "fakta", False),  # for kort til at passe på dele af et navn
        ("365", "365discount", True),
    ],
)
def test_same_store(wanted, actual, expected):
    assert same_store(wanted, actual) is expected


def test_clean_favorites_removes_blanks_and_duplicates():
    assert clean_favorites([" Netto ", "netto", "", "Lidl"]) == ("Netto", "Lidl")
    assert clean_favorites(None) == ()


def test_store_choices_put_known_chains_first_without_duplicates():
    names = store_choices(["REMA 1000", "Min lokale købmand"])
    assert names[:2] == ["REMA 1000", "Min lokale købmand"]
    assert "Netto" in names
    assert sum(same_store("Rema 1000", n) for n in names) == 1
    assert len(names) == len(set(names))
    assert set(COMMON_CHAINS) - {"REMA 1000"} <= set(names)


# --- valg af butikker -----------------------------------------------------------


def test_no_limit_and_no_favorites_changes_nothing():
    plan = plan_stores(CHAIN_LIST, [], [], 0)
    assert plan.allowed_ids == ("n1", "r1", "l1")
    assert not plan.restricted
    assert plan.notes == ()


def test_limit_picks_the_chains_with_the_cheapest_items():
    prices = [
        {"n1": 10.0, "r1": 20.0, "l1": 11.0},
        {"n1": 30.0, "r1": 50.0, "l1": 31.0},
        {"r1": 5.0},
    ]
    plan = plan_stores(CHAIN_LIST, prices, [], 2)
    assert plan.restricted
    assert set(plan.allowed_ids) == {"n1", "r1"}
    assert plan.notes and plan.notes[0].startswith("Indkøb i 2 butikker")


def test_favorites_are_always_included():
    prices = [{"n1": 10.0, "r1": 12.0, "l1": 40.0}] * 3
    plan = plan_stores(CHAIN_LIST, prices, ["lidl"], 2)
    assert "l1" in plan.allowed_ids
    assert plan.favorite_ids == ("l1",)
    assert plan.favorite_names == ("Lidl",)
    assert len(plan.allowed_ids) == 2
    assert "Lidl (fast)" in plan.notes[0]


def test_one_store_means_only_the_favorite():
    plan = plan_stores(CHAIN_LIST, [{"n1": 1.0}], ["REMA"], 1)
    assert plan.allowed_ids == ("r1",)


def test_favorites_without_a_limit_only_get_a_note():
    plan = plan_stores(CHAIN_LIST, [], ["Netto"], 0)
    assert plan.allowed_ids == ("n1", "r1", "l1")
    assert plan.favorite_ids == ("n1",)
    assert plan.notes == ("Faste butikker: Netto",)


def test_unknown_favorite_is_skipped_with_a_note():
    plan = plan_stores(CHAIN_LIST, [], ["Irma", "Netto"], 0)
    assert plan.favorite_ids == ("n1",)
    assert any("Irma" in n for n in plan.notes)


def test_limit_below_the_number_of_favorites_is_raised():
    plan = plan_stores(CHAIN_LIST, [], ["Netto", "Lidl"], 1)
    assert set(plan.allowed_ids) == {"n1", "l1"}
    assert any("højst 1" in n for n in plan.notes)


def test_limit_without_prices_picks_the_nearest_chains():
    plan = plan_stores(CHAIN_LIST, [], [], 2)
    assert plan.allowed_ids == ("n1", "r1")


def test_many_chains_are_handled_with_the_greedy_fallback(monkeypatch):
    import engine.stores as stores

    monkeypatch.setattr(stores, "_MAX_COMBINATIONS", 1)
    chains = [chain(f"c{i}", f"Kæde {i}", float(i)) for i in range(8)]
    prices = [{f"c{i}": 10.0 + i for i in range(8)}]
    plan = plan_stores(chains, prices, ["Kæde 7"], 3)
    assert len(plan.allowed_ids) == 3
    assert "c7" in plan.allowed_ids
    assert "c0" in plan.allowed_ids  # den billigste af resten


# --- faste butikkers tilbud vinder inden for en margin ----------------------------


def priced(business_id: str, price: float):
    offer = Offer(
        f"o-{business_id}",
        "Kartofler 1 kg",
        "",
        business_id,
        business_id.upper(),
        price,
        None,
        price,
        "kilogram",
        date(2026, 12, 17),
        date(2026, 12, 27),
        "publication",
    )
    return price_offer(offer, use_app_price=True, department="fruits-and-vegetables")


def test_favorite_wins_inside_the_margin_but_not_outside():
    need = Need("kartofler", 1.0, "kg")
    cheap, near, far = priced("a", 10.0), priced("fav", 11.5), priced("fav", 13.0)
    assert choose_offer(need, [cheap, near], prefer=frozenset({"fav"}))[0] is near
    assert choose_offer(need, [cheap, far], prefer=frozenset({"fav"}))[0] is cheap
    assert choose_offer(need, [cheap, near])[0] is cheap  # uden faste butikker som før


def test_shopping_list_uses_the_favorite_when_it_is_close():
    dish = Dish("Kartoffelret", 30, "", (Ingredient("kartofler", 1000.0, "g"),), ("x",), 1.0)
    offers = {"kartofler": [priced("a", 10.0), priced("fav", 11.0)]}
    plain = build_shopping_list([dish], 1.0, Pantry(), offers)
    with_favorite = build_shopping_list([dish], 1.0, Pantry(), offers, prefer=frozenset({"fav"}))
    assert plain.items[0].business_id == "a"
    assert with_favorite.items[0].business_id == "fav"


# --- sparemodus vælger retter, der bruger den faste butiks tilbud -------------------


def dish_with(name: str, *ingredients: str) -> Dish:
    return Dish(name, 30, "", tuple(Ingredient(i, 500.0, "g") for i in ingredients), ("x",), 4.0)


def cost(name: str, estimated: float, **stores: int) -> DishCost:
    return DishCost(name, estimated, 0, estimated, store_items=tuple(stores.items()))


def test_choose_cheapest_swaps_in_dishes_from_the_favorite_store():
    dishes = [
        dish_with("A", "ris"),
        dish_with("B", "pasta"),
        dish_with("C", "laks"),
        dish_with("D", "kylling"),
        dish_with("E", "tomater"),
    ]
    costs = {
        "A": cost("A", 10, Netto=2),
        "B": cost("B", 11, Netto=2),
        "C": cost("C", 12, Netto=2),
        "D": cost("D", 30, Lidl=3),
        "E": cost("E", 35, Lidl=1),
    }
    assert [d.name for d in choose_cheapest(dishes, costs, 3)] == ["A", "B", "C"]
    chosen = [d.name for d in choose_cheapest(dishes, costs, 3, favorites=("Lidl",))]
    assert "D" in chosen
    assert len(chosen) == 3
    assert "C" not in chosen  # den dyreste af de billige må vige


def test_choose_cheapest_keeps_the_cheapest_when_the_favorite_is_already_covered():
    dishes = [dish_with("A", "ris"), dish_with("B", "pasta"), dish_with("C", "laks")]
    costs = {
        "A": cost("A", 10, Lidl=3),
        "B": cost("B", 11, Netto=2),
        "C": cost("C", 40, Lidl=3),
    }
    chosen = [d.name for d in choose_cheapest(dishes, costs, 2, favorites=("Lidl",))]
    assert chosen == ["A", "B"]


def test_choose_cheapest_gives_up_quietly_when_no_dish_uses_the_favorite():
    dishes = [dish_with("A", "ris"), dish_with("B", "pasta"), dish_with("C", "laks")]
    costs = {n: cost(n, 10 + i, Netto=2) for i, n in enumerate("ABC")}
    chosen = [d.name for d in choose_cheapest(dishes, costs, 2, favorites=("Lidl",))]
    assert chosen == ["A", "B"]


def test_dish_cost_keeps_items_per_store_and_reads_old_data():
    original = cost("A", 10, Netto=2, Lidl=1)
    assert DishCost.from_dict(original.to_dict()) == original
    assert original.items_at("lidl") == 1
    old = {"name": "Gammel", "cost": 5, "unpriced": 0, "estimated": 5}
    assert DishCost.from_dict(old).store_items == ()


def test_price_dishes_counts_items_per_store():
    dish = Dish(
        "Kartofler og løg",
        30,
        "",
        (Ingredient("kartofler", 1000.0, "g"), Ingredient("løg", 500.0, "g")),
        ("x",),
        1.0,
    )
    offers = {"kartofler": [priced("a", 10.0)], "løg": [priced("a", 8.0)]}
    costs = price_dishes([dish], 1.0, Pantry(), offers)
    assert dict(costs[dish.name].store_items) == {"A": 2}


# --- hele forløbet ------------------------------------------------------------------

# kr. pr. kg for ingredienserne i testretterne
QUERIES = (
    "kartofler",
    "gulerødder",
    "løg",
    "pasta",
    "ris",
    "kyllingebryst",
    "hakket oksekød",
    "broccoli",
)
PRICES = {
    "n1": dict(zip(QUERIES, (8.0, 9.0, 7.0, 12.0, 14.0, 60.0, 70.0, 20.0), strict=True)),
    "r1": dict(zip(QUERIES, (9.0, 8.0, 8.0, 11.0, 13.0, 62.0, 72.0, 22.0), strict=True)),
    "l1": dict(zip(QUERIES, (9.5, 9.5, 9.0, 13.0, 15.0, 65.0, 75.0, 24.0), strict=True)),
    "f1": dict(zip(QUERIES, (20.0, 20.0, 20.0, 25.0, 25.0, 90.0, 95.0, 40.0), strict=True)),
}

MENU = [
    dish_json(
        "Kyllingegryde",
        ingredients=[
            {"name": "kyllingebryst", "amount": 600, "unit": "g"},
            {"name": "gulerødder", "amount": 400, "unit": "g"},
            {"name": "ris", "amount": 300, "unit": "g"},
        ],
    ),
    dish_json(
        "Pasta med kød",
        ingredients=[
            {"name": "hakket oksekød", "amount": 500, "unit": "g"},
            {"name": "pasta", "amount": 400, "unit": "g"},
            {"name": "løg", "amount": 300, "unit": "g"},
        ],
    ),
    dish_json(
        "Ovnkartofler",
        ingredients=[
            {"name": "kartofler", "amount": 1000, "unit": "g"},
            {"name": "broccoli", "amount": 400, "unit": "g"},
            {"name": "løg", "amount": 200, "unit": "g"},
        ],
    ),
]


def store_names(outcome) -> set[str]:
    return {i.store for i in outcome.shopping.to_buy if i.store}


async def run(settings: PlanSettings, ai: FakeAI | None = None, provider=None):
    provider = provider or StoreProvider(PRICES)
    ai = ai or FakeAI(MENU, per_call=3)
    outcome = await make_plan(
        ask=ai,
        provider=provider,
        location=HOME,
        persons=PERSONS,
        pantry=Pantry(),
        history=History(),
        settings=settings,
        today=TODAY,
    )
    return outcome, provider, ai


async def test_without_limit_the_list_may_use_all_stores():
    outcome, _, _ = await run(PlanSettings(dinners=3))
    assert len(store_names(outcome)) >= 2
    assert not any(n.startswith("Indkøb i") for n in outcome.notes)


async def test_limit_keeps_the_whole_list_inside_the_chosen_stores():
    outcome, provider, ai = await run(PlanSettings(dinners=3, max_stores=2))
    names = store_names(outcome)
    assert len(names) <= 2
    assert any(n.startswith("Indkøb i 2 butikker") for n in outcome.notes)
    # Efter de første opslag til ugens billige varer slås der kun op i de to valgte kæder.
    lookups = provider.search_calls[4:]
    assert lookups
    assert all(len(call["business_ids"]) == 2 for call in lookups)
    assert "Hele ugens indkøb skal kunne klares i disse butikker" in ai.prompts[0]


async def test_one_store_gives_one_store():
    outcome, _, _ = await run(PlanSettings(dinners=3, max_stores=1))
    assert len(store_names(outcome)) == 1


async def test_favorite_store_is_used_even_if_it_is_a_little_dearer():
    outcome, _, ai = await run(PlanSettings(dinners=3, favorite_stores=("Lidl",)))
    lidl_items = [i for i in outcome.shopping.to_buy if i.store == "Lidl"]
    assert len(lidl_items) >= 2
    assert "Lidl" in ai.prompts[0]
    assert "Husstanden handler altid i Lidl" in ai.prompts[0]
    assert "Faste butikker: Lidl" in outcome.notes


async def test_favorite_with_a_limit_is_always_among_the_stores():
    outcome, _, _ = await run(PlanSettings(dinners=3, max_stores=2, favorite_stores=("føtex",)))
    assert "føtex" in store_names(outcome)  # føtex er dyr, men fast
    assert len(store_names(outcome)) <= 2
    assert any("føtex (fast)" in n for n in outcome.notes)


async def test_two_favorites_and_a_limit_of_two_give_exactly_those():
    settings = PlanSettings(dinners=3, max_stores=2, favorite_stores=("Lidl", "Netto"))
    outcome, _, _ = await run(settings)
    assert store_names(outcome) <= {"Lidl", "Netto"}


async def test_favorite_without_offers_is_reported():
    prices = {k: v for k, v in PRICES.items()}
    prices["l1"] = {"hakket oksekød": 70.0}  # Lidl har kun én vare, som menuen ikke bruger
    menu = [MENU[0], MENU[2], MENU[0] | {"name": "Kyllingesuppe"}]
    outcome, _, _ = await run(
        PlanSettings(dinners=2, favorite_stores=("Lidl",)),
        FakeAI(menu, per_call=3),
        StoreProvider(prices),
    )
    assert any("Lidl" in n and "tilbud" in n for n in outcome.notes)


async def test_favorite_outside_the_radius_is_skipped_with_a_note():
    outcome, _, _ = await run(PlanSettings(dinners=3, favorite_stores=("Irma",)))
    assert any("Irma" in n for n in outcome.notes)


async def test_saving_mode_picks_dishes_that_use_the_favorite_store():
    # Lidl er kun billigst på pasta og kød. Uden fast butik vinder de billigste retter.
    pool = [
        dish_json(
            f"Ris og kylling {i}",
            ingredients=[
                {"name": "kyllingebryst", "amount": 100 * (i + 1), "unit": "g"},
                {"name": "ris", "amount": 100, "unit": "g"},
            ],
        )
        for i in range(4)
    ] + [
        dish_json(
            f"Lidl-pasta {i}",
            ingredients=[
                {"name": "pasta", "amount": 700 + 100 * i, "unit": "g"},
                {"name": "hakket oksekød", "amount": 700 + 100 * i, "unit": "g"},
            ],
        )
        for i in range(2)
    ]
    prices = {
        "n1": {"kyllingebryst": 20.0, "ris": 10.0, "pasta": 40.0, "hakket oksekød": 90.0},
        "l1": {"kyllingebryst": 24.0, "ris": 12.0, "pasta": 36.0, "hakket oksekød": 80.0},
    }
    chains = {k: v for k, v in CHAINS_TWO.items()}
    base = PlanSettings(dinners=3, pool_factor=2)
    plain, _, _ = await run(base, FakeAI(pool, per_call=6), StoreProvider(prices, chains))
    fav, _, _ = await run(
        PlanSettings(dinners=3, pool_factor=2, favorite_stores=("Lidl",)),
        FakeAI(pool, per_call=6),
        StoreProvider(prices, chains),
    )
    plain_lidl = sum(1 for i in plain.shopping.to_buy if i.store == "Lidl")
    fav_lidl = sum(1 for i in fav.shopping.to_buy if i.store == "Lidl")
    assert fav_lidl >= 2
    assert fav_lidl >= plain_lidl


CHAINS_TWO = {"n1": ("Netto", 56.130, 10.120), "l1": ("Lidl", 56.135, 10.125)}


async def test_replace_keeps_the_store_choice():
    settings = PlanSettings(dinners=3, max_stores=2, favorite_stores=("Lidl",))
    outcome, provider, _ = await run(settings)
    extra = [
        dish_json(
            "Kartoffelgratin",
            ingredients=[
                {"name": "kartofler", "amount": 900, "unit": "g"},
                {"name": "løg", "amount": 200, "unit": "g"},
            ],
        )
    ]
    replaced = await replace_dishes(
        ask=FakeAI(extra, per_call=3),
        provider=provider,
        location=HOME,
        persons=PERSONS,
        pantry=Pantry(),
        history=History(),
        settings=settings,
        today=TODAY,
        current=outcome.dinners,
        days=[outcome.dinners[0].day],
    )
    assert len(store_names(replaced)) <= 2
    assert "Lidl" in store_names(replaced)
