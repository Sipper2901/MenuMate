import pytest

from engine.geo import Location, distance_km, haversine_km, nearby_chains
from engine.providers.tjek_mcp import parse_groceries, parse_store

from .conftest import load_json


def test_location_needs_something():
    with pytest.raises(ValueError):
        Location()
    with pytest.raises(ValueError):
        Location(near="  ")
    assert Location(near="5000 Odense C").label == "5000 Odense C"
    assert Location(latitude=55.4, longitude=10.4).has_coordinates


def test_haversine_known_distance():
    # Odense - København er ca. 141 km i luftlinje.
    assert haversine_km(55.3959, 10.3883, 55.6761, 12.5683) == pytest.approx(141, abs=3)
    assert haversine_km(56.0, 10.0, 56.0, 10.0) == 0


@pytest.fixture
def groceries():
    return parse_groceries(load_json("publications.json"))


@pytest.fixture
def stores():
    return [parse_store(s) for s in load_json("stores.json")["stores"]]


def test_only_groceries_are_listed(groceries):
    names = {b.name for b in groceries}
    assert "REMA 1000" in names
    assert "STARK" not in names  # byggemarked, ikke dagligvarer


def test_nearby_chains_within_radius(groceries, stores):
    here = Location(latitude=55.3959, longitude=10.3883)
    chains = nearby_chains(here, groceries, stores, radius_km=2)
    assert [c.business.name for c in chains] == ["REMA 1000", "365discount"] or [
        c.business.name for c in chains
    ] == ["365discount", "REMA 1000"]
    assert all(c.distance_km is not None and c.distance_km < 0.2 for c in chains)
    assert all(c.business.name != "STARK" for c in chains)


def test_radius_excludes_far_stores(groceries, stores):
    far = Location(latitude=56.20, longitude=10.30)
    assert nearby_chains(far, groceries, stores, radius_km=2) == []


def test_text_only_location_trusts_source_radius(groceries, stores):
    chains = nearby_chains(Location(near="5000 Odense C"), groceries, stores, radius_km=1)
    assert {c.business.name for c in chains} == {"REMA 1000", "365discount"}
    assert all(c.distance_km is None for c in chains)


def test_online_chains_only_when_asked(groceries, stores):
    here = Location(latitude=55.3959, longitude=10.3883)
    without = nearby_chains(here, groceries, stores, radius_km=2)
    with_online = nearby_chains(here, groceries, stores, radius_km=2, include_online=True)
    assert "nemlig" not in {c.business.name for c in without}
    nemlig = next(c for c in with_online if c.business.name == "nemlig")
    assert nemlig.is_online
    assert nemlig.nearest_store is None


def test_distance_none_without_coordinates(stores):
    assert distance_km(Location(near="Odense"), stores[0]) is None
