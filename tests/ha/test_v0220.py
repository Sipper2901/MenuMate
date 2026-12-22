"""0.22.0: noget i trinene, som ikke står i ingredienserne."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from homeassistant.exceptions import ServiceValidationError

from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine.title_check import missing_amount

from ..fakes import dish_json
from .test_v0150 import _ai, _attrs, _do, _tomorrow_is, menu  # noqa: F401

DISH = dish_json(
    "Frikadeller med ris",
    30,
    [
        {"name": "hakket svinekød", "amount": 500, "unit": "g"},
        {"name": "ris", "amount": 300, "unit": "g"},
        {"name": "løg", "amount": 2, "unit": "stk"},
    ],
    ["Steg frikadellerne", "Damp 300 g frisk broccoli", "Riv gulerødder over"],
)


def test_the_amount_comes_from_the_method_when_it_is_there():
    assert missing_amount("broccoli", DISH["steps"]) == (300, "g", False)
    assert missing_amount("broccoli", ["Kog 1 broccoli"]) == (1, "stk", False)
    assert missing_amount("fløde", ["Hæld 2,5 dl fløde i"]) == (2.5, "dl", False)
    assert missing_amount("broccoli", ["Damp broccoli i 5 min"]) == (400, "g", True)


async def _answer(hass, day, item, have):
    return await hass.services.async_call(
        DOMAIN,
        "answer_missing_item",
        {"date": day, "item": item, "have": have},
        blocking=True,
        return_response=True,
    )


async def test_buy_or_have(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    day = await _tomorrow_is(hass, manager, "Frikadeller")
    _ai(hass, DISH)
    await _do(hass, "adjust_dish", date=day, change="ris som tilbehør")

    def missing() -> list[str]:
        return next(d for d in _attrs(hass)["dinners"] if d["date"] == day)["steps_missing"]

    first = missing()
    assert "broccoli" in first and len(first) == 2
    other = next(x for x in first if x != "broccoli")
    out = await _answer(hass, day, "broccoli", False)
    assert "broccoli" in out["text"] and out["guessed"] is False
    item = next(i for i in manager.shopping.items if i.name == "broccoli")
    assert item.price is not None or item.guess is not None  # altid en pris eller et skøn
    assert missing() == [other]
    await _answer(hass, day, other, True)
    assert missing() == [] and other not in {i.name for i in manager.shopping.items}
    await manager.async_load()
    assert missing() == []
    with pytest.raises(ServiceValidationError):
        await _answer(hass, day, "broccoli", False)


async def test_what_is_in_the_pantry_is_not_asked_about(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    day = await _tomorrow_is(hass, manager, "Frikadeller")
    await _do(hass, "add_pantry_item", name="1 kg gulerødder, 1 broccoli")
    _ai(hass, DISH)
    await _do(hass, "adjust_dish", date=day, change="ris som tilbehør")
    assert next(d for d in _attrs(hass)["dinners"] if d["date"] == day)["steps_missing"] == []


def test_the_release_has_the_file_the_marketplace_fetches():
    root = Path(__file__).resolve().parents[2]
    name = json.loads((root / "hacs.json").read_text(encoding="utf-8"))
    workflow = (root / ".github/workflows/release.yml").read_text(encoding="utf-8")
    assert name["zip_release"] is True and f"{name['filename']}" in workflow
