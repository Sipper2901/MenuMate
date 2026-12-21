"""Versionsnummeret skal være det samme alle steder, så udgivelsen og kortet passer sammen."""

import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_version_is_the_same_everywhere():
    manifest = json.loads((ROOT / "custom_components/menumate/manifest.json").read_text())
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text())
    card = (ROOT / "custom_components/menumate/frontend/menumate-card.js").read_text()
    card_version = re.search(r'const CARD_VERSION = "([^"]+)"', card).group(1)
    assert manifest["version"] == pyproject["project"]["version"] == card_version


def test_readme_has_no_fixed_version_number():
    # Versionen vises med et mærke, der selv følger med den seneste udgivelse.
    for name in ("README.md", "README.en.md"):
        text = (ROOT / name).read_text()
        assert "img.shields.io/github/v/release/Sipper2901/MenuMate" in text
        assert not re.search(r"version \(\d+\.\d+", text)
