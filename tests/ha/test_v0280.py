"""0.28.0 i Home Assistant: kvitteringer til lageret, oversigten og en liste, der bliver stående."""

from __future__ import annotations

import asyncio
import json
from datetime import timedelta
from pathlib import Path

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from custom_components import menumate
from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine.budget import Purchase
from custom_components.menumate.engine.mirror import ListItem
from custom_components.menumate.engine.service import PlanError

from .test_v0150 import _do, menu  # noqa: F401

NAMES = [
    {"n": 1, "name": "hakket oksekød", "category": "meat"},
    {"n": 2, "name": "stødt nellike", "category": "spices"},
    {"n": 3, "name": "opvaskemiddel", "category": "household"},
    {"n": 4, "name": "salt", "category": "spices"},
]


def _bon(day: str | None, total: float = 90.0) -> str:
    items = [("HK OKSE 500 G", 45.0), ("ST. NELLIKE", 12.0), ("OPVASK", 23.0), ("SALT", 10.0)]
    lines = [{"text": t, "price": p} for t, p in items]
    return json.dumps({"store": "REMA 1000", "date": day, "total": total, "items": lines})


@pytest.fixture
def ai(setup, monkeypatch):
    """AI'en svarer med det, der ligger i ``answers``."""
    manager = setup.runtime_data
    answers: list = []

    async def ask(prompt, attachments=None):
        answer = answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return answer

    monkeypatch.setattr(manager, "ask_ai", ask)
    return answers


def _today() -> str:
    return dt_util.now().date().isoformat()


async def _read(hass) -> dict:
    return await hass.services.async_call(
        DOMAIN,
        "read_receipt",
        {"image": "media-source://camera/bon.jpg"},
        blocking=True,
        return_response=True,
    )


async def test_the_food_goes_to_the_pantry_and_counts_once(hass, setup, ai) -> None:
    manager = setup.runtime_data
    ai += [_bon(_today()), json.dumps({"items": NAMES})]
    answer = await _read(hass)
    assert manager.pantry.get("hakket oksekød").text() == "500 g hakket oksekød"
    assert manager.pantry.get("stødt nellike") is not None
    assert manager.pantry.get("opvaskemiddel") is None and manager.pantry.get("salt") is None
    assert len(answer["stored"]) == 2 and answer["store"] == "REMA 1000"
    assert manager.economy()["receipt_job"]["state"] == "done"
    assert answer["learned"] >= 1
    assert manager.prices.remembered("hakket oksekød") == (90.0, "kg")
    assert "lines" not in manager.economy()["receipts"][0]
    # Det samme billede igen
    ai += [_bon(_today())]
    assert (await _read(hass))["duplicate"]
    assert manager.economy()["spent"] == 90.0
    assert manager.pantry.get("hakket oksekød").amount == 0.5
    # Overlever en genstart, og slettes bonen, ryger maden af lageret igen
    await manager.async_load()
    bought = await hass.services.async_call(
        DOMAIN, "get_purchases", {}, blocking=True, return_response=True
    )
    assert {c["key"] for c in bought["categories"]} == {"meat", "spices", "household"}
    await _do(hass, "remove_receipt", id=manager.ledger.receipts[0].id)
    assert manager.pantry.get("hakket oksekød") is None
    assert manager.economy()["spent"] == 0


async def test_an_old_receipt_gets_its_items_when_it_is_read_again(hass, setup, ai) -> None:
    manager = setup.runtime_data
    await manager.async_add_receipt(90.0, store="discount rema 1000")
    ai += [_bon(_today()), json.dumps({"items": NAMES})]
    assert (await _read(hass))["duplicate"]
    assert len(manager.ledger.receipts) == 1 and len(manager.ledger.receipts[0].lines) == 4
    assert manager.pantry.get("hakket oksekød") is not None


