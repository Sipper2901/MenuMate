"""Tilbud fra den officielle eTilbudsavis-MCP (https://etilbudsavis.dk/mcp).

Tjenesten er åben og skrivebeskyttet og kræver ingen login. Klienten her taler
MCP over HTTP (Streamable HTTP) og bruger kun tre af værktøjerne:
``publications_list``, ``stores_search`` og ``offers_search``.

Selve netværkskaldet sendes ind udefra (``Transport``), så klienten kan testes
uden netværk, og så Home Assistant kan bruge sin egen HTTP-session.
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..geo import Location
from ..models import Business, Offer, Store
from ..units import local_date
from .base import ProviderError

_LOGGER = logging.getLogger(__name__)

MCP_URL = "https://etilbudsavis.dk/mcp"
PROTOCOL_VERSION = "2025-06-18"
CLIENT_NAME = "menumate"


def _manifest_version() -> str:
    """Versionen står kun i manifest.json, så den ikke skal rettes flere steder."""
    try:
        manifest = Path(__file__).resolve().parents[2] / "manifest.json"
        return str(json.loads(manifest.read_text(encoding="utf-8"))["version"])
    except (OSError, ValueError, KeyError):
        return "0"


CLIENT_VERSION = _manifest_version()
_ID_BATCH = 20  # værktøjerne tager højst 20 butiks-id'er ad gangen
_QUERY_BATCH = 10  # og højst 10 søgeord


@dataclass(slots=True)
class HttpResponse:
    status: int
    headers: dict[str, str]  # nøgler i små bogstaver
    text: str


Transport = Callable[[str, dict[str, str], str], Awaitable[HttpResponse]]


class McpError(ProviderError):
    """MCP-tjenesten svarede med en fejl."""


def _parse_body(text: str, request_id: int | None) -> dict[str, Any]:
    """Læs et svar, som enten er ren JSON eller en SSE-strøm (``data: {...}``)."""
    stripped = text.strip()
    if not stripped:
        raise McpError("Tomt svar fra MCP-tjenesten")
    candidates: list[str] = []
    if stripped.startswith("{") or stripped.startswith("["):
        candidates.append(stripped)
    else:
        data_lines: list[str] = []
        for line in stripped.splitlines():
            if line.startswith("data:"):
                data_lines.append(line[5:].strip())
            elif not line.strip() and data_lines:
                candidates.append("\n".join(data_lines))
                data_lines = []
        if data_lines:
            candidates.append("\n".join(data_lines))

    for candidate in candidates:
        try:
            message = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        messages = message if isinstance(message, list) else [message]
        for item in messages:
            if isinstance(item, dict) and (request_id is None or item.get("id") == request_id):
                return item
    raise McpError("Svaret fra MCP-tjenesten kunne ikke læses")


@dataclass(slots=True)
class McpClient:
    transport: Transport
    url: str = MCP_URL
    _session_id: str | None = field(default=None, init=False)
    _protocol: str = field(default=PROTOCOL_VERSION, init=False)
    _next_id: int = field(default=1, init=False)
    _ready: bool = field(default=False, init=False)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, init=False)

    def _headers(self) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": f"{CLIENT_NAME}/{CLIENT_VERSION}",
        }
        if self._ready:
            headers["MCP-Protocol-Version"] = self._protocol
        if self._session_id:
            headers["Mcp-Session-Id"] = self._session_id
        return headers

    async def _post(self, payload: dict[str, Any]) -> HttpResponse:
        try:
            return await self.transport(self.url, self._headers(), json.dumps(payload))
        except McpError:
            raise
        except Exception as err:  # netværksfejl mv. kommer fra transporten
            raise McpError(f"Kunne ikke kontakte eTilbudsavis: {err}") from err

    async def initialize(self) -> None:
        self._ready = False
        self._session_id = None
        request_id = self._next_id
        self._next_id += 1
        response = await self._post(
            {
                "jsonrpc": "2.0",
                "id": request_id,
                "method": "initialize",
                "params": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {},
                    "clientInfo": {"name": CLIENT_NAME, "version": CLIENT_VERSION},
                },
            }
        )
        if response.status != 200:
            raise McpError(f"Initialisering fejlede (HTTP {response.status})")
        message = _parse_body(response.text, request_id)
        if "error" in message:
            raise McpError(f"Initialisering fejlede: {message['error']}")
        result = message.get("result") or {}
        self._protocol = str(result.get("protocolVersion") or PROTOCOL_VERSION)
        self._session_id = response.headers.get("mcp-session-id")
        self._ready = True
        # Meddel serveren, at vi er klar. Svaret er normalt 202 uden indhold.
        await self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        """Kald et værktøj og returnér dets resultat som Python-data."""
        async with self._lock:
            if not self._ready:
                await self.initialize()
            for attempt in (1, 2):
                request_id = self._next_id
                self._next_id += 1
                response = await self._post(
                    {
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "method": "tools/call",
                        "params": {"name": name, "arguments": arguments},
                    }
                )
                # Sessionen kan være udløbet: start forfra én gang.
                if response.status in (400, 404) and self._session_id and attempt == 1:
                    _LOGGER.debug("MCP-session udløbet, starter ny")
                    await self.initialize()
                    continue
                break
            if response.status == 429:
                raise McpError("eTilbudsavis beder os vente (for mange kald)")
            if response.status != 200:
                raise McpError(f"{name} fejlede (HTTP {response.status})")
            message = _parse_body(response.text, request_id)
            return _tool_result(name, message)


def _tool_result(name: str, message: dict[str, Any]) -> Any:
    if "error" in message:
        raise McpError(f"{name}: {message['error']}")
    result = message.get("result") or {}
    content = result.get("content") or []
    text = "\n".join(
        c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"
    )
    if result.get("isError"):
        raise McpError(f"{name}: {text[:200] or 'ukendt fejl'}")
    structured = result.get("structuredContent")
    if isinstance(structured, (dict, list)):
        return structured
    if not text.strip():
        raise McpError(f"{name}: tomt resultat")
    try:
        return json.loads(text)
    except json.JSONDecodeError as err:
        raise McpError(f"{name}: svaret er ikke JSON") from err


# --- oversættelse af svar ------------------------------------------------------


def parse_offer(raw: dict[str, Any]) -> Offer:
    business = raw.get("business") or {}
    return Offer(
        id=str(raw["id"]),
        name=str(raw.get("name") or ""),
        description=str(raw.get("description") or ""),
        business_id=str(business.get("id") or ""),
        business_name=str(business.get("name") or ""),
        price=_number(raw.get("price")),
        app_price=_number(raw.get("appPrice")),
        unit_price=_number(raw.get("unitPrice")),
        base_unit=raw.get("baseUnit"),
        valid_from=local_date(raw.get("validFrom")),
        valid_until=local_date(raw.get("validUntil")),
        source=str(raw.get("source") or "publication"),
        link=raw.get("link"),
    )


def parse_store(raw: dict[str, Any]) -> Store:
    business = raw.get("business") or {}
    coords = raw.get("coordinates") or {}
    return Store(
        id=str(raw["id"]),
        business_id=str(business.get("id") or ""),
        business_name=str(business.get("name") or ""),
        name=str(raw.get("name") or ""),
        address=str(raw.get("streetAddress") or ""),
        postal_code=str(raw.get("postalCode") or ""),
        city=str(raw.get("city") or ""),
        latitude=_number(coords.get("latitude")),
        longitude=_number(coords.get("longitude")),
    )


def parse_groceries(data: dict[str, Any]) -> list[Business]:
    """Dagligvarekæder fra ``publications_list``. Kun kæder med kategorien "groceries"."""
    result: list[Business] = []
    for category in data.get("categories") or []:
        if category.get("id") != "groceries":
            continue
        for business in category.get("businesses") or []:
            if business.get("id") and business.get("name"):
                result.append(Business(str(business["id"]), str(business["name"])))
    return result


def _number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _location_args(location: Location) -> dict[str, Any]:
    if location.has_coordinates:
        return {"coordinates": {"latitude": location.latitude, "longitude": location.longitude}}
    return {"near": location.near}


def _chunks(items: list[Any], size: int) -> list[list[Any]]:
    return [items[i : i + size] for i in range(0, len(items), size)]


class TjekMcpProvider:
    """``OfferProvider`` oven på eTilbudsavis' MCP."""

    def __init__(self, client: McpClient) -> None:
        self._client = client

    async def list_groceries(self, location: Location) -> list[Business]:
        data = await self._client.call_tool(
            "publications_list", {**_location_args(location), "limit": 100}
        )
        if not isinstance(data, dict):
            raise McpError("publications_list: uventet svar")
        return parse_groceries(data)

    async def find_stores(
        self, location: Location, radius_km: float, business_ids: list[str]
    ) -> list[Store]:
        stores: list[Store] = []
        radius_m = max(100, round(radius_km * 1000))
        for batch in _chunks(business_ids, _ID_BATCH):
            data = await self._client.call_tool(
                "stores_search",
                {
                    **_location_args(location),
                    "maxRadiusMeters": radius_m,
                    "businessIds": batch,
                    "limit": 100,
                },
            )
            raw_stores = data.get("stores") if isinstance(data, dict) else None
            if not isinstance(raw_stores, list):
                raise McpError("stores_search: uventet svar")
            stores.extend(parse_store(s) for s in raw_stores if isinstance(s, dict) and s.get("id"))
        return stores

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
        result: dict[str, list[Offer]] = {q: [] for q in queries}
        for id_batch in _chunks(business_ids, _ID_BATCH):
            for query_batch in _chunks(queries, _QUERY_BATCH):
                arguments: dict[str, Any] = {
                    **_location_args(location),
                    "queries": query_batch,
                    "businessIds": id_batch,
                    "limit": limit,
                }
                if department:
                    arguments["department"] = department
                if sort:
                    arguments["sort"] = sort
                data = await self._client.call_tool("offers_search", arguments)
                entries = data.get("queries") if isinstance(data, dict) else None
                if not isinstance(entries, list):
                    raise McpError("offers_search: uventet svar")
                for entry in entries:
                    query = entry.get("query")
                    if query not in result:
                        continue
                    result[query].extend(
                        parse_offer(o)
                        for o in entry.get("offers") or []
                        if isinstance(o, dict) and o.get("id")
                    )
        return result
