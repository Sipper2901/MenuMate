"""Kostvalg: varer med andre navne skal også fanges, og brød og grønt skal slippe igennem."""

from __future__ import annotations

import pytest

from engine.ai_output import Dish, Ingredient
from engine.diet import violation


def rejected(item: str, diet: str, language: str = "da") -> bool:
    dish = Dish("Ret", 30, "", (Ingredient(item, 1.0, "stk"),), ("Gør det",))
    return violation(dish, [diet], language) is not None


@pytest.mark.parametrize(
    ("language", "diet", "items"),
    [
        ("da", "vegetarian", "bratwurst;kødfars;vagtel;aborre;tunsalat;caesardressing;speck"),
        ("da", "vegan", "kefir;pesto;ægnudler;frisk pasta;brioche;bechamel;is;danablu"),
        ("da", "no_pork", "bratwurst;mørbrad;schnitzel;blandet fars;husblas;hakket svin;jamon"),
        ("en", "vegetarian", "hot dog;quail;eel;lardons;bone broth;Worcestershire sauce;pâté"),
        ("en", "vegan", "mayonnaise;crème fraîche;ghee;gruyère;burrata;whey"),
        ("da", "gluten_free", "pasta;sojasauce;rugbrød;rasp;mel;bulgur;øl;havregryn"),
        ("da", "lactose_free", "mælk;fløde;smør;parmesan;skyr;ost;creme fraiche"),
        ("en", "gluten_free", "flour;soy sauce;couscous;breadcrumbs;noodles"),
        ("en", "lactose_free", "milk;butter;cheddar;sour cream"),
        ("en", "no_pork", "ribs;hot dogs;speck;bratwurst;gelatine;chicken and bacon"),
    ],
)
def test_andre_navne_bliver_fanget(language, diet, items) -> None:
    for item in items.split(";"):
        assert rejected(item, diet, language), item


@pytest.mark.parametrize(
    ("language", "diet", "items"),
    [
        ("da", "vegetarian", "burgerboller;hotdogbrød;grøntsagsfond;hjertesalat;syltede agurker"),
        ("da", "vegan", "risotto;isbergsalat;vegansk pesto;kokoscreme;glutenfri pasta"),
        ("da", "no_pork", "kyllingeschnitzel;schnitzel af kalkun;lammekotelet;kalvemørbrad"),
        ("en", "vegetarian", "burger buns;hot dog buns;bean burger;kidney beans"),
        ("en", "vegan", "bean curd;vegan mayo;coconut milk"),
        ("da", "gluten_free", "glutenfri pasta;ris;majsmel;kartoffelmel;risnudler;kødboller"),
        ("da", "lactose_free", "laktosefri mælk;kokosmælk;havrefløde;olie;smørbønner"),
        ("en", "gluten_free", "gluten-free pasta;rice noodles;corn flour;potatoes"),
        ("en", "lactose_free", "lactose-free milk;coconut milk;peanut butter;olive oil"),
        ("en", "no_pork", "beef ribs;turkey bacon;chicken sausages;short ribs"),
    ],
)
def test_det_der_er_i_orden_slipper_igennem(language, diet, items) -> None:
    for item in items.split(";"):
        assert not rejected(item, diet, language), item
