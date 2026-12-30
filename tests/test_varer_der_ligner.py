"""Varer, hvis navn ligner noget andet, skal stadig lande det rigtige sted."""

from __future__ import annotations

import pytest

from engine.aisles import classify
from engine.nutrition import lookup
from engine.packs import is_meat_tray
from engine.pantry import PantryItem
from engine.purchases import NOT_FOOD, categorise
from engine.rema import is_dinner
from engine.similarity import protein_group
from engine.thaw import keep_days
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
