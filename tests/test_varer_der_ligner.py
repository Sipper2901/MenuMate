"""Varer, hvis navn ligner noget andet, skal stadig lande det rigtige sted."""

from __future__ import annotations

from datetime import date

import pytest

from engine.aisles import classify
from engine.nutrition import lookup
from engine.packs import is_meat_tray
from engine.pantry import PantryItem
from engine.purchases import NOT_FOOD, categorise
from engine.receipt import parse_receipt
from engine.rema import is_dinner
from engine.similarity import protein_group
from engine.thaw import keep_days, thaw_hours
from engine.title_check import missing_from_title
from engine.webrecipe import read_line


@pytest.mark.parametrize(
    ("name", "category"),
    [
        ("Rabarber", "fruit"),
        ("Babyspinat", "vegetables"),
        ("Baby porrer", "vegetables"),
        ("Babygrød", "baby"),
        ("Barberskum", "care"),
        ("Hundefoder", "pets"),
        ("Fiskekage", "fish"),
        ("Drømmekage", "cakes"),
        ("Sukkerærter", "vegetables"),
        ("Æggeblommer", "eggs"),
        ("Blommer", "fruit"),
        ("Honningmelon", "fruit"),
        ("Jordbæryoghurt", "dairy"),
        ("Æblemost", "drinks"),
        ("Danbo ost", "cheese"),
        ("Solbærsaft", "drinks"),
    ],
)
def test_kategorien_paa_kvitteringen(name, category) -> None:
    assert categorise(name) == category


def test_mad_kommer_paa_lageret() -> None:
    for name in ("rabarber", "babyspinat", "babymajs", "hundestejle"):
        assert categorise(name) not in NOT_FOOD


def test_afdeling_i_butikken() -> None:
    assert classify("rabarber") == classify("blommer") == "produce"
    assert classify("æggeblommer") == "dairy"
    assert classify("ribeye") == classify("oksebov") == "meat_fish"
    assert classify("oksebouillon") == classify("oksefond") == "pantry"


def test_naering_for_varer_der_ligner() -> None:
    assert lookup("sukkerærter") == "sukkerærter"
    assert lookup("honningmelon") == "honningmelon"
    assert lookup("frisk butterdej") == "butterdej"


def test_rema_springer_ikke_mad_over() -> None:
    for name in ("BABYSPINAT", "BABY PORRER", "BALSAMICO", "BALSAMICOEDDIKE", "HUNDESTEJLE"):
        assert is_dinner(name)
    for name in ("BABYMOS", "BABY SHAMPOO", "BALSAM", "HUNDEFODER"):
        assert not is_dinner(name)


@pytest.mark.parametrize(
    ("name", "group"),
    [
        ("Mørksej", "hvid fisk"),
        ("Røget makrel", "fed fisk"),
        ("Tigerrejer", "rejer"),
        ("Grillpølser", "pølser"),
        ("Entrecote", "okse"),
        ("Oksetunge", "okse"),
        ("Spareribs", "svin"),
        ("Suppehøne", "kylling"),
        ("Kidneybønner", "bælgfrugter"),
        ("Tunsteak", "tun"),
        ("Lambrusco", None),
        ("Æggenudler", None),
        ("Hampefrø", None),
    ],
)
def test_hovedprotein(name, group) -> None:
    assert protein_group(name) == group


def test_optoeet_fars_holder_kort() -> None:
    assert keep_days(PantryItem("oksefars")) == keep_days(PantryItem("svinefars")) == 1
    assert keep_days(PantryItem("oksesteg")) == 3


def test_kun_koed_koebes_i_bakker() -> None:
    assert is_meat_tray("hakket oksekød") and is_meat_tray("kyllingebryst")
    for name in ("lambrusco", "hampefrø", "entrecote", "roastbeef"):
        assert not is_meat_tray(name)


def test_navnet_lover_en_vare_der_mangler() -> None:
    assert missing_from_title("Kylling med ris", ["kylling", "friske tomater"]) == ["ris"]
    assert missing_from_title("Gris i karry med ris", ["hakket grisekød"]) == ["ris"]
    assert missing_from_title("Pasta med rejer", ["rejer", "karrypasta"]) == ["pasta"]
    assert missing_from_title("Kyllingesuppe", ["kyllingebouillon"]) == ["kylling"]
    assert missing_from_title("Suppe på kyllingebouillon", ["kyllingebouillon"]) == []
    for name in ("ris", "jasminris", "løse ris", "risottoris"):
        assert missing_from_title("Kylling med ris", ["kylling", name]) == []


def test_linjer_fra_en_opskrift() -> None:
    assert read_line("1 lille dåse tomatpuré").name == "tomatpuré"
    assert read_line("2 spsk sesamfrø til pynt").name == "sesamfrø"
    assert read_line("2 store æg").amount == 2


def test_every_kind_of_oven_is_an_oven():
    from engine.kitchen import kind_of

    for text in ("Indbygningsovn", "gasovn", "stegeovn", "Siemens ovn", "varmluftovn", "min ovnen"):
        assert kind_of(text).key == "oven", text
    for text in ("mikro-ovn", "mikrobølgeovn", "Mikroovn", "microovn"):
        assert kind_of(text).key == "micro", text
    assert kind_of("Pizzaovn").key == "pizza" and kind_of("rygeovn").key == "smoker"
    assert kind_of("brændeovn") is None


def test_plant_cream_and_curry_paste_have_their_own_numbers():
    from engine.nutrition import lookup

    for name in ("karrypasta", "havrefløde", "kokosfløde", "tomatpasta"):
        assert lookup(name) == name
    assert lookup("frisk pasta") == "pasta" and lookup("piskefløde") == "piskefløde"


def test_kategorien_foelger_varen_og_ikke_et_ord_i_midten():
    for name, expected in {
        "karrysild": "fish",
        "blommetomater": "vegetables",
        "blommer": "fruit",
        "citronmelisse": "vegetables",
        "flormelis": "baking",
        "kanelsnegle": "cakes",
        "stødt kanel": "spices",
        "babyolie": "baby",
        "solsikkeolie": "pantry",
        "babyspinat": "vegetables",
    }.items():
        assert categorise(name) == expected, name


def test_paalaeg_er_ikke_aeg():
    assert protein_group("pålæg") is None
    assert protein_group("æg") == "æg"


def test_kvitteringens_dato_med_aaret_foerst():
    for text in ("2026-12-05", "2026/12/05", "2026.12.05", "05.12.2026", "05-12-26"):
        assert parse_receipt(f'{{"total": 10, "date": "{text}"}}').day == date(2026, 12, 5), text


def test_store_stykker_paa_engelsk_faar_ogsaa_flere_doegn():
    def hours(name: str) -> int:
        return thaw_hours(PantryItem(name, 1, "stk", frozen=True))

    assert hours("whole turkey") == hours("hel kalkun") == 72
    assert hours("whole chicken") == hours("hel kylling") == 24
    assert hours("turkey breast") == hours("ground turkey") == 24
    assert hours("smoked ham") == 24
