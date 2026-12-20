"""Kortet er ren JavaScript uden byggetrin. Her kontrolleres kun, at filen er gyldig."""

import shutil
import subprocess
from pathlib import Path

import pytest

CARD = (
    Path(__file__).resolve().parent.parent / "custom_components/menumate/frontend/menumate-card.js"
)


def test_card_file_exists_and_registers_itself():
    text = CARD.read_text(encoding="utf-8")
    assert 'customElements.define("menumate-card"' in text
    assert 'type: "menumate-card"' in text


@pytest.mark.skipif(shutil.which("node") is None, reason="node er ikke installeret")
def test_card_is_valid_javascript():
    result = subprocess.run(
        ["node", "--check", str(CARD)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr


def test_every_service_the_card_calls_exists():
    text = CARD.read_text(encoding="utf-8")
    services = (CARD.parent.parent / "services.yaml").read_text(encoding="utf-8")
    for name in ("generate_plan", "rate_dish", "replace_dish"):
        assert f'"{name}"' in text
        assert f"\n{name}:" in "\n" + services
