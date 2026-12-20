"""Sparemodus, kostønsker, voksen/barn og udskiftning af retter."""

from datetime import date, timedelta

import pytest

from engine.ai_output import Dish, Ingredient
from engine.diet import Diet, Spice, prompt_lines, valid_diets, valid_spice, violation
from engine.geo import Location
from engine.history import History
from engine.models import Kind, Person, Sex
from engine.pantry import Pantry
from engine.planner import PlanRequest, build_prompt, generate_dishes
from engine.portions import household_portions
from engine.savings import DishCost, choose_cheapest, main_ingredient, price_dishes
from engine.service import PlanError, PlanSettings, make_plan, replace_dishes

from .fakes import FakeAI, FakeProvider, dish_json

TODAY = date(2026, 12, 20)
HOME = Location(latitude=56.1285, longitude=10.1168)
NAMES = ["Lasagne", "Wok med grønt", "Kyllingesalat", "Tacos", "Fiskefrikadeller", "Gullasch",
         "Pitabrød med falafel", "Boller i karry"]  # fmt: skip


def dish(name: str, *ingredients: str, minutes: int = 30) -> Dish:
    return Dish(
        name,
        minutes,
        "",
        tuple(Ingredient(i, 500.0, "g") for i in ingredients),
        ("trin",),
    )


# --- voksen eller barn ------------------------------------------------------


def test_kind_overrules_age():
    asof = date(2026, 12, 20)
    teen = Person("t", "Alma", Sex.FEMALE, 15, asof)
    assert not teen.is_adult_on(asof)
    assert Person("t", "Alma", Sex.FEMALE, 15, asof, Kind.ADULT).is_adult_on(asof)
    assert not Person("t", "Alma", Sex.FEMALE, 40, asof, Kind.CHILD).is_adult_on(asof)


def test_kind_is_saved_and_old_data_still_loads():
    asof = date(2026, 12, 20)
    adult_teen = Person("t", "Alma", Sex.FEMALE, 15, asof, Kind.ADULT)
    assert Person.from_dict(adult_teen.to_dict()) == adult_teen
    old = {"id": "x", "name": "Gammel", "sex": "male", "age": 9, "age_as_of": "2026-01-01"}
    assert Person.from_dict(old).kind is None
    assert "kind" not in Person.from_dict(old).to_dict()


def test_teenager_chosen_as_adult_counts_as_adult_with_full_portion():
    asof = date(2026, 12, 20)
    as_child = Person("t", "Alma", Sex.FEMALE, 15, asof)
    as_adult = Person("t", "Alma", Sex.FEMALE, 15, asof, Kind.ADULT)
    child_portions = household_portions([as_child], asof)
    adult_portions = household_portions([as_adult], asof)
    assert (child_portions.adults, child_portions.children) == (0, 1)
    assert (adult_portions.adults, adult_portions.children) == (1, 0)
    assert adult_portions.people[0].is_adult
    assert adult_portions.people[0].factor >= child_portions.people[0].factor
    # En voksenportion er mindst en almindelig voksens
    assert adult_portions.people[0].kcal_day >= 2100


async def test_prompt_counts_a_teenager_chosen_as_adult_as_adult():
    asof = date(2026, 12, 20)
    persons = [
        Person("a", "Far", Sex.MALE, 40, asof),
        Person("b", "Alma", Sex.FEMALE, 15, asof, Kind.ADULT),
        Person("c", "Emil", Sex.MALE, 7, asof),
    ]
    ai = FakeAI([dish_json("Suppe")])
    await make_plan(
        ask=ai,
        provider=FakeProvider(),
        location=HOME,
        persons=persons,
        pantry=Pantry(),
        history=History(),
        settings=PlanSettings(dinners=1, radius_km=2),
        today=TODAY,
    )
    assert "2 voksne og 1 barn i alderen 7 år" in ai.prompts[0]


# --- kost og krydderi ---------------------------------------------------------


@pytest.mark.parametrize(
    ("diets", "ingredients", "expected"),
    [
        (["vegetarian"], ["bønnebøf", "hønseæg", "revet ost"], None),
        (["vegetarian"], ["kyllingebryst"], "ikke vegetarisk"),
        (["vegetarian"], ["hakket kød"], "ikke vegetarisk"),
        (["vegetarian"], ["laks"], "ikke vegetarisk"),
        (["vegetarian"], ["linsefrikadeller", "kartofler"], None),
        (["vegan"], ["hønseæg"], "ikke vegansk"),
        (["vegan"], ["mozzarella"], "ikke vegansk"),
        (["vegan"], ["kokosmælk", "linser", "peanutsmør", "ægte vanilje"], None),
        (["no_pork"], ["svinekød"], "svinekød"),
        (["no_pork"], ["kyllingebryst"], None),
        (["low_fat", "high_protein"], ["kyllingebryst"], None),
        ([], ["kyllingebryst"], None),
    ],
)
def test_diet_check_is_done_in_code(diets, ingredients, expected):
    problem = violation(dish("Test", *ingredients), diets)
    if expected is None:
        assert problem is None
    else:
        assert problem and expected in problem


