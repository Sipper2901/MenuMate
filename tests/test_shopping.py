from datetime import date

import pytest

from engine.ai_output import Dish, Ingredient
from engine.ingredients import format_amount, normalise_name, to_base
from engine.pantry import Pantry, PantryItem
from engine.shopping import (
    Need,
    ShoppingList,
    aggregate_needs,
    build_shopping_list,
    choose_offer,
    subtract_pantry,
)
from engine.units import price_offer


def dish(name: str, *ingredients: tuple[str, float, str]) -> Dish:
    return Dish(name, 30, "", tuple(Ingredient(*i) for i in ingredients), ("trin",))


def priced(offers, query):
    return [price_offer(o, use_app_price=False, department="meat-and-fish") for o in offers[query]]


def test_to_base_and_format():
    assert to_base(500, "g").value == pytest.approx(0.5)
    assert to_base(2, "dl").unit == "l"
    assert to_base(3, "fed").unit == "stk"
    assert to_base(1, "terning") is None
    assert format_amount(0.8, "kg") == "800 g"
    assert format_amount(1.5, "kg") == "1,5 kg"
    assert format_amount(0.25, "l") == "2,5 dl"
    assert format_amount(0.05, "l") == "50 ml"
    assert format_amount(0.04, "kg") == "40 g"
    assert format_amount(2, "l") == "2 l"
    assert format_amount(3, "stk") == "3 stk"
    assert normalise_name("  Hakket Oksekød (500 g) ") == "hakket oksekød"


def test_aggregate_scales_and_sums():
    # Opskrifter er til 4 voksenportioner. En husstand på 2 voksenportioner halverer mængderne.
    dishes = [
        dish("A", ("kartofler", 800, "g"), ("løg", 2, "stk"), ("salt", 1, "tsk")),
        dish("B", ("kartofler", 600, "g"), ("mælk", 4, "dl")),
    ]
    needs = {n.name: n for n in aggregate_needs(dishes, household_units=2.0)}
    assert needs["kartofler"].amount == pytest.approx(0.7)
    assert needs["kartofler"].unit == "kg"
    assert needs["løg"].amount == pytest.approx(1)
    assert needs["mælk"].amount == pytest.approx(0.2)
    assert "salt" not in needs  # basisvare


def test_small_units_are_listed_without_amount():
    needs = aggregate_needs([dish("A", ("hvidløgspulver", 1, "tsk"), ("kartofler", 1, "kg"))], 4.0)
    spice = next(n for n in needs if n.name == "hvidløgspulver")
    assert spice.amount is None


def test_pantry_covers_or_reduces():
    pantry = Pantry()
    pantry.add(PantryItem("kartofler", 0.5, "kg"))
    pantry.add(PantryItem("løg", 1, "kg"))
    pantry.add(PantryItem("fløde"))  # mængde ukendt
    needs = [
        Need("kartofler", 0.8, "kg"),
        Need("løg", 0.3, "kg"),
        Need("fløde", 0.2, "l"),
        Need("gulerødder", 0.5, "kg"),
    ]
    result = {orig.name: (rest, note) for orig, rest, note in subtract_pantry(needs, pantry)}
    assert result["kartofler"][0].amount == pytest.approx(0.3)
    assert result["løg"][0] is None
    assert result["fløde"][0] is None
    assert result["gulerødder"][0].amount == 0.5


def test_pantry_merge_and_use_first():
    pantry = Pantry()
    pantry.add(PantryItem("Kartofler", 1, "kg", expires=date(2026, 12, 30)))
    pantry.add(PantryItem("kartofler", 500, "g", expires=date(2026, 12, 25)))
    assert len(pantry.items) == 1
    assert pantry.items[0].base_amount().value == pytest.approx(1.5)
    assert pantry.items[0].expires == date(2026, 12, 25)
    pantry.add(PantryItem("ris", 1, "kg", use_first=False))
    assert [i.name for i in pantry.use_first(date(2026, 12, 20))] == ["Kartofler"]
    assert pantry.remove("KARTOFLER")
    assert not pantry.remove("kartofler")


