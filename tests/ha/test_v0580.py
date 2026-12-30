"""0.58.0: grænser for en slags varer, månederne ved siden af hinanden, og det, der smides ud."""

from __future__ import annotations

import random
from datetime import date, timedelta

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from custom_components.menumate.engine.budget import Ledger, Purchase
from custom_components.menumate.engine.purchases import Bought, by_month, overview

from .test_v0150 import _attrs, _do, menu  # noqa: F401

# ruff: noqa: F811

NAMES = ("hakket oksekød", "bananer", "gulerødder", "mælk", "chips", "sæbe", "noget helt andet")


@pytest.mark.parametrize("seed", range(5))
def test_maanederne_er_det_samme_som_oversigten(seed) -> None:
    """Hver måned skal give præcis det samme, som når man åbner den i kortet."""
    rnd, ledger = random.Random(seed), Ledger()
    first = date(2026, 6, 1)
    for n in range(80):
        day = first + timedelta(days=rnd.randrange(200))
        if n % 3 == 0:
            made = ledger.add_receipt(day, rnd.randrange(50, 900), rnd.choice(["Netto", ""]))
            if rnd.random() < 0.5:
                made.lines = [
                    Bought(x, rnd.randrange(5, 90), x, category=rnd.choice(["meat", "fruit"]))
                    for x in rnd.sample(NAMES, 3)
                ]
        else:
            name = rnd.choice(NAMES)
            ledger.purchases[str(n)] = Purchase(
                str(n), day, name, rnd.randrange(5, 90), rnd.choice(["Netto", ""])
            )
    found = by_month(ledger)
    for month in range(6, 13):
        start = date(2026, month, 1)
        end = date(2026 + month // 12, month % 12 + 1, 1) - timedelta(days=1)
        want = {c["key"]: c["total"] for c in overview(ledger, start, end)["categories"]}
        got = {
            k: round(v[f"2026-{month:02d}"], 2)
            for k, v in found.items()
            if start.strftime("%Y-%m") in v
        }
        assert got == pytest.approx(want), month


async def _ask(hass, service, **data):
    return await hass.services.async_call(
        "menumate", service, data, blocking=True, return_response=True
    )


async def test_graensen_siger_til_to_gange_om_maaneden(hass, menu, freezer) -> None:
    manager = menu.runtime_data
    manager.ledger = Ledger()
    sent = []

    async def send(title, message, **_):
        sent.append((title, message))

    manager.async_send_notification = send
    today = dt_util.now().date()
    receipt = manager.ledger.add_receipt(today, 700, "Netto")
    receipt.lines = [Bought("Oksekød", 700, "oksekød", category="meat")]
    await manager.async_check_limits()
    assert not sent
    await _do(hass, "set_category_limit", category="meat", amount=1000)
    await manager.async_check_limits()
    assert not sent
    receipt.lines.append(Bought("Bøf", 150, "bøf", category="meat"))
    for _ in range(2):
        await manager.async_check_limits()
    assert [m for _, m in sent] == ["Kød: I har brugt 850 kr. af de 1000 kr. om måneden"]
    receipt.lines.append(Bought("Steg", 150, "steg", category="meat"))
    for _ in range(2):
        await manager.async_check_limits()
    assert len(sent) == 2 and "grænsen på 1000 kr. er nået" in sent[1][1]
    await manager.async_load()  # efter en genstart er det stadig sagt
    await manager.async_check_limits()
    assert len(sent) == 2 and manager.limits == {"meat": 1000}
    found = await _ask(hass, "get_purchases")
    assert found["limits"] == {"meat": 1000} and found["limit_names"] == {"meat": "Kød"}
    assert len(found["months"]) == 6 and found["months"][-1] == today.strftime("%Y-%m")
    freezer.tick(timedelta(days=32))  # en ny måned er begyndt forfra
    await manager.async_check_limits()
    assert len(sent) == 2 and manager.limits_told["levels"] == {"meat": 0}
    await _do(hass, "set_category_limit", category="meat", amount=0)
    assert manager.limits == {}
    with pytest.raises(Exception, match="category"):
        await _do(hass, "set_category_limit", category="vrøvl", amount=10)


async def test_smidt_ud_bliver_skrevet_op_og_kan_fortrydes(hass, menu) -> None:
    manager = menu.runtime_data
    await _do(hass, "add_pantry_item", name="2 l mælk")
    await _do(hass, "add_pantry_item", name="karry")
    answer = await _ask(hass, "throw_out", name="mælk")
    assert manager.pantry.get("mælk") is None
    row = manager.thrown[0]
    assert row["name"] == "mælk" and row["text"] == "2 l" and row["cost"] > 0
    assert (await _ask(hass, "get_purchases"))["thrown"]["total"] == row["cost"]
    assert manager.week_report()["thrown"] == row["cost"]
    assert manager.save_spend()["thrown"]
    assert await manager.async_undo(answer["undo"])
    assert manager.pantry.get("mælk") is not None and not manager.thrown
    await _do(hass, "throw_out", name="karry")  # uden mængde: et almindeligt skøn
    assert manager.thrown[0]["cost"] > 0 and manager.thrown[0]["text"] == ""
    with pytest.raises(ServiceValidationError):
        await _do(hass, "throw_out", name="karry")
    await _do(hass, "reset_memory", what=["economy"])
    assert not manager.thrown