@pytest.mark.parametrize("day", [None, "2999-01-01", "ulæselig"])
async def test_a_missing_date_can_be_written(hass, setup, ai, day) -> None:
    manager = setup.runtime_data
    ai += [_bon(day), json.dumps({"items": NAMES})]
    answer = await _read(hass)
    assert answer["date"] is None and manager.economy()["receipts"][0]["no_date"]
    assert "Datoen" in manager.receipt_job["text"]
    yesterday = dt_util.now().date() - timedelta(days=1)
    await _do(hass, "update_receipt", id=answer["receipt_id"], date=yesterday.isoformat())
    receipt = manager.ledger.receipts[0]
    assert receipt.day == yesterday and not receipt.no_date
    with pytest.raises(ServiceValidationError):
        await _do(hass, "update_receipt", id=receipt.id, date="2999-01-01")
    with pytest.raises(ServiceValidationError):
        await _do(hass, "update_receipt", id="findes ikke", date=_today())


async def test_failures_are_shown_and_keep_the_amount(hass, setup, ai) -> None:
    manager = setup.runtime_data
    ai += [PlanError("væk")]
    with pytest.raises(ServiceValidationError):
        await _read(hass)
    assert manager.receipt_job["state"] == "failed" and manager.ledger.receipts == []
    ai += [_bon(_today()), PlanError("væk")]
    await _read(hass)
    assert manager.ledger.receipts[0].amount == 90.0 and manager.pantry.items == []
    assert "kunne ikke sige" in manager.receipt_job["text"]
    # Prøv igen: nu lykkes sorteringen, uden at beløbet tæller to gange
    ai += [_bon(_today()), json.dumps({"items": NAMES})]
    await _read(hass)
    assert manager.economy()["spent"] == 90.0 and len(manager.pantry.items) == 2
    ai += [asyncio.CancelledError()]
    with pytest.raises(asyncio.CancelledError):
        await manager.async_read_receipt("x")
    assert manager.receipt_job["state"] == "failed"


async def test_a_menu_item_is_not_put_in_the_pantry_twice(hass, menu, monkeypatch) -> None:  # noqa: F811
    manager = menu.runtime_data
    row = next(r for r in manager.rows() if r.item and r.item.name == "kartofler")
    await manager.async_set_done([row.key], True)
    before = manager.pantry.get("kartofler").amount
    answers = [
        json.dumps(
            {
                "store": row.store,
                "date": _today(),
                "total": 20,
                "items": [{"text": "KARTOFLER 2 KG", "price": 20}],
            }
        ),
        json.dumps({"items": [{"n": 1, "name": "kartofler", "category": "produce"}]}),
    ]

    async def ask(prompt, attachments=None):
        return answers.pop(0)

    monkeypatch.setattr(manager, "ask_ai", ask)
    await _read(hass)
    assert manager.pantry.get("kartofler").amount == before
    assert manager.economy()["spent"] == 20.0


# --- listen bliver stående ----------------------------------------------------------------


