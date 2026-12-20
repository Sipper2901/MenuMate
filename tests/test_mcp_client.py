"""MCP-klienten testes mod en falsk server, så vi ikke rammer nettet."""

import json

import pytest

from engine.geo import Location
from engine.providers.base import ProviderError
from engine.providers.tjek_mcp import (
    HttpResponse,
    McpClient,
    McpError,
    TjekMcpProvider,
    parse_offer,
)

from .conftest import load_json


def rpc_result(request_id, payload, *, structured=False):
    result = (
        {"structuredContent": payload, "content": []}
        if structured
        else {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}]}
    )
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


class FakeServer:
    """Svarer som en MCP-server med sessioner. ``sse`` pakker svar ind som event-stream."""

    def __init__(self, tools: dict, *, sse: bool = False, session: bool = True):
        self.tools = tools
        self.sse = sse
        self.session = session
        self.requests: list[tuple[dict, dict]] = []
        self.sessions_created = 0
        self.expire_next = False

    async def __call__(self, url: str, headers: dict, body: str) -> HttpResponse:
        payload = json.loads(body)
        self.requests.append((headers, payload))
        method = payload["method"]
        if method == "initialize":
            self.sessions_created += 1
            reply = {
                "jsonrpc": "2.0",
                "id": payload["id"],
                "result": {"protocolVersion": "2025-06-18", "capabilities": {}},
            }
            resp_headers = {"mcp-session-id": f"s{self.sessions_created}"} if self.session else {}
            return HttpResponse(200, resp_headers, self._wrap(reply))
        if method == "notifications/initialized":
            return HttpResponse(202, {}, "")
        if method == "tools/call":
            if self.expire_next:
                self.expire_next = False
                return HttpResponse(404, {}, "session not found")
            name = payload["params"]["name"]
            handler = self.tools[name]
            data = handler(payload["params"]["arguments"])
            if isinstance(data, HttpResponse):
                return data
            return HttpResponse(200, {}, self._wrap(rpc_result(payload["id"], data)))
        raise AssertionError(method)

    def _wrap(self, message: dict) -> str:
        text = json.dumps(message, ensure_ascii=False)
        return f"event: message\ndata: {text}\n\n" if self.sse else text


def offers_tool(args):
    entries = load_json("offers_real.json")["queries"]
    wanted = {q: [] for q in args["queries"]}
    for entry in entries:
        if entry["query"] in wanted:
            wanted[entry["query"]] = entry["offers"]
    return {"queries": [{"query": q, "offers": o} for q, o in wanted.items()]}


TOOLS = {
    "publications_list": lambda a: load_json("publications.json"),
    "stores_search": lambda a: load_json("stores.json"),
    "offers_search": offers_tool,
}


@pytest.mark.parametrize("sse", [False, True])
async def test_handshake_and_session_headers(sse):
    server = FakeServer(TOOLS, sse=sse)
    client = McpClient(server)
    data = await client.call_tool("publications_list", {"near": "5000"})
    assert data["near"] == "5000 Odense C"

    methods = [p["method"] for _, p in server.requests]
    assert methods == ["initialize", "notifications/initialized", "tools/call"]
    init_headers = server.requests[0][0]
    assert "text/event-stream" in init_headers["Accept"]
    assert "Mcp-Session-Id" not in init_headers
    call_headers = server.requests[2][0]
    assert call_headers["Mcp-Session-Id"] == "s1"
    assert call_headers["MCP-Protocol-Version"] == "2025-06-18"


async def test_works_without_session_header():
    server = FakeServer(TOOLS, session=False)
    client = McpClient(server)
    await client.call_tool("publications_list", {})
    assert "Mcp-Session-Id" not in server.requests[-1][0]


async def test_initializes_only_once():
    server = FakeServer(TOOLS)
    client = McpClient(server)
    await client.call_tool("publications_list", {})
    await client.call_tool("stores_search", {})
    assert server.sessions_created == 1


async def test_expired_session_restarts_once():
    server = FakeServer(TOOLS)
    client = McpClient(server)
    await client.call_tool("publications_list", {})
    server.expire_next = True
    data = await client.call_tool("stores_search", {})
    assert "stores" in data
    assert server.sessions_created == 2


async def test_structured_content_is_preferred():
    def handler(_):
        return HttpResponse(
            200,
            {},
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "result": {
                        "structuredContent": {"ok": True},
                        "content": [{"type": "text", "text": "ikke json"}],
                    },
                }
            ),
        )

    client = McpClient(FakeServer({"x": handler}))
    assert await client.call_tool("x", {}) == {"ok": True}


