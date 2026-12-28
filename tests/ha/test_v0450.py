"""0.45.0: ugens avisvarer til en liste af varer, som BarMate bruger."""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest
import voluptuous as vol
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from custom_components.menumate.engine.models import Offer
from custom_components.menumate.engine.providers.base import ProviderError

from .test_v0410 import _ask

MIXED = "Baileys, Gordons gin eller Bacardi rom"


def _offer(provider, **more) -> Offer:
    today = dt_util.now().date()
    shop = provider._groceries[0]
    base = Offer(
        id="bar-1",
        name=f"{MIXED}\n",
        description="70 cl.  1 flaske",
        business_id=shop.id,
        business_name=shop.name,
        price=89.0,
        app_price=None,
        unit_price=127.1,
        base_unit="liter",
        valid_from=today - timedelta(days=1),
        valid_until=today + timedelta(days=3),
        source="publication",
        link="https://etilbudsavis.dk/x",
    )
    return replace(base, **more)


@pytest.fixture
def shelf(hass, setup, monkeypatch):
    provider = setup.runtime_data.provider()
    near = {s.business_id for s in provider._stores}
    provider._groceries.sort(key=lambda b: b.id not in near)
    today = dt_util.now().date()
    found = [
        _offer(provider),
        _offer(provider, id="bar-2", valid_until=today - timedelta(days=1)),
        _offer(provider, id="bar-3", source="business_product"),
        _offer(provider, id="bar-4", price=None),
        _offer(provider, id="bar-5", business_id="langt-vaek"),
    ]
    asked = []

    async def search(location, business_ids, queries, department, limit=24, *, sort=None):
        asked.append((queries, department))
        return {q: found for q in queries}

    monkeypatch.setattr(provider, "search_offers", search)
    monkeypatch.setattr(setup.runtime_data, "provider", lambda: provider)
    return asked


async def test_mixed_offers_are_found_once_and_only_when_they_count(hass, setup, shelf):
    found = await _ask(hass, "find_offers", items=["gin", "rom"], department="beverages")
    (row,) = found["offers"]
    assert (row["name"], row["text"], row["price"]) == (MIXED, "70 cl. 1 flaske", 89.0)
    assert row["store"] and row["until"] and row["link"]
    assert shelf == [(["gin", "rom"], "beverages")]


async def test_limits_and_a_source_that_is_down(hass, setup, monkeypatch):
    for bad in ([], ["x"] * 21, [""], ["x" * 81]):
        with pytest.raises(vol.Invalid):
            await _ask(hass, "find_offers", items=bad)
    provider = setup.runtime_data.provider()

    async def down(*args, **kwargs):
        raise ProviderError("nede")

    monkeypatch.setattr(provider, "search_offers", down)
    monkeypatch.setattr(setup.runtime_data, "provider", lambda: provider)
    with pytest.raises(HomeAssistantError):
        await _ask(hass, "find_offers", items=["gin"])
