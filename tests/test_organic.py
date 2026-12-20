from dataclasses import replace
from datetime import date

import pytest

from engine.geo import Location
from engine.matcher import is_organic
from engine.offerbook import OfferBook

from .fakes import FakeProvider

HOME = Location(latitude=56.1285, longitude=10.1168)
TODAY = date(2026, 12, 20)


@pytest.mark.parametrize(
    ("name", "description", "expected"),
    [
        ("Økologisk flæskesteg", "", True),
        ("ØKO. HVIDLØG", "", True),
        ("Gulerødder", "Økologiske, dansk", True),
        ("Organic oats", "", True),
        ("Bio mælk", "", True),
        ("Skrabeæg", "Ø-mærket", True),
        ("Frilandsgris flæskesteg", "", False),
        ("Biff", "", False),
        ("Kyllingebryst", "Fra fritgående kyllinger", False),
    ],
)
def test_organic_is_read_from_name_and_description(name, description, expected):
    provider = FakeProvider()
    offer = replace(provider._offers[0], name=name, description=description)
    assert is_organic(offer) is expected


class _OrganicProvider(FakeProvider):
    """Samme tilbud som ellers, men med en dyrere økologisk version af alle varer."""

    def __init__(self) -> None:
        super().__init__()
        extra = []
        for offer in self._offers:
            if offer.source == "publication" and offer.price:
                extra.append(
                    replace(
                        offer,
                        id=f"{offer.id}-oeko",
                        name=f"Økologisk {offer.name}",
                        price=offer.price * 1.5,
                        app_price=None,
                        unit_price=(offer.unit_price or 0) * 1.5 or None,
                    )
                )
        self._offers = [*self._offers, *extra]


async def _lookup(mode: str, query: str = "kartofler"):
    provider = _OrganicProvider()
    ids = [b.id for b in await provider.list_groceries(HOME)]
    book = OfferBook(provider, HOME, ids, TODAY, organic=mode)
    return (await book.lookup([query])).get(query, [])


async def test_organic_off_takes_the_cheapest_whatever_it_is():
    found = await _lookup("off")
    assert found
    assert not is_organic(found[0].offer)


async def test_organic_prefer_takes_organic_when_it_exists():
    found = await _lookup("prefer")
    assert found
    assert all(is_organic(p.offer) for p in found)


async def test_organic_only_never_returns_conventional_offers():
    found = await _lookup("only")
    assert all(is_organic(p.offer) for p in found)
    # Uden økologiske tilbud er der ingen, og varen står så uden tilbud på listen
    provider = FakeProvider()
    ids = [b.id for b in await provider.list_groceries(HOME)]
    plain = OfferBook(provider, HOME, ids, TODAY, organic="only")
    result = await plain.lookup(["kartofler"])
    assert not result.get("kartofler")


async def test_organic_prefer_falls_back_to_conventional_without_organic_offers():
    provider = FakeProvider()
    ids = [b.id for b in await provider.list_groceries(HOME)]
    book = OfferBook(provider, HOME, ids, TODAY, organic="prefer")
    found = (await book.lookup(["kartofler"])).get("kartofler", [])
    assert found
    assert not any(is_organic(p.offer) for p in found)


async def test_organic_search_adds_the_oeko_variant_of_each_query():
    provider = _OrganicProvider()
    ids = [b.id for b in await provider.list_groceries(HOME)]
    await OfferBook(provider, HOME, ids, TODAY, organic="prefer").lookup(["kartofler"])
    queries = {q for call in provider.offer_calls for q in call["queries"]}
    assert "kartofler" in queries and "økologisk kartofler" in queries
    plain = FakeProvider()
    await OfferBook(plain, HOME, ids, TODAY).lookup(["kartofler"])
    assert {q for call in plain.offer_calls for q in call["queries"]} == {"kartofler"}