async def test_ticked_items_stay_until_they_are_cleared(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    old = ListItem("gammel", "te", True)
    manager._set_external_items([old, ListItem("u1", "kaffe", False), ListItem("u2", "ost", False)])
    await _do(hass, "add_shopping_item", item="rugbrød")
    manager._set_external_items([old, ListItem("u1", "kaffe", True), ListItem("u2", "ost", False)])
    await manager.async_set_done(["manual:rugbrød"], True)
    texts = {r.text: r.key in manager.checked for r in manager.rows() if r.item is None}
    assert texts == {"kaffe": True, "ost": False, "rugbrød": True}
    # Også efter en genstart og en ny menu
    await manager.async_save()
    await manager.async_load()
    manager.external_items = []
    manager._set_external_items([old, ListItem("u1", "kaffe", True), ListItem("u2", "ost", False)])
    await _do(hass, "generate_plan")
    texts = {r.text: r.key in manager.checked for r in manager.rows() if r.item is None}
    assert texts == {"kaffe": True, "ost": False, "rugbrød": True}
    # Fortrudt på den anden liste
    manager._set_external_items([old, ListItem("u1", "kaffe", False), ListItem("u2", "ost", False)])
    assert "ext:u1" not in manager.checked
    manager._set_external_items([old, ListItem("u1", "kaffe", True), ListItem("u2", "ost", False)])
    menu_rows = [r.key for r in manager.rows() if r.item]
    await manager.async_set_done(menu_rows[:1], True)
    await _do(hass, "clear_shopping_list", only_checked=True)
    assert {r.text for r in manager.rows() if r.item is None} == {"ost"}
    assert [r.key for r in manager.rows() if r.item] == menu_rows[1:]
    with pytest.raises(ServiceValidationError):
        await _do(hass, "clear_shopping_list", only_checked=True)


@pytest.mark.parametrize("may_write", [True, False])
async def test_clearing_only_deletes_on_the_own_list_when_allowed(
    hass, setup, monkeypatch, may_write
) -> None:
    manager = setup.runtime_data
    removed = []
    items = [
        ListItem("gammel", "te", True),
        ListItem("u1", "kaffe", False),
        ListItem("u2", "ost", False),
    ]

    async def read(entity):
        return items

    async def remove(entity, uids):
        removed.extend(uids)
        return True

    monkeypatch.setattr(type(manager), "external_entity", "todo.min")
    monkeypatch.setattr(type(manager), "writes_external", may_write)
    monkeypatch.setattr(manager, "schedule_sync", lambda **_: None)
    monkeypatch.setattr(manager, "_read_external", read)
    monkeypatch.setattr(manager, "_remove_external", remove)
    manager._set_external_items(items)
    items[1] = ListItem("u1", "kaffe", True)
    manager._set_external_items(items)
    await _do(hass, "clear_shopping_list", only_checked=True)
    assert removed == (["u1"] if may_write else [])
    assert [r.text for r in manager.rows()] == ["ost"]
    manager._set_external_items(items)
    assert [r.text for r in manager.rows()] == ["ost"]  # kommer ikke igen
    await _do(hass, "clear_shopping_list")
    assert removed == (["u1", "u2"] if may_write else [])
    assert [r.text for r in manager.rows()] == ([] if may_write else ["ost"])


async def test_a_purchase_found_on_the_receipt_is_not_counted_twice(hass, setup, ai) -> None:
    manager = setup.runtime_data
    await _do(hass, "add_shopping_item", item="hakket oksekød", store="Netto")
    key = "manual:" + "hakket oksekød"
    day = dt_util.now().date()
    manager.checked.add(key)
    manager.ledger.record_purchase(
        Purchase(manager._own_purchase_id(key, day), day, "hakket oksekød", 40.0, "Netto", True)
    )
    ai += [_bon(_today()), json.dumps({"items": NAMES})]
    await _read(hass)
    assert manager.economy()["spent"] == 90.0


async def test_the_card_can_see_which_version_runs(hass, setup) -> None:
    manifest = json.loads((Path(menumate.__file__).parent / "manifest.json").read_text())
    assert setup.runtime_data.preferences()["version"] == manifest["version"]


async def test_several_receipts_at_once_are_read_one_by_one(hass, setup, monkeypatch) -> None:
    manager = setup.runtime_data
    busy = most = 0

    async def ask(prompt, attachments=None):
        nonlocal busy, most
        busy += 1
        most = max(most, busy)
        await asyncio.sleep(0)
        busy -= 1
        if not attachments:
            return json.dumps({"items": NAMES})
        return _bon(_today(), float(attachments[0]["media_content_id"][-5]) * 10)

    monkeypatch.setattr(manager, "ask_ai", ask)
    images = [f"media-source://camera/{n}.jpg" for n in (1, 2, 3)]
    await asyncio.gather(*(manager.async_read_receipt([i]) for i in images))
    assert most == 1 and sorted(r.amount for r in manager.ledger.receipts) == [10, 20, 30]
    assert manager.pantry.get("hakket oksekød").amount == 1.5
