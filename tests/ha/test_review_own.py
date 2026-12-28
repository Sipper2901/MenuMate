"""«Gennemgå med AI» på jeres egne varer, også uden en ugemenu."""

from __future__ import annotations

import pytest
from homeassistant.exceptions import ServiceValidationError

from ..fakes import StoreProvider
from .test_v0170 import _ai, _attrs, _do


@pytest.fixture
async def own(hass, setup):
    manager = setup.runtime_data
    manager._provider = StoreProvider(
        {"n1": {"guleløg": 60, "porrer": 10, "kartofler": 12, "mozzarella": 50}}
    )
    for text in ("2 kg guleløg", "kartofler", "3 kg kartofler", "mozeralla kugle"):
        manager.add_manual(text)
    await manager.async_place_items()
    assert not manager.dinners
    return manager


def _found(hass, kind):
    return next(s for s in _attrs(hass)["review"]["suggestions"] if s["kind"] == kind)


async def test_own_items_are_reviewed_without_a_menu(hass, own) -> None:
    calls = _ai(
        hass,
        {"type": "cheaper", "item": "guleløg", "to": "porrer"},
        {"type": "search", "item": "mozeralla kugle", "to": "mozzarella"},
    )
    await _do(hass, "review_shopping_list")
    asked = calls[-1].data["instructions"]
    assert "familien selv" in asked and "ugens aftensmad" not in asked
    kinds = {s["kind"] for s in _attrs(hass)["review"]["suggestions"]}
    assert kinds == {"same", "cheaper", "search"}
    assert len(own.manual_items) == 4  # intet er ændret endnu

    same = _found(hass, "same")
    await _do(hass, "answer_suggestion", id=same["id"])
    assert sum("kartofler" in t for t in own.manual_items) == 1

    cheaper = _found(hass, "cheaper")
    assert cheaper["new_price"] == 20 and cheaper["price"] == 120
    await _do(hass, "answer_suggestion", id=cheaper["id"])
    assert "2 kg porrer" in own.manual_items and "2 kg guleløg" not in own.manual_items
    row = next(r for r in own.rows() if r.text == "2 kg porrer")
    assert row.store  # bliver i sin butik

    search = _found(hass, "search")
    await _do(hass, "answer_suggestion", id=search["id"])
    row = next(r for r in own.rows() if r.text == "mozeralla kugle")
    assert own.own_price(row)["price"] == 50
    assert _attrs(hass)["review"]["suggestions"] == []


async def test_wrong_product_for_an_own_item(hass, own) -> None:
    _ai(hass, {"type": "wrong", "item": "guleløg"})
    await _do(hass, "review_shopping_list")
    wrong = _found(hass, "wrong")
    assert wrong["product"].startswith("Guleløg")
    await _do(hass, "answer_suggestion", id=wrong["id"])
    assert own.blocked == {"guleløg": ["n1-guleløg"]}
    row = next(r for r in own.rows() if r.text == "2 kg guleløg")
    assert "price" not in own.own_price(row)


async def test_a_deleted_item_has_no_suggestion(hass, own) -> None:
    _ai(hass, {"type": "wrong", "item": "guleløg"})
    await _do(hass, "review_shopping_list")
    wrong = _found(hass, "wrong")
    await own.async_remove_rows([wrong["key"]])
    with pytest.raises(ServiceValidationError):
        await _do(hass, "answer_suggestion", id=wrong["id"])


async def test_an_item_on_the_other_list_is_renamed_there(own, monkeypatch) -> None:
    from custom_components.menumate.engine.lists import external_key

    calls = []

    async def write(service, data) -> bool:
        calls.append((service, data["item"], data["rename"]))
        return True

    own._call_external = write
    own.external_items = [("u1", "2 kg guleløg")]
    monkeypatch.setattr(type(own), "external_entity", property(lambda self: "todo.hjem"))
    row = next(r for r in own.rows() if r.key == external_key("u1"))
    await own._swap_own(row, "2 kg porrer")
    assert calls == [("update_item", "u1", "2 kg porrer")]
    assert own.external_items == [("u1", "2 kg porrer")]
