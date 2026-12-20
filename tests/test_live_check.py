"""Kør live_check.py mod en lokal falsk MCP-server over rigtig HTTP (urllib)."""

from __future__ import annotations

import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from engine.matcher import name_matches

from .conftest import load_json

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "live_check.py"


def _load_script():
    spec = importlib.util.spec_from_file_location("live_check", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _tool(name: str, args: dict):
    if name == "publications_list":
        return load_json("publications.json")
    if name == "stores_search":
        wanted = set(args.get("businessIds", []))
        stores = [s for s in load_json("stores.json")["stores"] if s["business"]["id"] in wanted]
        return {"stores": stores}
    if name == "offers_search":
        wanted = set(args.get("businessIds", []))
        offers = [
            o
            for entry in load_json("offers_real.json")["queries"]
            for o in entry["offers"]
            if o["business"]["id"] in wanted
        ]
        return {
            "queries": [
                {"query": q, "offers": [o for o in offers if name_matches(q, o["name"])]}
                for q in args["queries"]
            ]
        }
    raise AssertionError(name)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # stilhed i testoutput
        pass

    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        method = payload["method"]
        if method == "notifications/initialized":
            self.send_response(202)
            self.end_headers()
            return
        if method == "initialize":
            result = {"protocolVersion": "2025-06-18", "capabilities": {}}
        else:
            params = payload["params"]
            data = _tool(params["name"], params["arguments"])
            result = {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}]}
        body = json.dumps({"jsonrpc": "2.0", "id": payload["id"], "result": result}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Mcp-Session-Id", "abc")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@pytest.fixture
def server(socket_enabled):
    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_port}/mcp"
    httpd.shutdown()
    thread.join()


async def test_live_check_runs_end_to_end(server, capsys):
    script = _load_script()
    args = script.argparse.Namespace(near="5000 Odense C", radius=5.0, plan=True, url=server)
    assert await script.run(args) == 0
    out = capsys.readouterr().out
    assert "1) Kæder i nærheden" in out
    assert "REMA 1000" in out
    assert "Indkøbsliste" in out
    assert "Skønnet pris" in out


async def test_live_check_reports_connection_failure(socket_enabled):
    script = _load_script()
    args = script.argparse.Namespace(
        near="Odense", radius=5.0, plan=False, url="http://127.0.0.1:9/"
    )
    with pytest.raises(script.ProviderError):
        await script.run(args)
