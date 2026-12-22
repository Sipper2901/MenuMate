"""0.30.0 i Home Assistant: ret en kvittering, og lad lageret følge med."""

from __future__ import annotations

import json

import pytest
from homeassistant.exceptions import ServiceValidationError

from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine import rema

from ..test_v0300 import DAY, RANGE
from .test_v0150 import _do
from .test_v0280 import _read, _today, ai  # noqa: F401

CATALOG = rema.Catalog(
    [
        rema.ShelfItem(str(i), name, size, (rema.ShelfPrice(price, None, None),))
        for i, (name, size, price) in enumerate(RANGE)
    ],
    DAY,
)


async def _ask(hass, service, **data):
    return await hass.services.async_call(
        DOMAIN, service, data, blocking=True, return_response=True
    )


def _answers(*items, total=60.0, store="REMA 1000"):
    lines = [{"text": t, "price": p} for t, p, _ in items]
    names = [{"n": i, "name": n} for i, (_, _, n) in enumerate(items, 1)]
    bon = {"store": store, "date": _today(), "total": total, "items": lines}
    return [json.dumps(bon), json.dumps({"items": names})]


@pytest.fixture
def shelf(setup, monkeypatch):
    found = {"catalog": CATALOG}

    async def get(today, force=False):
        return found["catalog"]

    manager = setup.runtime_data
    monkeypatch.setattr(type(manager), "options", {**manager.options, "rema_prices": True})
    monkeypatch.setattr(manager.rema, "get", get)
    return found


async def test_the_range_corrects_the_ai_but_only_at_rema(hass, setup, ai, shelf) -> None:  # noqa: F811
    manager = setup.runtime_data
    ai += _answers(("KUKOSHELM", 14.95, "pesto"), ("X9", 5.0, None))
    await _read(hass)
    assert manager.pantry.get("kokosmel").amount == 0.2 and manager.pantry.get("pesto") is None
    assert "1 linjer blev ikke genkendt" in manager.receipt_job["text"]
    assert manager.economy()["receipts"][0]["unknown"] == 1
    ai += _answers(("KUKOSHELM", 14.95, "pesto"), store="Netto")
    await _read(hass)
    assert manager.pantry.get("pesto") is not None


async def test_a_corrected_line_moves_the_pantry_and_is_remembered(hass, setup, ai) -> None:  # noqa: F811
    manager = setup.runtime_data
    ai += _answers(("KUKOSHELM", 14.95, "pesto"), ("POSE", 3.0, "bærepose"), store="Netto")
    receipt = (await _read(hass))["receipt_id"]
    lines = (await _ask(hass, "get_receipt", id=receipt))["lines"]
    assert lines[0]["text"] == "KUKOSHELM" and lines[0]["stored"] and not lines[1]["stored"]
    fix = {"id": receipt, "line": 0, "name": "kokosmel", "amount": "200 g"}
    assert await _ask(hass, "update_receipt_line", **fix) == {"pantry": True}
    assert manager.pantry.get("pesto") is None and manager.pantry.get("kokosmel").amount == 0.2
    # Næste bon med den samme tekst, også efter en genstart
    await manager.async_load()
    ai += _answers(("KUKOSHELM", 14.95, "pesto"), total=15.0, store="Netto")
    second = (await _read(hass))["receipt_id"]
    assert manager.pantry.get("kokosmel").amount == pytest.approx(0.4)
    await _do(hass, "remove_receipt", id=second)
    await _do(hass, "remove_receipt", id=receipt)
    assert manager.pantry.get("kokosmel") is None


async def test_the_pantry_is_left_alone_when_already_corrected(hass, setup, ai) -> None:  # noqa: F811
    manager = setup.runtime_data
    ai += _answers(("KUKOSHELM", 14.95, "pesto"), store="Netto")
    receipt = (await _read(hass))["receipt_id"]
    await _do(hass, "remove_pantry_item", name="pesto")
    await _do(hass, "add_pantry_item", name="200 g kokosmel")
    fix = {"id": receipt, "line": 0, "name": "kokosmel", "amount": "200 g"}
    assert await _ask(hass, "update_receipt_line", **fix) == {"pantry": False}
    assert manager.pantry.get("kokosmel").base_amount().value == 0.2
    await _do(hass, "remove_receipt", id=receipt)
    assert manager.pantry.get("kokosmel") is not None  # det var jeres eget


async def test_bad_corrections_are_refused(hass, setup, ai) -> None:  # noqa: F811
    ai += _answers(("KUKOSHELM", 14.95, "pesto"), store="Netto")
    receipt = (await _read(hass))["receipt_id"]
    for bad in (
        {"line": 9, "name": "x"},
        {"line": 0, "name": " "},
        {"line": 0, "name": "x", "amount": "en smule"},
    ):
        with pytest.raises(ServiceValidationError):
            await _do(hass, "update_receipt_line", id=receipt, **bad)
    with pytest.raises(ServiceValidationError):
        await _ask(hass, "get_receipt", id="findes ikke")


async def test_an_old_receipt_can_be_looked_up_again(hass, setup, ai, shelf) -> None:  # noqa: F811
    manager = setup.runtime_data
    shelf["catalog"] = None  # REMA kunne ikke hentes den dag
    ai += _answers(("KUKOSHELM", 14.95, "pesto"), ("KANEL", 11.95, "kanel"))
    receipt = (await _read(hass))["receipt_id"]
    fix = {"id": receipt, "line": 1, "name": "min kanel", "amount": "1 stk"}
    await _ask(hass, "update_receipt_line", **fix)
    shelf["catalog"] = CATALOG
    out = await _ask(hass, "recheck_receipt", id=receipt)
    changes = [(c["from"], c["to"], c["pantry"]) for c in out["changed"]]
    assert changes == [("pesto", "kokosmel", True)]
    assert manager.pantry.get("kokosmel") and manager.pantry.get("min kanel")
    assert await _ask(hass, "recheck_receipt", id=receipt) == {"changed": []}