def test_spice_and_diet_helpers():
    assert valid_diets(["vegan", "nonsens", "low_fat", "vegan"]) == ("low_fat", "vegan")
    assert valid_spice("hot") == "hot" and valid_spice("noget andet") == "none"
    lines = prompt_lines(["kid_friendly"], Spice.HOT, has_children=True)
    text = " ".join(lines)
    assert "børnevenlige" in text and "stærk" in text and "tilsættes ved bordet" in text
    assert "ikke være krydret" in " ".join(prompt_lines([], "none"))


def test_prompt_contains_diet_and_spice():
    request = PlanRequest(
        diets=(Diet.VEGETARIAN, Diet.HIGH_PROTEIN, Diet.KID_FRIENDLY),
        spice="mild",
        children_ages=(5,),
    )
    prompt = build_prompt(request, 3, avoid=[], already=[])
    assert "vegetariske" in prompt and "højt proteinindhold" in prompt
    assert "børnevenlige" in prompt and "mild" in prompt
    assert "variere i grønt" in prompt  # ikke kød og fisk, når alt skal være vegetarisk


def test_prompt_without_children_does_not_mention_kids():
    prompt = build_prompt(PlanRequest(adults=2), 3, avoid=[], already=[])
    assert "børn" not in prompt


async def test_meat_dishes_are_rejected_for_a_vegetarian_household():
    ai = FakeAI(
        [
            dish_json(
                "Kyllingegryde", ingredients=[{"name": "kyllingebryst", "amount": 600, "unit": "g"}]
            ),
            dish_json("Linsesuppe", ingredients=[{"name": "linser", "amount": 300, "unit": "g"}]),
            dish_json(
                "Bønnechili", ingredients=[{"name": "kidneybønner", "amount": 400, "unit": "g"}]
            ),
        ]
    )
    result = await generate_dishes(
        ai,
        PlanRequest(dinners=2, diets=("vegetarian",)),
        History(),
        PlanSettings().rules,
        TODAY,
    )
    assert [d.name for d in result.dishes] == ["Linsesuppe", "Bønnechili"]
    assert any("vegetarisk" in why for _, why in result.rejected)


# --- sparemodus -----------------------------------------------------------------


def costs_for(**estimated: float) -> dict[str, DishCost]:
    return {n: DishCost(n, e, 0, e) for n, e in estimated.items()}


def test_choose_cheapest_picks_the_lowest_prices():
    dishes = [dish("A", "ris"), dish("B", "kartofler"), dish("C", "pasta"), dish("D", "linser")]
    chosen = choose_cheapest(dishes, costs_for(A=90, B=20, C=50, D=30), 2)
    assert [d.name for d in chosen] == ["B", "D"]  # i oprindelig rækkefølge


def test_choose_cheapest_limits_the_same_main_ingredient():
    dishes = [
        dish("Kylling 1", "kyllingebryst"),
        dish("Kylling 2", "kyllingebryst"),
        dish("Kylling 3", "kyllingebryst"),
        dish("Fisk", "torsk"),
        dish("Linser", "linser"),
        dish("Pasta", "pasta"),
    ]
    prices = costs_for(**{"Kylling 1": 10, "Kylling 2": 11, "Kylling 3": 12, "Fisk": 60,
                          "Linser": 40, "Pasta": 30})  # fmt: skip
    chosen = [d.name for d in choose_cheapest(dishes, prices, 3, max_same_main=1)]
    assert chosen.count("Kylling 1") + chosen.count("Kylling 2") + chosen.count("Kylling 3") == 1
    assert len(chosen) == 3


def test_choose_cheapest_fills_up_when_the_cap_leaves_too_few():
    dishes = [dish("K1", "kylling"), dish("K2", "kylling"), dish("K3", "kylling")]
    chosen = choose_cheapest(dishes, costs_for(K1=1, K2=2, K3=3), 3, max_same_main=1)
    assert len(chosen) == 3


