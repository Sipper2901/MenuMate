"""0.44.0: knappen «Hvad passer til?» på kortet."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1] / "custom_components/menumate"
CARD = ROOT / "frontend/menumate-card.js"

SCRIPT = """
const esc = (x) => String(x).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");
const card = {
  _busy: false, _icon: () => "", _lang: () => "da",
  t: new Proxy({ barChosen: "{name} ({cl} cl) er valgt til {dish}" }, { get: (o, k) => o[k] || k }),
  %s
};
const day = { date: "2026-12-28", dish: "Laks" };
const bottle = (open) => ({ id: "a", name: "<Chablis>", open, size: 75, glass: 15 });
const out = {};
card._hass = { services: { menumate: {} } };
out.without = card._barBox(day);
card._hass.services.barmate = { pair_food: {} };
out.old = card._barBox(day);
card._hass.services.barmate.use_bottle = {};
out.button = card._barBox(day);
card._bar = { date: day.date, dish: "Laks", fit: { bottles: [bottle(75)], drinks: ["A$&"] } };
out.full = card._barBox(day);
card._bar.fit = { bottles: [bottle(20)] };
out.rest = card._barBox(day);
card._bar.fit = { bottles: [] };
out.none = card._barBox(day);
out.other = card._barBox({ ...day, dish: "Pizza" });
out.chosen = card._barBox({ ...day, bottle: { name: "{dish}$&", cl: 37.5, dish: "Laks" } });
console.log(JSON.stringify(out));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node er ikke installeret")
def test_the_button_is_only_there_with_barmate():
    text = CARD.read_text(encoding="utf-8")
    code = text[text.index("  _hasBar() {") : text.index("  async _barAsk(date)")]
    code = code.replace("\n  }\n", "\n  },\n")
    done = subprocess.run(
        ["node", "-e", SCRIPT % code], capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout)
    assert out["without"] == out["old"] == ""
    assert "bar-ask" in out["button"] and out["other"] == out["button"]
    assert out["full"].count("bar-use") == 3 and "&lt;Chablis>" in out["full"]
    assert 'data-cl="75"' in out["full"] and 'data-cl="30"' in out["full"]
    assert out["rest"].count("bar-use") == 2 and 'data-cl="20"' in out["rest"]
    assert "barNone" in out["none"] and "bar-use" not in out["none"]
    assert "{dish}$& (37,5 cl) er valgt til Laks" in out["chosen"].replace("&amp;", "&")
    assert "bar-undo" in out["chosen"]


def test_services_load_on_the_oldest_supported_home_assistant():
    """``image_upload`` findes ikke i 2026.2, og så forsvandt teksterne til alle handlinger."""
    assert "image_upload" not in (ROOT / "services.yaml").read_text(encoding="utf-8")
