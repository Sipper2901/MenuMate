"""eTilbudsavis og REMA 1000, læst med appens egen kode."""

import asyncio
import json
import sys
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path += [str(ROOT / "scripts"), str(ROOT / "custom_components/menumate")]

from live_check import transport  # noqa: E402

from engine.geo import Location, nearby_chains  # noqa: E402
from engine.providers.tjek_mcp import McpClient, TjekMcpProvider  # noqa: E402
from engine.rema import MIN_ITEMS, REMA_URL, parse_page  # noqa: E402
from engine.units import is_usable_on, price_offer  # noqa: E402


async def offers() -> str:
    provider = TjekMcpProvider(McpClient(transport))
    place, today = Location(near="8000 Aarhus C"), date.today()
    groceries = await provider.list_groceries(place)
    stores = await provider.find_stores(place, 5, [g.id for g in groceries])
    chains = nearby_chains(place, groceries, stores, 5)
    assert len(chains) >= 3, f"kun {len(chains)} kæder i {len(stores)} butikker"
    ids = [c.business.id for c in chains]
    found = await provider.search_offers(place, ids, ["kartofler", "ost", "mælk", "brød"], None, 12)
    rows = [price_offer(o) for hits in found.values() for o in hits if is_usable_on(o, today)]
    good = [p for p in rows if p.rankable]
    assert good, f"ingen af {len(rows)} tilbud har en pris, der kan regnes på"
    return f"{len(chains)} kæder, {len(good)} tilbud med pris"


async def rema() -> str:
    head = {"User-Agent": "MenuMate (+https://github.com/Sipper2901/MenuMate)"}
    request = urllib.request.Request(REMA_URL.format(page=1), headers=head)

    def read():
        try:
            with urllib.request.urlopen(request, timeout=40) as answer:
                return json.load(answer)
        except urllib.error.HTTPError as err:
            raise RuntimeError(f"HTTP {err.code}") from err

    items, last = parse_page(await asyncio.to_thread(read))
    today = date.today()
    priced = [i for i in items if i.price_on(today)]
    assert len(priced) > 50, f"kun {len(priced)} af {len(items)} varer har en pris i dag"
    assert last * 100 >= MIN_ITEMS, f"kun {last} sider"
    return f"{len(priced)} varer med pris på første side af {last}"


CHECKS = {"eTilbudsavis": offers, "REMA 1000": rema}