@pytest.mark.parametrize(
    "response",
    [
        HttpResponse(500, {}, "fejl"),
        HttpResponse(429, {}, "for mange"),
        HttpResponse(200, {}, ""),
        HttpResponse(200, {}, "ikke json"),
        HttpResponse(
            200,
            {},
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "result": {"isError": True, "content": [{"type": "text", "text": "dårligt"}]},
                }
            ),
        ),
        HttpResponse(
            200,
            {},
            json.dumps({"jsonrpc": "2.0", "id": 2, "error": {"code": -32602, "message": "x"}}),
        ),
        HttpResponse(
            200,
            {},
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "result": {"content": [{"type": "text", "text": "ikke json"}]},
                }
            ),
        ),
    ],
)
async def test_errors_become_mcp_error(response):
    client = McpClient(FakeServer({"x": lambda _: response}))
    with pytest.raises(McpError):
        await client.call_tool("x", {})


async def test_network_failure_becomes_mcp_error():
    async def broken(url, headers, body):
        raise OSError("ingen forbindelse")

    with pytest.raises(McpError, match="ingen forbindelse"):
        await McpClient(broken).call_tool("x", {})


async def test_mcp_error_is_a_provider_error():
    assert issubclass(McpError, ProviderError)


# --- udbyderen ------------------------------------------------------------------


async def test_provider_lists_groceries_and_stores():
    server = FakeServer(TOOLS)
    provider = TjekMcpProvider(McpClient(server))
    here = Location(near="5000 Odense C")

    groceries = await provider.list_groceries(here)
    assert {b.name for b in groceries} >= {"REMA 1000", "365discount", "Lidl"}

    stores = await provider.find_stores(here, 4.0, [b.id for b in groceries])
    assert stores[0].business_name == "REMA 1000"
    assert stores[0].latitude == pytest.approx(55.3961, abs=1e-3)

    call = server.requests[-1][1]["params"]
    assert call["name"] == "stores_search"
    assert call["arguments"]["maxRadiusMeters"] == 4000
    assert call["arguments"]["near"] == "5000 Odense C"
    assert "coordinates" not in call["arguments"]


async def test_provider_prefers_coordinates_when_known():
    server = FakeServer(TOOLS)
    provider = TjekMcpProvider(McpClient(server))
    await provider.find_stores(Location(near="Odense", latitude=55.4, longitude=10.4), 2, ["a"])
    args = server.requests[-1][1]["params"]["arguments"]
    assert args["coordinates"] == {"latitude": 55.4, "longitude": 10.4}
    assert "near" not in args


async def test_provider_batches_ids_and_queries():
    server = FakeServer(TOOLS)
    provider = TjekMcpProvider(McpClient(server))
    ids = [f"b{i}" for i in range(45)]
    queries = [f"q{i}" for i in range(12)]
    result = await provider.search_offers(Location(near="Odense"), ids, queries, "colonial", 10)
    calls = [p["params"] for _, p in server.requests if p["method"] == "tools/call"]
    assert len(calls) == 3 * 2  # 3 id-grupper à 20, 2 søgegrupper à 10
    assert all(len(c["arguments"]["businessIds"]) <= 20 for c in calls)
    assert all(len(c["arguments"]["queries"]) <= 10 for c in calls)
    assert all(c["arguments"]["department"] == "colonial" for c in calls)
    assert set(result) == set(queries)


async def test_provider_parses_offers():
    provider = TjekMcpProvider(McpClient(FakeServer(TOOLS)))
    result = await provider.search_offers(
        Location(near="Odense"), ["71c90"], ["hakket oksekød"], None
    )
    offers = result["hakket oksekød"]
    assert len(offers) == 5
    app_only = next(o for o in offers if o.id == "q6lJ89lwt5CMFu4y8_XV9")
    assert app_only.price is None
    assert app_only.app_price == 29
    assert app_only.valid_from.isoformat() == "2026-12-22"


async def test_provider_rejects_unexpected_shapes():
    server = FakeServer({"stores_search": lambda a: {"hello": 1}, "offers_search": lambda a: [1]})
    provider = TjekMcpProvider(McpClient(server))
    with pytest.raises(McpError):
        await provider.find_stores(Location(near="Odense"), 2, ["a"])
    with pytest.raises(McpError):
        await provider.search_offers(Location(near="Odense"), ["a"], ["x"], None)


def test_parse_offer_handles_missing_fields():
    offer = parse_offer({"id": "x", "business": {"id": "b", "name": "B"}})
    assert offer.name == ""
    assert offer.price is None
    assert offer.valid_until is None


def test_version_is_the_same_everywhere():
    import json
    import tomllib
    from pathlib import Path

    from engine.providers.tjek_mcp import CLIENT_VERSION

    root = Path(__file__).resolve().parents[1]
    manifest = json.loads((root / "custom_components/menumate/manifest.json").read_text())
    project = tomllib.loads((root / "pyproject.toml").read_text())
    card = (root / "custom_components/menumate/frontend/menumate-card.js").read_text()
    assert CLIENT_VERSION == manifest["version"] == project["project"]["version"]
    assert f'const CARD_VERSION = "{CLIENT_VERSION}";' in card
