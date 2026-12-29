"""Kogevisningen bliver åben, når Home Assistant genstarter midt i maden."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

CARD = Path(__file__).resolve().parent.parent / "custom_components/menumate/frontend"

COOK = """
globalThis.HTMLElement = class { attachShadow() { return (this.shadowRoot = {}); } };
globalThis.window = globalThis;
const made = {};
globalThis.customElements = {
  get: (n) => made[n] || n === "home-assistant",
  define: (n, c) => (made[n] = c),
};
await import(process.argv[1]);
const cook = new made["menumate-cook"]();
const timer = { id: "u", name: "Ris", ends: new Date(Date.now() + 6e5).toISOString() };
const dinner = { date: "2026-12-29", dish: "Ris", steps: ["Kog"] };
const menu = { state: "1", attributes: { dinners: [dinner], timers: [timer] } };
const card = { _hass: { connected: true, states: { "sensor.m": menu } } };
card._ids = () => ({ menu: "sensor.m" });
Object.assign(cook, { _card: card, _date: dinner.date, _known: new Map(), _ringing: new Map() });
const seen = [];
const look = (states, connected = true) => {
  card._hass = { connected, states };
  seen.push([!!cook._dinner(), cook._timers().length]);
};
look({ "sensor.m": menu });
look({ "sensor.m": menu }, false);
look({});
look({ "sensor.m": { state: "unavailable", attributes: {} } });
look({ "sensor.m": menu });
look({ "sensor.m": { state: "0", attributes: { dinners: [], timers: [] } } });
look({});
console.log(JSON.stringify(seen));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node er ikke installeret")
def test_cook_mode_survives_a_restart(tmp_path):
    card = tmp_path / "card.mjs"
    card.write_text((CARD / "menumate-card.js").read_text(encoding="utf-8"), encoding="utf-8")
    result = subprocess.run(
        ["node", "--input-type=module", "-e", COOK, str(card)],
        capture_output=True,
        text=True,
        check=True,
    )
    seen = json.loads(result.stdout.splitlines()[-1])
    # Retten og uret bliver under genstarten, men ikke når retten er slettet
    assert seen == [[True, 1]] * 5 + [[False, 0]] * 2