def test_pantry_roundtrip():
    pantry = Pantry([PantryItem("ris", 1, "kg", False, date(2027, 1, 1)), PantryItem("salt")])
    assert Pantry.from_list(pantry.to_list()) == pantry


def test_choose_offer_picks_cheapest_for_needed_amount(real_offers):
    candidates = priced(real_offers, "kartofler")
    # 3 kg: Netto 2 kg-pose à 6 kr = 3 poser?  Der skal bruges 2 poser (4 kg) = 12 kr.
    need = Need("kartofler", 3.0, "kg")
    offer, total, packages = choose_offer(need, candidates)
    assert offer.offer.business_name in {"Netto", "REMA 1000"}
    assert total == pytest.approx(packages * offer.price)
    # ingen anden kandidat må være billigere for samme mængde
    for other in candidates:
        cost = choose_offer(need, [other])
        assert cost is None or cost[1] >= total - 1e-9


def test_package_rounding_can_beat_lower_unit_price(real_offers):
    """Behov: 0,3 kg løg. REMA 1 kg til 6 kr (6/kg) mod Lidl 500 g til 6 kr (12/kg).
    Begge kræver én pakke og koster 6 kr, så den laveste kilopris vinder uafgjort."""
    candidates = priced(real_offers, "løg")
    offer, total, packages = choose_offer(Need("løg", 0.3, "kg"), candidates)
    assert total == 6
    assert packages == 1
    assert offer.unit_price == 6


def test_piece_need_uses_average_weight(real_offers):
    candidates = priced(real_offers, "løg")
    choice = choose_offer(Need("løg", 4, "stk"), candidates)  # 4 × 150 g = 0,6 kg
    assert choice is not None


def test_unrankable_offers_are_skipped(synthetic_offers):
    candidates = [price_offer(synthetic_offers["syn-frit"])]
    assert choose_offer(Need("kød", 1, "kg"), candidates) is None


def test_build_shopping_list_end_to_end(real_offers):
    dishes = [
        dish("Frikadeller", ("hakket oksekød", 500, "g"), ("løg", 2, "stk"), ("salt", 1, "tsk")),
        dish("Kartoffelsuppe", ("kartofler", 800, "g"), ("løg", 1, "stk"), ("letmælk", 4, "dl")),
    ]
    offers = {
        normalise_name("hakket oksekød"): priced(real_offers, "hakket oksekød"),
        normalise_name("kartofler"): priced(real_offers, "kartofler"),
        normalise_name("løg"): priced(real_offers, "løg"),
    }
    shopping = build_shopping_list(dishes, 4.0, Pantry(), offers)
    by_name = {i.name: i for i in shopping.items}

    assert "salt" not in by_name
    assert by_name["løg"].amount == pytest.approx(3)  # lagt sammen på tværs af retter
    assert by_name["hakket oksekød"].store is not None
    assert by_name["hakket oksekød"].price > 0
    # Intet tilbud for letmælk i testen: vi viser den alligevel.
    assert by_name["letmælk"].store is None
    assert by_name["letmælk"].note.startswith("Ingen tilbud fundet")
    assert shopping.unpriced == 1
    assert shopping.estimated_total == pytest.approx(
        sum(i.price for i in shopping.items if i.price is not None)
    )
    assert "Uden tilbud" in shopping.by_store()
    assert ShoppingList.from_list(shopping.to_list()).items == shopping.items


def test_items_covered_by_pantry_do_not_count(real_offers):
    pantry = Pantry([PantryItem("kartofler", 5, "kg")])
    dishes = [dish("Suppe", ("kartofler", 800, "g"))]
    shopping = build_shopping_list(dishes, 4.0, pantry, {})
    assert shopping.to_buy == []
    assert shopping.items[0].covered_by_pantry
    assert shopping.estimated_total == 0
