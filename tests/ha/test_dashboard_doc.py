"""Eksemplet i docs/dashboard.yaml skal kunne vises med rigtige data."""

from pathlib import Path

import yaml
from homeassistant.core import HomeAssistant
from homeassistant.helpers.template import Template
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.menumate.const import DOMAIN

from .test_integration import entity_id

DASHBOARD = Path(__file__).resolve().parents[2] / "docs" / "dashboard.yaml"


def _markdown_cards(cards: list[dict]) -> list[dict]:
    found = []
    for card in cards:
        if card.get("type") == "markdown":
            found.append(card)
        found.extend(_markdown_cards(card.get("cards", [])))
    return found


def _actions(cards: list[dict]) -> list[dict]:
    found = []
    for card in cards:
        action = card.get("tap_action")
        if action and action.get("action") == "perform-action":
            found.append(action)
        found.extend(_actions(card.get("cards", [])))
    return found


async def test_markdown_cards_render(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": dt_util.now().date()}, blocking=True
    )
    ids = {
        "sensor.menumate_ugens_menu": entity_id(hass, setup, "menu"),
        "sensor.menumate_dagens_ret": entity_id(hass, setup, "today"),
    }
    config = yaml.safe_load(DASHBOARD.read_text(encoding="utf-8"))
    rendered = []
    for card in _markdown_cards(config["cards"]):
        content = card["content"]
        for danish, real in ids.items():
            content = content.replace(danish, real)
        rendered.append(Template(content, hass).async_render(parse_result=False))

    menu, today = rendered
    first = setup.runtime_data.dinners[0].dish.name
    assert first in menu
    assert "min" in menu
    assert "Ingen ret planlagt" not in today
    assert "Sådan gør du" in today
    assert "1. " in today  # trinnene er nummereret


async def test_buttons_call_real_services(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    config = yaml.safe_load(DASHBOARD.read_text(encoding="utf-8"))
    for action in _actions(config["cards"]):
        domain, service = action["perform_action"].split(".")
        assert hass.services.has_service(domain, service), action


async def test_dashboard_buttons_rate_the_current_dish(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": dt_util.now().date()}, blocking=True
    )
    config = yaml.safe_load(DASHBOARD.read_text(encoding="utf-8"))
    only_emil = next(
        a for a in _actions(config["cards"]) if a["data"].get("disliked_by") == ["Emil"]
    )
    await hass.services.async_call(DOMAIN, "rate_dish", only_emil["data"], blocking=True)
    dish = setup.runtime_data.current_dinner().dish.name
    entry = setup.runtime_data.history.latest_for(dish)
    assert entry.disliked_by == ("p3",)
