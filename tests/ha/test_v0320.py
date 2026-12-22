"""0.32.0: + og − på lageret følger pakken fra kvitteringen, hele vejen gennem kortet."""

from __future__ import annotations

from .test_v0300 import _ask


def _butter(hass):
    state = next(s for s in hass.states.async_all("sensor") if "list_stale" in s.attributes)
    return next((i for i in state.attributes["items"] if i["name"] == "smør"), None)


async def test_butter_moves_one_pack_at_a_time(hass, setup) -> None:
    manager = setup.runtime_data
    await manager.async_add_pantry_text("1,2 kg smør")
    await hass.async_block_till_done()
    assert (_butter(hass)["step"], _butter(hass)["pack"]) == (0.5, None)
    await manager.async_remove_pantry("smør")
    await manager.async_add_receipt(120.0, store="Netto")
    receipt = manager.ledger.receipts[0].id
    await _ask(hass, "add_receipt_line", id=receipt, name="6 smør", price=120, amount="1200 g")
    line = {"id": receipt, "line": 0, "text": "6 smør", "name": "smør", "amount": "1200 g"}
    await _ask(hass, "update_receipt_line", **line)
    await hass.async_block_till_done()
    item = _butter(hass)
    assert (item["step"], item["step_unit"], item["pack"]) == (0.2, "kg", "200 g")
    for left in (1.0, 0.8, 0.6, 0.4, 0.2, None):
        await manager.async_update_pantry("smør", delta=-item["step"], unit=item["step_unit"])
        have = manager.pantry.get("smør")
        assert (have.amount if have else None) == left
