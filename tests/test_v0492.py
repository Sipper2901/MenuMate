"""Fejl fundet ved at læse hele koden igennem."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from engine.ai_output import Dish, Ingredient
from engine.steps import scaled_steps


@pytest.mark.parametrize(
    ("step", "factor", "expected"),
    [
        ("Tilsæt 1-2 dl vand.", 0.5, "Tilsæt 50 ml–1 dl vand."),  # ikke "50–1 dl"
        ("Tilsæt 1-2 dl vand.", 6, "Tilsæt 6 dl–1,2 l vand."),
        ("Tilsæt 1-2 dl vand.", 2, "Tilsæt 2–4 dl vand."),
        ("Kog 800-900 g kartofler.", 1.2, "Kog 960 g–1,08 kg kartofler."),
        ("Rist 1-2 skiver brød.", 0.5, "Rist 1 skive brød."),
        ("Pisk 2-3 æg.", 2, "Pisk 4–6 æg."),
    ],
)
def test_ranges_keep_their_units(step, factor, expected) -> None:
    goods = (
        Ingredient("kartofler", 800, "g"),
        Ingredient("æg", 3, "stk"),
        Ingredient("brød", 2, "skive"),
    )
    assert scaled_steps(Dish("Ret", 30, "", goods, (step,)), factor) == [expected]


CARD = Path(__file__).resolve().parent.parent / "custom_components/menumate/frontend"

LOG_CARD = """
globalThis.HTMLElement = class { attachShadow() { return (this.shadowRoot = {}); } };
globalThis.window = globalThis;
const made = {};
globalThis.customElements = {
  get: (n) => made[n] || n === "home-assistant",
  define: (n, c) => (made[n] = c),
};
await import(process.argv[1]);
const card = new made["menumate-log-card"]();
card._render = () => {};
const asked = [];
const log = { on: true, rev: 4, calls: [], events: [] };
const callWS = async (m) => {
  asked.push([m.type, m.service]);
  return { response: log };
};
card._hass = { states: {}, callWS };
await card._load();
console.log(JSON.stringify([asked, card._log]));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node er ikke installeret")
def test_the_chefs_conversation_is_fetched(tmp_path):
    """Kortet spurgte sin egen sensor i stedet for MenuMate og viste altid «slået fra»."""
    card = tmp_path / "card.mjs"
    card.write_text((CARD / "menumate-card.js").read_text(encoding="utf-8"), encoding="utf-8")
    result = subprocess.run(
        ["node", "--input-type=module", "-e", LOG_CARD, str(card)],
        capture_output=True,
        text=True,
        check=True,
    )
    asked, log = json.loads(result.stdout.splitlines()[-1])
    assert asked == [["menumate/call", "get_ai_log"]]
    assert log["on"] is True
