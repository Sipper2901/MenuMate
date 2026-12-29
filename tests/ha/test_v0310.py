"""0.31.0: ret alt på en kvittering, og lageret skal altid gå op."""

from __future__ import annotations

import json
import random

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .test_v0150 import _do, menu  # noqa: F401
from .test_v0280 import _read, ai  # noqa: F401
from .test_v0300 import _answers, _ask


async def test_price_and_lines_can_be_corrected(hass, setup, ai) -> None:  # noqa: F811
    manager = setup.runtime_data
    ai += _answers(("PASTA", 10.0, "pasta"), ("KVITT NR 7", 7.0, "ost"), store="Netto")
    receipt = (await _read(hass))["receipt_id"]
    line = {"id": receipt, "line": 0, "name": "pasta", "amount": "1 kg", "text": "PASTA"}
    await _ask(hass, "update_receipt_line", **line, price=12.5)
    assert manager.ledger.receipts[0].lines[0].price == 12.5
    with pytest.raises(ServiceValidationError):  # listen har ændret sig på en anden telefon
        await _ask(hass, "remove_receipt_line", id=receipt, line=0, text="KVITT NR 7")
    gone = await _ask(hass, "remove_receipt_line", id=receipt, line=1, text="KVITT NR 7")
    assert gone["pantry"] is True and gone["undo"]
    assert manager.pantry.get("ost") is None
    added = await _ask(hass, "add_receipt_line", id=receipt, name="tun", price=9, amount="185 g")
    assert added == {"pantry": True} and manager.pantry.get("tun").amount == 0.185
    assert [x.name for x in manager.ledger.receipts[0].lines] == ["pasta", "tun"]
    assert manager.economy()["spent"] == 60.0  # beløbet i alt er stadig bonens


async def test_items_can_be_written_on_a_receipt_with_only_an_amount(hass, setup) -> None:
    manager = setup.runtime_data
    await manager.async_add_receipt(50.0, store="Netto")
    receipt = manager.ledger.receipts[0].id
    await _ask(hass, "add_receipt_line", id=receipt, name="pasta", price=15)
    bought = manager.purchases_state(dt_util.now().date(), dt_util.now().date())
    assert bought["total"] == 50.0 and bought["rest"] == 35.0


async def test_ticking_after_the_scan_does_not_count_twice(hass, menu, monkeypatch) -> None:  # noqa: F811
    manager = menu.runtime_data
    row = next(r for r in manager.rows() if r.item and r.item.name == "kartofler")
    await manager.async_add_receipt(20.0, store="Et andet sted")
    receipt = manager.ledger.receipts[0].id
    await _ask(hass, "add_receipt_line", id=receipt, name="kartofler", price=20, amount="2 kg")
    before = manager.pantry.get("kartofler").amount
    await manager.async_set_done([row.key], True)
    assert manager.pantry.get("kartofler").amount == before and manager.economy()["spent"] == 20
    await manager.async_set_done([row.key], False)
    assert manager.pantry.get("kartofler").amount == before
    await manager.async_set_done([row.key], True)
    assert manager.pantry.get("kartofler").amount == before


async def test_the_amount_comes_from_the_list_when_the_receipt_is_silent(hass, setup, ai) -> None:  # noqa: F811
    manager = setup.runtime_data
    await _do(hass, "add_shopping_item", item="1 kg appelsiner", store="Netto")
    ai += _answers(("APPELSINER", 5.0, "appelsiner"), store="Netto")
    await _read(hass)
    assert (manager.pantry.get("appelsiner").amount, manager.pantry.get("appelsiner").unit) == (
        1.0,
        "kg",
    )


async def test_a_receipt_without_a_total_uses_the_lines(hass, setup, ai) -> None:  # noqa: F811
    manager = setup.runtime_data
    ai += _answers(("PASTA", 10.0, "pasta"), ("OST", 25.0, "ost"), total=0, store="Netto")
    await _read(hass)
    assert manager.economy()["spent"] == 35.0


@pytest.mark.parametrize("seed", range(12))
async def test_whatever_you_do_the_pantry_adds_up(hass, setup, monkeypatch, seed) -> None:
    """Tilfældige rettelser. Lageret er altid summen af linjerne, og det tømmes med bonerne."""
    manager = setup.runtime_data
    rnd = random.Random(seed)
    names = ["pasta", "ost", "tun", "chorizo", "bærepose", "salt", "pesto", None]
    answers: list[str] = []

    async def ask(prompt, attachments=None):
        return answers.pop(0)

    monkeypatch.setattr(manager, "ask_ai", ask)

    def check():
        stored: dict[str, float] = {}
        for r in manager.ledger.receipts:
            for x in r.lines:
                if x.stored:
                    stored[x.name] = stored.get(x.name, 0) + x.amount
        have = {i.name: i.amount for i in manager.pantry.items}
        assert have.keys() == stored.keys()
        for name, amount in stored.items():
            assert have[name] == pytest.approx(amount, abs=0.002), name
        assert manager.economy()["spent"] == pytest.approx(
            sum(r.amount for r in manager.ledger.receipts)
        )

    for step in range(25):
        receipts = manager.ledger.receipts
        lines = [(r, i) for r in receipts for i in range(len(r.lines))]
        act = rnd.choice(["scan", "edit", "edit", "remove", "add", "delete", "reload"])
        amount = rnd.choice(["200 g", "1 kg", "0,5 kg"])
        if act == "scan":
            items = [(f"L{step}{k}", rnd.randint(5, 40), rnd.choice(names)) for k in range(3)]
            answers += _answers(*items, total=100 + step, store=rnd.choice(["Netto", "Lidl"]))
            for_all = json.loads(answers[1])
            for row in for_all["items"]:
                row.update(amount=300, unit="g")
            answers[1] = json.dumps(for_all)
            await _read(hass)
        elif act == "edit" and lines:
            r, i = rnd.choice(lines)
            name = rnd.choice([n for n in names if n])
            await manager.async_update_line(r.id, i, name=name, amount=amount)
        elif act == "remove" and lines:
            r, i = rnd.choice(lines)
            await manager.async_remove_line(r.id, i)
        elif act == "add" and receipts:
            await manager.async_add_line(rnd.choice(receipts).id, name="tun", amount=amount)
        elif act == "delete" and receipts:
            await manager.async_remove_receipt(rnd.choice(receipts).id)
        elif act == "reload":
            await manager.async_save()
            await manager.async_load()
        check()
    for r in list(manager.ledger.receipts):
        await manager.async_remove_receipt(r.id)
    assert manager.pantry.items == [] and manager.economy()["spent"] == 0
