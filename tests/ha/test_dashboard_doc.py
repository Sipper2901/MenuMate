"""Dashboardet i docs/dashboard.yaml skal virke med rigtige data og rigtige handlinger."""

import re
from pathlib import Path
from typing import Any

import yaml
from homeassistant.core import HomeAssistant
from homeassistant.helpers.template import Template
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine.history import Verdict

from .test_integration import entity_id

DASHBOARD = Path(__file__).resolve().parents[2] / "docs" / "dashboard.yaml"

# Standardnavnene i dashboard-filen og nøglen til den rigtige entitet.
DOC_IDS = {
    "sensor.menumate_ugens_menu": "menu",
    "sensor.menumate_dagens_ret": "today",
    "sensor.menumate_lager": "pantry",
    "sensor.menumate_skonnet_pris_for_indkob": "shopping_total",
    "todo.menumate_indkobsliste": "shopping",
    "button.menumate_lav_ugens_menu": "generate",
}


def _load() -> dict[str, Any]:
    return yaml.safe_load(DASHBOARD.read_text(encoding="utf-8"))


def _cards(config: dict[str, Any]) -> list[dict[str, Any]]:
    """Alle kort i alle visninger og sektioner, også de indlejrede."""
    found: list[dict[str, Any]] = []

    def walk(cards: list[dict[str, Any]]) -> None:
        for card in cards:
            found.append(card)
            walk(card.get("cards", []))

    for view in config["views"]:
        for section in view.get("sections", []):
            walk(section.get("cards", []))
    return found


def _markdown(config: dict[str, Any]) -> list[str]:
    return [c["content"] for c in _cards(config) if c.get("type") == "markdown"]


def _actions(config: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        c["tap_action"]
        for c in _cards(config)
        if c.get("tap_action", {}).get("action") == "perform-action"
    ]


def _real(hass: HomeAssistant, entry: MockConfigEntry, text: str) -> str:
    for doc_id, key in DOC_IDS.items():
        text = text.replace(doc_id, entity_id(hass, entry, key))
    return text


def _render(hass: HomeAssistant, entry: MockConfigEntry, text: str) -> str:
    return Template(_real(hass, entry, text), hass).async_render(parse_result=False)


def test_dashboard_only_uses_known_menumate_entities() -> None:
    text = DASHBOARD.read_text(encoding="utf-8")
    used = set(re.findall(r"\b(?:sensor|todo|button)\.menumate_\w+", text))
    assert used
    assert used <= set(DOC_IDS), used - set(DOC_IDS)


async def test_markdown_cards_before_any_plan(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    menu, today, pantry, status, _howto = (_render(hass, setup, c) for c in _markdown(_load()))
    assert "Der er ingen menu endnu" in menu
    assert "Ingen ret planlagt" in today
    assert "Lageret er tomt" in pantry
    assert "Simon" in status and "portion" in status
    assert "Seneste fejl:** ingen" in status


async def test_markdown_cards_render_real_data(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": dt_util.now().date()}, blocking=True
    )
    await hass.services.async_call(
        DOMAIN,
        "add_pantry_item",
        {"name": "kartofler", "amount": 2, "unit": "kg"},
        blocking=True,
    )
    menu, today, pantry, status, _howto = (_render(hass, setup, c) for c in _markdown(_load()))

    first = setup.runtime_data.dinners[0].dish.name
    assert first in menu and " min)" in menu
    assert "Lavet " in menu
    assert "Ingen ret planlagt" not in today
    assert "Sådan gør du" in today
    assert "1. " in today  # trinnene er nummereret
    assert "kartofler – 2.0 kg" in pantry and "bruges først" in pantry
    assert "Simon" in status


async def test_today_card_points_to_next_dish(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    tomorrow = dt_util.now().date() + dt_util.dt.timedelta(days=1)
    await hass.services.async_call(DOMAIN, "generate_plan", {"start_date": tomorrow}, blocking=True)
    _menu, today, *_ = (_render(hass, setup, c) for c in _markdown(_load()))
    assert "Ingen ret planlagt" in today
    assert setup.runtime_data.dinners[0].dish.name in today


async def test_tap_actions_call_real_services(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    actions = _actions(_load())
    assert actions
    for action in actions:
        domain, service = action["perform_action"].split(".")
        assert hass.services.has_service(domain, service), action
        targets = action.get("target", {}).get("entity_id", [])
        for target in [targets] if isinstance(targets, str) else targets:
            assert hass.states.get(_real(hass, setup, target)) is not None, target


async def test_dashboard_buttons_do_their_job(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    by_name = {
        a["perform_action"]
        + ":"
        + str(a.get("data", {}).get("verdict", a.get("data", {}).get("name"))): a
        for a in _actions(_load())
        if a["perform_action"].startswith("menumate.")
    }

    # "Prøv med 3 retter" laver en menu på tre retter.
    await hass.services.async_call(
        DOMAIN, "generate_plan", by_name["menumate.generate_plan:None"]["data"], blocking=True
    )
    assert hass.states.get(entity_id(hass, setup, "menu")).state == "3"

    # Testknapperne til lageret.
    await hass.services.async_call(
        DOMAIN,
        "add_pantry_item",
        by_name["menumate.add_pantry_item:kartofler"]["data"],
        blocking=True,
    )
    assert [i.name for i in setup.runtime_data.pantry.items] == ["kartofler"]
    await hass.services.async_call(
        DOMAIN,
        "remove_pantry_item",
        by_name["menumate.remove_pantry_item:kartofler"]["data"],
        blocking=True,
    )
    assert not setup.runtime_data.pantry.items


async def test_rating_buttons_rate_todays_dish(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": dt_util.now().date()}, blocking=True
    )
    dish = setup.runtime_data.current_dinner().dish.name
    rate = [a for a in _actions(_load()) if a["perform_action"] == "menumate.rate_dish"]
    assert {a["data"]["verdict"] for a in rate} == {"hit", "fine", "dislike"}

    for verdict in ("hit", "fine", "dislike"):
        action = next(a for a in rate if a["data"]["verdict"] == verdict)
        await hass.services.async_call(DOMAIN, "rate_dish", action["data"], blocking=True)
        entry = setup.runtime_data.history.latest_for(dish)
        assert entry.verdict is Verdict(verdict)

    # "Kan ikke li" uden navne gælder hele husstanden.
    assert entry.disliked_by == ()


def test_assist_package_uses_real_services_and_entities() -> None:
    """docs/assist.yaml: gyldig YAML, og handlingerne og entiteterne findes."""
    path = DASHBOARD.parent / "assist.yaml"
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    services = (
        Path(__file__).resolve().parents[2] / "custom_components/menumate/services.yaml"
    ).read_text(encoding="utf-8")
    automations = config["automation"]
    assert len(automations) >= 5
    for automation in automations:
        assert automation["triggers"][0]["trigger"] == "conversation"
        for step in automation["actions"]:
            action = step.get("action", "")
            if action.startswith("menumate."):
                assert f"\n{action.split('.', 1)[1]}:" in "\n" + services
            for value in (step.get("target") or {}).values():
                assert value in DOC_IDS
