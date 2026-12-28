"""0.17.0: samme vare ét sted, priskontrol og gennemgang med AI."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import date

import pytest

from engine.ai_output import Dish, Ingredient
from engine.geo import Location
from engine.models import Offer
from engine.names import apply_same, never_same, same_item
from engine.pantry import Pantry, PantryItem
from engine.planner import PlannedDinner
from engine.portions import household_portions
from engine.pricebook import PriceBook
from engine.pricecheck import cross_check
from engine.rema import RemaPrices
from engine.review import build_review_prompt, parse_review, review_list, swap_item, undo_swap
from engine.service import PlanError, PlanSettings, refresh_menu
from engine.shopping import ShoppingItem, aggregate_needs, build_shopping_list
from engine.units import price_offer

from .fakes import StoreProvider
from .test_rema import Shop, _price, _products

TODAY = date(2026, 12, 20)
HOME = Location("5000 Odense C", 55.396, 10.388)


def _dish(name: str, *rows: tuple[str, float, str]) -> Dish:
    return Dish(name, 30, "", tuple(Ingredient(*r) for r in rows), ("Lav maden",))


# --- samme vare ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("fløde", "piskefløde"),
        ("Fløde", "piskefløde"),
        ("fløde 38%", "piskefløde"),
        ("Piskefløde 38 %", "piskefløde"),
        ("fløde 13%", "madlavningsfløde"),
        ("madlavningsfløde", "madlavningsfløde"),
        ("madlavningsfløde 8%", "madlavningsfløde"),
        ("kyllingebrystfilet", "kyllingebryst"),
        ("cremefraiche 18%", "creme fraiche"),
        ("rødløg", "rødløg"),
        ("sød kartoffel", "sød kartoffel"),
        ("flødeost", "flødeost"),
        ("hakket oksekød 8-12%", "hakket oksekød 8-12%"),
        ("torsk", "torsk"),
    ],
)
def test_same_item(name, expected):
    assert same_item(name) == expected
    assert same_item(expected) == expected


def test_cream_is_one_line_but_cooking_cream_is_its_own():
    dishes = [
        apply_same(_dish("A", ("fløde", 2, "dl"), ("madlavningsfløde", 2.5, "dl"))),
        apply_same(_dish("B", ("piskefløde", 1, "dl"))),
    ]
    needs = {n.name: n.amount for n in aggregate_needs(dishes, 4)}
    assert needs == {"piskefløde": 0.3, "madlavningsfløde": 0.25}
    assert never_same("fløde", "madlavningsfløde")
    assert not never_same("fløde", "piskefløde")


def test_low_fat_does_not_change_the_cream():
    dish = PlanSettings(diets=("low_fat",)).adapt(_dish("A", ("fløde", 2, "dl")))
    assert dish.ingredients[0].name == "piskefløde"


def test_own_preference_wins_and_english_name_is_kept():
    from engine.preferences import parse_preferences

    settings = PlanSettings(preferred=parse_preferences("fløde = madlavningsfløde"))
    assert settings.adapt(_dish("A", ("fløde", 2, "dl"))).ingredients[0].name == "madlavningsfløde"
    english = Dish("A", 30, "", (Ingredient("cream", 2, "dl", "fløde"),), ())
    changed = apply_same(english).ingredients[0]
    assert (changed.name, changed.name_da) == ("cream", "piskefløde")


def test_pantry_knows_the_other_name():
    pantry = Pantry([PantryItem("fløde", 0.5, "l")])
    assert pantry.find("piskefløde") is not None
    assert pantry.find("madlavningsfløde") is None


# --- priskontrol ----------------------------------------------------------------------------------


def _offer(id_: str, name: str, price: float, size: str = "400 g", **extra):
    base = Offer(
        id=id_,
        name=name,
        description=size,
        business_id="r1",
        business_name="REMA 1000",
        price=price,
        app_price=None,
        unit_price=None,
        base_unit=None,
        valid_from=date(2026, 12, 18),
        valid_until=date(2026, 12, 24),
        source="publication",
    )
    return price_offer(replace(base, **extra))


def _shelf(price: float, name: str = "Hk. oksekød 8-12%", size: str = "400 GR."):
    return _offer("rema-1", name, price, size, source="business_product", valid_from=None)


def _check(leaflet, *shelf, live=("r1",)):
    return cross_check([leaflet, *shelf], {o.offer.id for o in shelf}, live, TODAY)


def test_same_price_in_two_places():
    found = _check(_offer("a", "Hakket dansk oksekød", 25), _shelf(25))
    assert [(o.offer.id, o.check) for o in found] == [("a", "both"), ("rema-1", "")]


def test_the_stores_own_price_wins_over_a_wrong_leaflet():
    found = _check(_offer("a", "Hakket oksekød 8-12%", 25), _shelf(32))
    assert [(o.offer.id, o.check, o.leaflet_price) for o in found] == [("rema-1", "conflict", 25)]


@pytest.mark.parametrize(
    ("leaflet", "shelf", "live"),
    [
        (_offer("a", "Hakket oksekød", 25, "800 g"), _shelf(32), ("r1",)),  # anden størrelse
        (_offer("a", "Hakket oksekød 4-7%", 25), _shelf(32), ("r1",)),  # anden fedtprocent
        (_offer("a", "Marineret oksekød", 25), _shelf(32), ("r1",)),  # en anden vare
        (_offer("a", "Hakket oksekød", 25), _shelf(32), ()),  # gammel gemt pris
        (_offer("a", "Hakket oksekød", 25, valid_from=date(2026, 12, 22)), _shelf(32), ("r1",)),
        (_offer("a", "Hakket oksekød", 30, app_price=25), _shelf(32), ("r1",)),  # app-pris
        (_offer("a", "Hakket oksekød", 35), _shelf(32), ("r1",)),  # butikken er billigere
    ],
)
def test_no_false_alarm(leaflet, shelf, live):
    assert [(o.offer.id, o.check) for o in _check(leaflet, shelf, live=live)] == [
        ("a", ""),
        ("rema-1", ""),
    ]


def _list(offers, prefer=frozenset(), amount=800.0, min_extra=0):
    return build_shopping_list(
        [_dish("A", ("hakket oksekød", amount, "g"))],
        4,
        Pantry(),
        {"hakket oksekød": offers},
        prefer=prefer,
        min_extra=min_extra,
        prices=PriceBook(),
    ).to_buy[0]


def test_confidence_on_the_list():
    assert _list([replace(_offer("a", "Hakket oksekød", 25), check="both")]).check == "both"
    assert _list([_offer("a", "Hakket oksekød", 25)]).check == "leaflet"
    assert _list([_shelf(25)]).check == "store"
    assert _list([]).check == "estimate"
    item = _list([replace(_shelf(32), check="conflict", leaflet_price=25.0)])
    assert item.alerts == (
        "Avisen siger 25,00 kr., men REMA 1000 selv siger 32,00 kr. Butikkens pris er brugt",
    )
    assert ShoppingItem.from_dict(item.to_dict()) == item


def test_offer_that_is_not_the_cheapest():
    big = _shelf(60, size="1 KG.")
    item = _list([_offer("a", "Hakket oksekød", 30), big], amount=400)
    assert item.offer_id == "a"  # billigst til den mængde, der skal bruges
    assert item.alerts == (
        "Tilbuddet er ikke billigst: Hk. oksekød 8-12% koster 60,00 kr./kg uden tilbud (REMA 1000)",
    )


def test_cheaper_in_another_store():
    other = _offer("n", "Hakket oksekød", 26, business_id="n1", business_name="Netto")
    item = _list([_shelf(30), other], prefer=frozenset({"r1"}))
    assert item.store == "REMA 1000"
    assert item.alerts == ("Ca. 8 kr. billigere i Netto",)
    assert _list([_shelf(27), other], prefer=frozenset({"r1"})).alerts == ()


async def test_cross_check_all_the_way_to_the_list(family):
    dish = _dish("A", ("kartofler", 1500, "g"))
    outcome = await refresh_menu(
        provider=StoreProvider({"r1": {"kartofler": 3}}),
        location=HOME,
        persons=family,
        pantry=Pantry(),
        settings=PlanSettings(dinners=1),
        today=TODAY,
        current=[PlannedDinner(TODAY, dish)],
        prices=PriceBook(),
        shelves=(
            RemaPrices(
                Shop(
                    [
                        *_products(),
                        {"id": 7, "name": "KARTOFLER", "underline": "1 KG.", "prices": [_price(9)]},
                    ]
                )
            ),
        ),
    )
    item = outcome.shopping.to_buy[0]
    assert item.check == "conflict" and item.unit_price == 9 and not item.on_offer


# --- gennemgang med AI -----------------------------------------------------------


def _reply(*rows: dict) -> str:
    return json.dumps({"suggestions": list(rows)}, ensure_ascii=False)


class Ask:
    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.prompts: list[str] = []

    async def __call__(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.reply


SOUP = _dish("Suppe", ("forårsløg", 1000, "g"), ("fløde", 2, "dl"), ("kyllingebryst", 500, "g"))
PIE = _dish("Tærte", ("porrer", 500, "g"), ("madlavningsfløde", 2, "dl"))
PRICES = {
    "n1": {
        "forårsløg": 60,
        "porre": 20,
        "porrer": 20,
        "kyllingebryst": 90,
        "skinke": 30,
        "champignon": 95,
    }
}


async def _review(family, reply: str, **settings):
    options = PlanSettings(dinners=2, **settings)
    dinners = [
        PlannedDinner(date(2026, 12, 20 + i), options.adapt(d)) for i, d in enumerate((SOUP, PIE))
    ]
    provider = StoreProvider(PRICES)
    outcome = await refresh_menu(
        provider=provider,
        location=HOME,
        persons=family,
        pantry=Pantry(),
        settings=options,
        today=TODAY,
        current=dinners,
        prices=PriceBook(),
    )
    ask = Ask(reply)
    found = await review_list(
        ask=ask,
        provider=provider,
        location=HOME,
        settings=options,
        today=TODAY,
        dinners=outcome.dinners,
        shopping=outcome.shopping,
        prices=PriceBook(),
    )
    return found, ask, outcome


async def test_cheaper_choice_shows_both_and_is_priced_by_the_code(family):
    found, ask, outcome = await _review(
        family,
        _reply(
            {
                "type": "cheaper",
                "item": "forårsløg",
                "to": "porre",
                "reason": "Koster kun 5 kr. og smager ens",
            }
        ),
    )
    (s,) = found
    assert (s.kind, s.item, s.to, s.dishes) == ("cheaper", "forårsløg", "porre", ("Suppe",))
    before = next(i for i in outcome.shopping.to_buy if i.name == "forårsløg")
    assert s.price == before.price and s.new_price < s.price
    assert s.reason == ""  # et beløb fra AI'en er gættet og vises ikke
    prompt = ask.prompts[0]
    assert "forårsløg" in prompt and "Suppe" in prompt
    assert "kr" not in prompt.split("Gennemgå listen")[0]  # AI'en får ingen priser


@pytest.mark.parametrize(
    ("row", "settings"),
    [
        ({"type": "cheaper", "item": "forårsløg", "to": "champignon"}, {}),  # dyrere
        ({"type": "cheaper", "item": "kyllingebryst", "to": "porre"}, {}),  # ikke samme slags
        ({"type": "cheaper", "item": "forårsløg", "to": "guldstøv"}, {}),  # findes ikke
        ({"type": "cheaper", "item": "kyllingebryst", "to": "skinke"}, {"diets": ("no_pork",)}),
        ({"type": "cheaper", "item": "forårsløg", "to": "porre"}, {"avoid": ("porre",)}),
        ({"type": "same", "item": "fløde", "to": "madlavningsfløde"}, {}),
        ({"type": "cheaper", "item": "madlavningsfløde", "to": "piskefløde"}, {}),
        ({"type": "cheaper", "item": "bananer", "to": "porre"}, {}),  # ikke på listen
        ({"type": "wrong", "item": "fløde"}, {}),  # der er slet ikke valgt en vare
        ({"type": "vrøvl", "item": "forårsløg", "to": "porre"}, {}),
        ({"type": "cheaper", "item": "forårsløg"}, {}),
    ],
)
async def test_bad_suggestions_are_dropped(family, row, settings):
    found, _, _ = await _review(family, _reply(row), **settings)
    assert found == []


async def test_same_wrong_and_search(family):
    found, _, _ = await _review(
        family,
        "Her er svaret:\n```json\n"
        + _reply(
            {"type": "same", "item": "forårsløg", "to": "porrer"},
            {"type": "wrong", "item": "kyllingebryst", "reason": "Den er marineret"},
        )
        + "```",
    )
    assert [(s.kind, s.item, s.to) for s in found] == [
        ("wrong", "kyllingebryst", ""),
        ("same", "forårsløg", "porrer"),
    ]
    assert found[0].offer_id == "n1-kyllingebryst" and found[0].reason == "Den er marineret"


async def test_dish_name_must_still_be_true(family, monkeypatch):
    row = {"type": "cheaper", "item": "kyllingebryst", "to": "skinke"}
    assert [s.to for s in (await _review(family, _reply(row)))[0]] == ["skinke"]
    monkeypatch.setitem(globals(), "SOUP", replace(SOUP, name="Suppe med kylling"))
    assert (await _review(family, _reply(row)))[0] == []


async def test_search_name_for_an_item_without_a_price(family, monkeypatch):
    monkeypatch.setitem(PRICES, "n1", {"porrer": 20})
    row = {"type": "search", "item": "forårsløg", "to": "porrer"}
    (s,) = (await _review(family, _reply(row)))[0]
    assert (s.kind, s.product, s.store) == ("search", "Porrer 1 kg", "Netto")
    assert s.new_price > 0


async def test_unreadable_answer(family):
    with pytest.raises(PlanError):
        await _review(family, "Det ved jeg ikke")
    assert (await _review(family, '{"suggestions": []}'))[0] == []


def test_swap_and_undo_remember_the_first_thought():
    once = swap_item(SOUP, "forårsløg", "porre")
    twice = swap_item(once, "porre", "løg")
    row = twice.ingredients[0]
    assert (row.name, row.was, row.amount) == ("løg", "forårsløg", 1000)
    assert Dish.from_dict(twice.to_dict()) == twice
    assert undo_swap(twice, "løg") == SOUP


def test_prompt_works_in_english_and_with_nothing_found(family):
    item = ShoppingItem("fløde", 0.2, "l", "2 dl fløde")
    text = build_review_prompt([item], [SOUP], PlanSettings(language="en", avoid=("svampe",)))
    assert "none found" in text and '{"suggestions": [{"type"' in text
    assert parse_review("[]", [item]) == []


async def test_blocked_product_and_other_search_name(family):
    async def run(**settings):
        outcome = await refresh_menu(
            provider=StoreProvider(PRICES),
            location=HOME,
            persons=family,
            pantry=Pantry(),
            settings=PlanSettings(dinners=1, **settings),
            today=TODAY,
            current=[PlannedDinner(TODAY, SOUP)],
            prices=PriceBook(),
        )
        return {i.name: i for i in outcome.shopping.to_buy}

    assert household_portions(family, TODAY).total_units > 0
    assert (await run())["kyllingebryst"].price is not None
    items = await run(
        blocked=(("kyllingebryst", ("n1-kyllingebryst",)),), search_as=(("forårsløg", "porre"),)
    )
    assert items["kyllingebryst"].price is None
    assert items["forårsløg"].offer_name == "Porre 1 kg"


def test_piece_weight_in_plural():
    from engine.pricebook import piece_weight

    assert piece_weight("porrer") == piece_weight("porre")
    assert piece_weight("auberginer") == piece_weight("aubergine")
    assert piece_weight("smør") is None


def test_chopped_tomatoes_are_not_meat() -> None:
    from engine.aisles import classify

    assert classify("hakket tomat") == classify("tomat pure") == "pantry"
    assert classify("hakket oksekød") == "meat_fish"


def test_the_amount_stays_when_an_item_is_swapped() -> None:
    from engine.review import swap_text

    assert swap_text("2 kg Guleløg", "guleløg", "porrer") == "2 kg porrer"
    assert swap_text("2 kg gullerødder", "gulerødder", "pastinak") == "2 kg pastinak"
    assert swap_text("smør", "smørbar", "margarine") == "margarine"


def test_a_small_model_may_copy_the_whole_line() -> None:
    items = [ShoppingItem("mel", 1, "kg", "1 kg mel")]
    text = '[{"type": "wrong", "item": "- mel | 1 kg mel | valgt: Majsmel"}]'
    assert [s.item for s in parse_review(text, items)] == ["mel"]
