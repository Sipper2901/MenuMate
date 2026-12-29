"""Varer, hvis navn ligner noget andet, skal stadig lande det rigtige sted."""

from __future__ import annotations

import pytest

from engine.aisles import classify
from engine.nutrition import lookup
from engine.purchases import NOT_FOOD, categorise
from engine.rema import is_dinner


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
