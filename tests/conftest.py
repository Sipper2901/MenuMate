"""Fælles testopsætning."""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
# Bagerst, så fx integrationens calendar.py ikke skygger for Pythons egen calendar.
sys.path.append(str(ROOT / "custom_components" / "menumate"))

FIXTURES = Path(__file__).parent / "fixtures"

# engine/ importeres som selvstændig pakke, så testene ikke kræver Home Assistant.
from engine.models import Offer, Person, Sex  # noqa: E402
from engine.providers.tjek_mcp import parse_offer  # noqa: E402


def load_json(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def offer_from_raw(raw: dict) -> Offer:
    return parse_offer(raw)


@pytest.fixture
def real_offers() -> dict[str, list[Offer]]:
    data = load_json("offers_real.json")
    return {
        entry["query"]: [offer_from_raw(o) for o in entry["offers"]] for entry in data["queries"]
    }


@pytest.fixture
def synthetic_offers() -> dict[str, Offer]:
    data = load_json("offers_synthetic.json")
    return {o["id"]: offer_from_raw(o) for o in data["queries"][0]["offers"]}


@pytest.fixture
def today() -> date:
    return date(2026, 12, 20)


@pytest.fixture
def family() -> list[Person]:
    asof = date(2026, 12, 20)
    return [
        Person("p1", "Simon", Sex.MALE, 35, asof),
        Person("p2", "Simone", Sex.FEMALE, 33, asof),
        Person("p3", "Emil", Sex.MALE, 7, asof),
        Person("p4", "Maja", Sex.FEMALE, 3, asof),
    ]
