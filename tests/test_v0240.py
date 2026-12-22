"""0.24.0: hvilken butik står man i, og hvad skal der stå i beskeden?"""

from __future__ import annotations

from engine.instore import Place, is_shop, message, meters, nearest, places, shops_here
from engine.lists import Row
from engine.models import Store

LAT, LON = 55.4000, 10.4000
M = 1 / 111_195  # én meter i breddegrader


def _place(pid: str, chain: str, north: float) -> Place:
    return Place(pid, chain, f"{chain} {pid}", LAT + north * M, LON)


REMA, NETTO, FAR = _place("r", "REMA 1000", 60), _place("n", "Netto", -90), _place("f", "Lidl", 900)
SHOPS = [REMA, NETTO, FAR]


def test_near_means_near():
    assert round(meters(REMA, LAT, LON)) == 60
    assert [p.id for p in shops_here(SHOPS, LAT, LON)] == ["r", "n"]
    assert shops_here([FAR], LAT, LON, accuracy=5000) == []  # dårlig GPS strækker ikke til 900 m
    edge = _place("e", "Lidl", 150)
    assert shops_here([edge], LAT, LON) == [] and shops_here([edge], LAT, LON, 60) == [edge]
    assert nearest(SHOPS, LAT, LON)[0] is REMA and nearest([], LAT, LON) is None


def test_a_small_zone_counts_but_a_whole_town_does_not():
    zone = (FAR.latitude, FAR.longitude, 120)
    town = (FAR.latitude, FAR.longitude, 3000)
    at = (LAT + 700 * M, LON)
    assert shops_here(SHOPS, *at) == []
    assert shops_here(SHOPS, *at, zones=[zone]) == [FAR]
    assert shops_here(SHOPS, *at, zones=[town]) == []


def test_petrol_stations_and_stores_without_position_are_left_out():
    def store(sid, chain, lat):
        return Store(sid, sid, chain, chain, "Vej 1", "5000", "Odense C", lat, LON)

    found = places([store("a", "OK", LAT), store("b", "Netto", None), store("c", "Netto", LAT)])
    assert [p.id for p in found] == ["c"] and not is_shop("Circle K")


def _rows(*rows: tuple[str, str]) -> list[Row]:
    return [Row(text, text, store, "") for text, store in rows]


ROWS = _rows(
    ("2 kg kartofler", "REMA 1000"), ("batterier", ""), ("laks", "Netto"), ("ris", "Netto")
)


def test_this_store_comes_first():
    assert message([REMA], ROWS, budget_left=412.4) == (
        "• 2 kg kartofler\n• batterier\nTil andre butikker: Netto (2)\nTilbage i budgettet: 412 kr."
    )
    both = message([REMA, NETTO], ROWS)
    assert both.count("•") == 4 and "andre" not in both


def test_another_store_than_planned_still_gets_the_list():
    text = message([FAR], _rows(("kartofler", "REMA 1000"), ("laks", "Netto")))
    assert text.startswith("Listen er lavet til REMA 1000, Netto, ikke Lidl.")
    assert text.count("•") == 2


def test_nothing_missing_is_no_message():
    assert message([REMA], []) is None
    long = message([REMA], _rows(*((f"vare {i}", "") for i in range(30))))
    assert long.endswith("og 5 mere")
