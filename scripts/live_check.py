#!/usr/bin/env python3
"""Test MenuMate mod den rigtige eTilbudsavis-MCP – uden Home Assistant.

Kræver kun Python 3.12+ (ingen pakker). Kør fra mappen med repoet:

    python3 scripts/live_check.py --near "5000 Odense C" --radius 5
    python3 scripts/live_check.py --near "5000 Odense C" --radius 5 --plan

Uden ``--plan`` testes kun forbindelsen: kæder i nærheden og tilbud på nogle
almindelige varer, med den enhedspris MenuMate selv regner ud. Med ``--plan``
laves også en komplet menu og indkøbsliste ud fra tre faste eksempelretter
(der bruges ingen AI), så du kan se hele kæden virke på rigtige tilbud.
Dette script skriver ikke noget og ændrer ikke noget.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "custom_components" / "menumate"))

from engine.geo import Location, nearby_chains
from engine.history import History, RepeatRules
from engine.models import Person, Sex
from engine.pantry import Pantry
from engine.providers.base import ProviderError
from engine.providers.tjek_mcp import (
    MCP_URL,
    HttpResponse,
    McpClient,
    TjekMcpProvider,
)
from engine.service import PlanSettings, make_plan
from engine.units import is_usable_on, price_offer

SAMPLE_QUERIES = ["hakket oksekød", "kyllingebryst", "kartofler", "løg", "pasta", "mælk"]

SAMPLE_DISHES = """{"dishes": [
 {"name": "Frikadeller med kartofler", "minutes": 40, "description": "Klassiker",
  "ingredients": [{"name": "hakket svinekød", "amount": 500, "unit": "g"},
                  {"name": "kartofler", "amount": 800, "unit": "g"},
                  {"name": "løg", "amount": 2, "unit": "stk"}],
  "steps": ["Rør farsen", "Steg", "Kog kartoflerne"]},
 {"name": "Kyllingegryde med ris", "minutes": 35, "description": "Nem gryderet",
  "ingredients": [{"name": "kyllingebryst", "amount": 600, "unit": "g"},
                  {"name": "ris", "amount": 300, "unit": "g"},
                  {"name": "løg", "amount": 1, "unit": "stk"}],
  "steps": ["Brun kyllingen", "Tilsæt ris og vand", "Lad simre"]},
 {"name": "Spaghetti med kødsovs", "minutes": 30, "description": "Børnefavorit",
  "ingredients": [{"name": "hakket oksekød", "amount": 400, "unit": "g"},
                  {"name": "spaghetti", "amount": 400, "unit": "g"},
                  {"name": "hakkede tomater", "amount": 800, "unit": "g"}],
  "steps": ["Brun kødet", "Tilsæt tomater", "Kog pasta"]}
]}"""


def _post(url: str, headers: dict[str, str], body: str) -> HttpResponse:
    request = urllib.request.Request(url, data=body.encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return HttpResponse(
                response.status,
                {k.lower(): v for k, v in response.headers.items()},
                response.read().decode("utf-8", "replace"),
            )
    except urllib.error.HTTPError as err:
        return HttpResponse(
            err.code, {k.lower(): v for k, v in err.headers.items()}, err.read().decode()
        )


async def transport(url: str, headers: dict[str, str], body: str) -> HttpResponse:
    return await asyncio.to_thread(_post, url, headers, body)


def kr(value: float | None) -> str:
    return "–" if value is None else f"{value:.2f}".replace(".", ",")


async def run(args: argparse.Namespace) -> int:
    location = Location(near=args.near)
    provider = TjekMcpProvider(McpClient(transport, url=args.url))
    today = date.today()

    print(f"1) Kæder i nærheden af {args.near} (radius {args.radius:g} km)")
    groceries = await provider.list_groceries(location)
    print(f"   {len(groceries)} dagligvarekæder i kilden")
    stores = await provider.find_stores(location, args.radius, [g.id for g in groceries])
    chains = nearby_chains(location, groceries, stores, args.radius)
    if not chains:
        print("   Ingen kæder fundet inden for radius – prøv en større radius.")
        return 1
    for chain in chains:
        where = chain.nearest_store.city if chain.nearest_store else "?"
        distance = (
            f"{chain.distance_km:.1f} km" if chain.distance_km is not None else "inden for radius"
        )
        print(f"   - {chain.business.name} ({where}, {distance})")

    print("\n2) Tilbud (kun dem, der gælder i dag eller starter inden for 2 dage)")
    ids = [c.business.id for c in chains]
    found = await provider.search_offers(location, ids, SAMPLE_QUERIES, "meat-and-fish", 12)
    found.update(
        await provider.search_offers(location, ids, ["kartofler", "løg", "pasta", "mælk"], None, 12)
    )
    for query in SAMPLE_QUERIES:
        priced = [price_offer(o) for o in found.get(query, []) if is_usable_on(o, today)]
        ranked = sorted((p for p in priced if p.rankable), key=lambda p: p.unit_price)
        print(f"   {query}: {len(priced)} tilbud, {len(ranked)} med brugbar enhedspris")
        for p in ranked[:3]:
            flag = " (mistænkelig)" if p.suspicious else ""
            print(
                f"      {kr(p.unit_price)} kr/{p.unit}  {p.offer.business_name}: "
                f"{p.offer.name[:45]}{flag}"
            )
            for warning in p.warnings:
                print(f"         ! {warning}")

    if not args.plan:
        print("\nForbindelsen virker. Kør med --plan for at teste en hel menu.")
        return 0

    print("\n3) Hel menu med tre eksempelretter (uden AI)")

    async def ask(_prompt: str) -> str:
        return SAMPLE_DISHES

    persons = [
        Person("a", "Voksen 1", Sex.MALE, 35, today),
        Person("b", "Voksen 2", Sex.FEMALE, 33, today),
        Person("c", "Barn", Sex.MALE, 7, today),
    ]
    outcome = await make_plan(
        ask=ask,
        provider=provider,
        location=location,
        persons=persons,
        pantry=Pantry(),
        history=History(),
        settings=PlanSettings(dinners=3, radius_km=args.radius, rules=RepeatRules()),
        today=today,
    )
    for dinner in outcome.dinners:
        print(f"   {dinner.day:%a %d/%m}: {dinner.dish.name} ({dinner.dish.minutes} min)")
    print("\n   Indkøbsliste:")
    for item in outcome.shopping.to_buy:
        where = f" – {item.store}, ca. {kr(item.price)} kr" if item.store else " – ingen tilbud"
        print(f"   - {item.display}{where}")
    print(f"\n   Skønnet pris for varer med tilbud: {kr(outcome.shopping.estimated_total)} kr")
    for note in outcome.notes:
        print(f"   note: {note}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--near", required=True, help='by eller postnummer, fx "5000 Odense C"')
    parser.add_argument("--radius", type=float, default=5.0, help="radius i km (standard 5)")
    parser.add_argument("--plan", action="store_true", help="lav også en hel menu")
    parser.add_argument("--url", default=MCP_URL, help="MCP-adresse (standard: den officielle)")
    args = parser.parse_args()
    try:
        return asyncio.run(run(args))
    except ProviderError as err:
        print(f"\nFEJL: {err}", file=sys.stderr)
        print("Send gerne teksten ovenfor til mig, så retter jeg klienten.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