def test_main_ingredient_is_the_heaviest():
    d = Dish(
        "Gryde",
        30,
        "",
        (
            Ingredient("løg", 1, "stk"),
            Ingredient("kartofler", 1.2, "kg"),
            Ingredient("ris", 200, "g"),
        ),
        (),
    )
    assert main_ingredient(d) == main_ingredient(dish("x", "kartofler"))


async def test_price_dishes_uses_offers_and_marks_what_is_on_offer(family):
    provider = FakeProvider()
    from engine.offerbook import OfferBook

    book = OfferBook(provider, HOME, ["rema", "x"], TODAY)  # tomt, bare for at kunne kalde
    del book
    outcome = await make_plan(
        ask=FakeAI([dish_json("Kartoffelsuppe"), dish_json("Kyllingegryde", ingredients=[
            {"name": "kyllingebryst", "amount": 600, "unit": "g"}])]),
        provider=provider,
        location=HOME,
        persons=family,
        pantry=Pantry(),
        history=History(),
        settings=PlanSettings(dinners=2, radius_km=2),
        today=TODAY,
    )  # fmt: skip
    assert set(outcome.dish_costs) == {"Kartoffelsuppe", "Kyllingegryde"}
    soup = outcome.dish_costs["Kartoffelsuppe"]
    assert soup.cost > 0
    assert "kartofler" in soup.on_offer
    assert soup.stores
    assert price_dishes([], 3.0, Pantry(), {}) == {}


async def test_saving_mode_makes_a_pool_and_keeps_the_cheapest(family):
    pool = [
        dish_json("Dyr ret med hakket oksekød", ingredients=[
            {"name": "hakket oksekød", "amount": 500, "unit": "g"},
            {"name": "ukendt delikatesse", "amount": 300, "unit": "g"},
            {"name": "sjælden urt", "amount": 100, "unit": "g"}]),
        dish_json("Kartoffelsuppe"),
        dish_json("Kyllingegryde", ingredients=[
            {"name": "kyllingebryst", "amount": 600, "unit": "g"},
            {"name": "løg", "amount": 1, "unit": "stk"}]),
        dish_json("Mærkelig ret", ingredients=[
            {"name": "trøffel", "amount": 200, "unit": "g"},
            {"name": "safran", "amount": 200, "unit": "g"},
            {"name": "østers", "amount": 400, "unit": "g"}]),
    ]  # fmt: skip
    ai = FakeAI(pool, per_call=4)
    outcome = await make_plan(
        ask=ai,
        provider=FakeProvider(),
        location=HOME,
        persons=family,
        pantry=Pantry(),
        history=History(),
        settings=PlanSettings(dinners=2, radius_km=2, pool_factor=2),
        today=TODAY,
    )
    names = {d.dish.name for d in outcome.dinners}
    assert len(names) == 2
    # De to retter, hvor ingen varer har tilbud, bliver fravalgt
    assert names == {"Kartoffelsuppe", "Kyllingegryde"}
    assert any(n.startswith("Sparemodus: valgte de 2 billigste af 4") for n in outcome.notes)
    # AI'en blev bedt om en pulje, byggetid i små portioner, og om billige varer
    assert "Det vigtigste er, at maden bliver billig" in ai.prompts[0]
    assert "Foreslå 4 forskellige" in ai.prompts[0]
    # Indkøbslisten svarer kun til de valgte retter
    listed = {i.name for i in outcome.shopping.items}
    assert "trøffel" not in listed and "kartofler" in listed
    assert set(outcome.dish_costs) == names


async def test_saving_mode_asks_for_several_batches(family):
    pool = [dish_json(name) for name in NAMES]
    ai = FakeAI(pool, per_call=4)
    outcome = await make_plan(
        ask=ai,
        provider=FakeProvider(),
        location=HOME,
        persons=family,
        pantry=Pantry(),
        history=History(),
        settings=PlanSettings(dinners=4, radius_km=2, pool_factor=2),
        today=TODAY,
    )
    assert len(outcome.dinners) == 4
    assert len(ai.prompts) >= 2


async def test_saving_mode_is_off_without_stores(family):
    ai = FakeAI([dish_json(name) for name in NAMES[:4]])
    outcome = await make_plan(
        ask=ai,
        provider=FakeProvider(fail="stores"),
        location=HOME,
        persons=family,
        pantry=Pantry(),
        history=History(),
        settings=PlanSettings(dinners=2, radius_km=2, pool_factor=3),
        today=TODAY,
    )
    assert len(outcome.dinners) == 2
    assert not any("Sparemodus" in n for n in outcome.notes)
    assert "Det vigtigste er, at maden bliver billig" not in ai.prompts[0]


