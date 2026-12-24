"""Falske kilder og AI til tests."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import timedelta
from typing import Any

from engine.geo import Location
from engine.matcher import name_matches
from engine.models import Business, Offer, Store
from engine.providers.base import ProviderError
from engine.providers.tjek_mcp import parse_groceries, parse_offer, parse_store
from engine.title_check import missing_from_title

from .conftest import load_json


class Clock:
    """Så langt flyttes tilbuddenes datoer. Testene i ``ha`` kører med dagens dato og sætter den."""

    shift = timedelta(0)


def moved(offer: Offer) -> Offer:
    return replace(
        offer,
        valid_from=offer.valid_from and offer.valid_from + Clock.shift,
        valid_until=offer.valid_until and offer.valid_until + Clock.shift,
    )


class FakeProvider:
    """Svarer ud fra de optagede data i tests/fixtures."""

    def __init__(self, *, fail: str | None = None) -> None:
        self.fail = fail
        self.offer_calls: list[dict[str, Any]] = []
        self._offers: list[Offer] = []
        for entry in load_json("offers_real.json")["queries"]:
            self._offers.extend(moved(parse_offer(o)) for o in entry["offers"])
        self._stores = [parse_store(s) for s in load_json("stores.json")["stores"]]
        self._groceries = parse_groceries(load_json("publications.json"))

    async def list_groceries(self, location: Location) -> list[Business]:
        if self.fail == "groceries":
            raise ProviderError("nede")
        return list(self._groceries)

    async def find_stores(
        self, location: Location, radius_km: float, business_ids: list[str]
    ) -> list[Store]:
        if self.fail == "stores":
            raise ProviderError("nede")
        return [s for s in self._stores if s.business_id in business_ids]

    async def search_offers(
        self,
        location: Location,
        business_ids: list[str],
        queries: list[str],
        department: str | None,
        limit: int = 24,
        *,
        sort: str | None = None,
    ) -> dict[str, list[Offer]]:
        if self.fail == "offers":
            raise ProviderError("nede")
        self.offer_calls.append(
            {"queries": list(queries), "department": department, "business_ids": list(business_ids)}
        )
        seen: dict[str, Offer] = {}
        result: dict[str, list[Offer]] = {}
        for query in queries:
            found = [
                o
                for o in self._offers
                if o.business_id in business_ids and name_matches(query, o.name)
            ]
            for o in found:
                seen[o.id] = o
            result[query] = found
        return result


def dish_json(
    name: str,
    minutes: int = 30,
    ingredients: list[dict] | None = None,
    steps: list[str] | None = None,
) -> dict:
    if ingredients is None:
        # Standardvarerne er bare fyld; det, navnet lover (fx «laks»), kommer med, så retten
        # ikke afvises af tjekket af navn og ingredienser.
        ingredients = [
            {"name": "kartofler", "amount": 800, "unit": "g"},
            {"name": "løg", "amount": 2, "unit": "stk"},
            {"name": "salt", "amount": 1, "unit": "tsk"},
        ] + [
            {"name": word, "amount": 300, "unit": "g"}
            for word in missing_from_title(name, ["kartofler", "løg", "salt"])
        ]
    return {
        "name": name,
        "minutes": minutes,
        "description": f"{name} til hverdag",
        "ingredients": ingredients
        or [
            {"name": "kartofler", "amount": 800, "unit": "g"},
            {"name": "løg", "amount": 2, "unit": "stk"},
            {"name": "salt", "amount": 1, "unit": "tsk"},
        ],
        "steps": steps or ["Skræl kartoflerne", "Kog dem", "Server"],
    }


class FakeAI:
    """Giver retter i rækkefølge. Hvert kald returnerer de næste ``per_call`` retter."""

    def __init__(self, dishes: list[dict], per_call: int = 100, wrap: str = "json") -> None:
        self.dishes = dishes
        self.per_call = per_call
        self.wrap = wrap
        self.prompts: list[str] = []
        self._index = 0

    async def __call__(self, prompt: str) -> str:
        self.prompts.append(prompt)
        chunk = self.dishes[self._index : self._index + self.per_call]
        self._index += self.per_call
        body = json.dumps({"dishes": chunk}, ensure_ascii=False)
        if self.wrap == "fenced":
            return f"Her er forslagene:\n```json\n{body}\n```\nGod fornøjelse!"
        return body


CHAINS = {
    "n1": ("Netto", 55.397, 10.391),
    "r1": ("REMA 1000", 55.398, 10.393),
    "l1": ("Lidl", 55.402, 10.396),
    "f1": ("føtex", 55.407, 10.402),
}


class StoreProvider:
    """Flere kæder med egne priser, så butiksvalg kan afprøves.

    ``prices`` er nøglet på kædens id, derefter på ingrediens: kr. pr. kg.
    """

    def __init__(self, prices: dict[str, dict[str, float]], chains: dict | None = None) -> None:
        from datetime import date

        self.chains = chains or CHAINS
        self.search_calls: list[dict[str, Any]] = []
        self._offers: list[Offer] = []
        for business_id, items in prices.items():
            name = self.chains[business_id][0]
            for query, price in items.items():
                self._offers.append(
                    Offer(
                        id=f"{business_id}-{query}",
                        name=f"{query.capitalize()} 1 kg",
                        description="",
                        business_id=business_id,
                        business_name=name,
                        price=price,
                        app_price=None,
                        unit_price=price,
                        base_unit="kilogram",
                        valid_from=date(2026, 12, 17) + Clock.shift,
                        valid_until=date(2026, 12, 27) + Clock.shift,
                        source="publication",
                    )
                )

    async def list_groceries(self, location: Location) -> list[Business]:
        return [Business(i, c[0]) for i, c in self.chains.items()]

    async def find_stores(
        self, location: Location, radius_km: float, business_ids: list[str]
    ) -> list[Store]:
        return [
            Store(i, i, c[0], c[0], "Vej 1", "5000", "Odense", c[1], c[2])
            for i, c in self.chains.items()
            if i in business_ids
        ]

    async def search_offers(
        self,
        location: Location,
        business_ids: list[str],
        queries: list[str],
        department: str | None,
        limit: int = 24,
        *,
        sort: str | None = None,
    ) -> dict[str, list[Offer]]:
        self.search_calls.append(
            {"queries": list(queries), "department": department, "business_ids": list(business_ids)}
        )
        return {
            q: [
                o for o in self._offers if o.business_id in business_ids and name_matches(q, o.name)
            ]
            for q in queries
        }
