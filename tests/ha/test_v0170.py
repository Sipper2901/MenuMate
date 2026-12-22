"""0.17.0: «Gennemgå med AI» i Home Assistant."""

from __future__ import annotations

import json
from typing import Any

import pytest
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.menumate import _auto_generate
from custom_components.menumate.const import DOMAIN

from ..fakes import StoreProvider


async def _do(hass: HomeAssistant, service: str, **data) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)


def _ai(hass: HomeAssistant, *rows: dict) -> list:
    return async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"conversation_id": "x", "data": json.dumps({"suggestions": list(rows)})},
        supports_response=SupportsResponse.ONLY,
    )


def _attrs(hass: HomeAssistant) -> dict[str, Any]:
    return next(s.attributes for s in hass.states.async_all("sensor") if "review" in s.attributes)


def _row(hass: HomeAssistant, name: str) -> dict[str, Any]:
    return next(i for s in _attrs(hass)["lists"] for i in s["items"] if i["name"] == name)


@pytest.fixture
async def menu(hass: HomeAssistant, setup: MockConfigEntry) -> MockConfigEntry:
    setup.runtime_data._provider = StoreProvider(
        {"n1": {"kartofler": 40, "pastinak": 10, "løg": 12, "hakket svinekød": 60}}
    )
    await _do(hass, "generate_plan")
    return setup


SWAP = {"type": "cheaper", "item": "kartofler", "to": "pastinak", "reason": "Samme slags tilbehør"}


async def test_nothing_changes_until_accepted_and_it_can_be_undone(hass, menu) -> None:
    manager = menu.runtime_data
    before = [i.display for i in manager.shopping.items]
    _ai(hass, SWAP, {"type": "wrong", "item": "løg"})
    await _do(hass, "review_shopping_list")
    assert [i.display for i in manager.shopping.items] == before
    wrong, cheaper = _attrs(hass)["review"]["suggestions"]
    assert cheaper["item"] == "kartofler" and cheaper["new_price"] < cheaper["price"]

    await _do(hass, "answer_suggestion", id=wrong["id"], accept=False)
    assert manager.blocked == {}
    await _do(hass, "answer_suggestion", id=cheaper["id"])
    assert _row(hass, "pastinak")["was"] == "kartofler"
    dinners = next(
        s.attributes["dinners"]
        for s in hass.states.async_all("sensor")
        if "dinners" in s.attributes
    )
    lines = [x for d in dinners for x in d["ingredients"]]
    assert any(x.endswith("pastinak (i stedet for kartofler)") for x in lines)
    assert _attrs(hass)["review"]["suggestions"] == []

    await hass.config_entries.async_reload(menu.entry_id)
    await hass.async_block_till_done()
    manager = menu.runtime_data
    manager._provider = StoreProvider({"n1": {"kartofler": 40}})
    assert _row(hass, "pastinak")["was"] == "kartofler"  # huskes efter en genstart
    await _do(hass, "undo_swap", item="pastinak")
    assert _row(hass, "kartofler")["was"] == ""
    with pytest.raises(ServiceValidationError):
        await _do(hass, "undo_swap", item="kartofler")
    with pytest.raises(ServiceValidationError):
        await _do(hass, "answer_suggestion", id="findes ikke")


async def test_wrong_product_is_not_chosen_again(hass, menu) -> None:
    manager = menu.runtime_data
    _ai(hass, {"type": "wrong", "item": "løg"})
    await _do(hass, "review_shopping_list")
    (s,) = _attrs(hass)["review"]["suggestions"]
    await _do(hass, "answer_suggestion", id=s["id"])
    assert manager.blocked == {"løg": ["n1-løg"]}
    assert _row(hass, "løg")["check"] == "estimate"
    await _do(hass, "reset_memory", what=["prices"])
    assert manager.blocked == {}


async def test_a_new_menu_clears_the_suggestions(hass, menu, ai_calls) -> None:
    _ai(hass, SWAP)
    await _do(hass, "review_shopping_list")
    assert menu.runtime_data.suggestions
    menu.runtime_data.suggestions = []
    await _do(hass, "recalculate_shopping_list")
    assert _attrs(hass)["review"]["reviewed_at"]  # regn om uden AI rører ikke gennemgangen


async def test_review_after_the_automatic_menu(hass, setup) -> None:
    manager = setup.runtime_data
    done: list[str] = []

    async def generate(**_kwargs) -> None:
        done.append("menu")

    async def review() -> None:
        done.append("review")

    manager.async_generate = generate
    manager.async_review_list = review
    await _auto_generate(manager)
    assert done == ["menu"]  # fra som standard
    hass.config_entries.async_update_entry(setup, options={**setup.options, "ai_review": True})
    await hass.async_block_till_done()
    assert setup.runtime_data is manager
    await _auto_generate(manager)
    assert done == ["menu", "menu", "review"]


async def test_review_needs_a_list(hass, setup) -> None:
    with pytest.raises(ServiceValidationError):
        await _do(hass, "review_shopping_list")