async def test_saving_mode_without_any_prices_takes_the_first_dishes(family):
    ai = FakeAI(
        [
            dish_json("Første", ingredients=[{"name": "trøffel", "amount": 100, "unit": "g"}]),
            dish_json("Anden", ingredients=[{"name": "safran", "amount": 100, "unit": "g"}]),
            dish_json("Tredje", ingredients=[{"name": "østers", "amount": 100, "unit": "g"}]),
            dish_json("Fjerde", ingredients=[{"name": "kaviar", "amount": 100, "unit": "g"}]),
        ],
        per_call=4,
    )
    outcome = await make_plan(
        ask=ai,
        provider=FakeProvider(),
        location=HOME,
        persons=family,
        pantry=Pantry(),
        history=History(),
        settings=PlanSettings(dinners=2, radius_km=2, pool_factor=2),
        today=TODAY,
    )
    assert [d.dish.name for d in outcome.dinners] == ["Første", "Anden"]
    assert any("ikke fundet tilbud" in n for n in outcome.notes)


# --- udskift retter ------------------------------------------------------------


async def make_menu(family, history):
    ai = FakeAI([dish_json(name) for name in ["Frikadeller", "Pizza", "Risotto", "Burger"]])
    return await make_plan(
        ask=ai,
        provider=FakeProvider(),
        location=HOME,
        persons=family,
        pantry=Pantry(),
        history=history,
        settings=PlanSettings(dinners=3, radius_km=2),
        today=TODAY,
    )


async def test_replace_swaps_only_the_chosen_days(family):
    history = History()
    menu = await make_menu(family, history)
    target = menu.dinners[1]
    ai = FakeAI(
        [
            dish_json("Ny ret med kylling", ingredients=[
                {"name": "kyllingebryst", "amount": 600, "unit": "g"}]),
            dish_json("Frikadeller"),
        ]
    )  # fmt: skip
    outcome = await replace_dishes(
        ask=ai,
        provider=FakeProvider(),
        location=HOME,
        persons=family,
        pantry=Pantry(),
        history=history,
        settings=PlanSettings(dinners=3, radius_km=2),
        today=TODAY,
        current=menu.dinners,
        days=[target.day],
        wishes="uden løg",
    )
    assert [p.day for p in outcome.dinners] == [p.day for p in menu.dinners]
    assert outcome.dinners[0].dish == menu.dinners[0].dish
    assert outcome.dinners[2].dish == menu.dinners[2].dish
    assert outcome.dinners[1].dish.name == "Ny ret med kylling"
    # De gamle retter bliver ikke foreslået igen, og ønsket er med
    assert all(d.dish.name in ai.prompts[0] for d in menu.dinners)
    assert "uden løg" in ai.prompts[0]
    # Historikken har den nye ret, ikke den gamle
    served = {e.dish for e in history.entries}
    assert "Ny ret med kylling" in served and target.dish.name not in served
    # Indkøbsliste og priser dækker hele menuen, også de beholdte retter
    assert {"Ny ret med kylling", menu.dinners[0].dish.name} <= set(outcome.dish_costs)
    assert any(i.name == "kyllingebryst" and i.store for i in outcome.shopping.items)


async def test_replace_several_days_in_one_go(family):
    history = History()
    menu = await make_menu(family, history)
    ai = FakeAI([dish_json("Ny lakseret"), dish_json("Ny pastaret"), dish_json("Ny risret")])
    outcome = await replace_dishes(
        ask=ai,
        provider=FakeProvider(),
        location=HOME,
        persons=family,
        pantry=Pantry(),
        history=history,
        settings=PlanSettings(dinners=3, radius_km=2),
        today=TODAY,
        current=menu.dinners,
        days=[menu.dinners[0].day, menu.dinners[2].day],
    )
    names = [p.dish.name for p in outcome.dinners]
    assert names[1] == menu.dinners[1].dish.name
    assert names[0].startswith("Ny ") and names[2].startswith("Ny ")


async def test_replace_with_unknown_day_is_an_error(family):
    menu = await make_menu(family, History())
    with pytest.raises(PlanError, match="Ingen af de valgte dage"):
        await replace_dishes(
            ask=FakeAI([dish_json("Ny")]),
            provider=FakeProvider(),
            location=HOME,
            persons=family,
            pantry=Pantry(),
            history=History(),
            settings=PlanSettings(dinners=3, radius_km=2),
            today=TODAY,
            current=menu.dinners,
            days=[TODAY + timedelta(days=30)],
        )
