"""Grænser, måneder og det, der smides ud, som man selv ville. Med SHOTS=mappe gemmes billeder."""

from __future__ import annotations

import os
from datetime import date, timedelta
from typing import Any

BON = (("Hakket oksekød", 180, "meat"), ("Bananer", 25, "fruit"), ("Chips <b>", 40, "snacks"))


async def run(page: Any, house: Any, base: str) -> None:
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    await page.set_viewport_size({"width": 390, "height": 850})

    async def shot(name: str) -> None:
        if folder := os.environ.get("SHOTS"):
            await page.wait_for_timeout(400)
            await page.screenshot(path=f"{folder}/menu-{name}.png")

    async def do(service: str, **data: Any) -> Any:
        return await house.post(f"/api/services/menumate/{service}", json=data)

    today = date.today()
    await do("add_receipt", amount=300, store="Netto")
    states = await house.ask({"type": "get_states"})
    bon = next(r["id"] for s in states for r in s["attributes"].get("receipts") or [])
    for name, price, category in BON:
        await do("add_receipt_line", id=bon, name=name, price=price, category=category)
    old = (today - timedelta(days=2)).isoformat()
    await do("add_pantry_item", name="1 l mælk", expires=old)

    await page.goto(f"{base}/mate-test/menumate-card", timeout=90000)
    card = page.locator("menumate-card").first
    await card.locator("[data-act=tab][data-tab=pantry]").first.click(timeout=60000)
    await card.locator("[data-act=pantry-throw]").first.click()
    await card.locator("[data-act=tab][data-tab=economy]").first.click()
    meat = card.locator("[data-act=bought-open][data-key=meat]")
    await meat.click()
    more = card.locator(".catmore")
    assert await more.locator(".srow").count() == 6
    await more.locator("input").fill("x")
    await more.locator("[data-act=limit-save]").click()
    await more.locator("input").fill("200")
    await more.locator("input").press("Enter")
    await card.locator("[data-key=meat]", has_text=" af ").first.wait_for()
    await meat.scroll_into_view_if_needed()
    await shot("graense")
    await card.get_by_text("🗑 Smidt ud").first.scroll_into_view_if_needed()
    await shot("smidt-ud")
    await card.locator("[data-act=tab][data-tab=menu]").first.click()
    await card.locator("[data-act=hm-open][data-key=useup]").click()
    await card.locator("[data-act=make-from][data-up='1']").first.wait_for()
    await shot("brug-op")
    await card.locator("[data-act=hm-open][data-key=party]").click()
    await card.locator("[data-act=hm-guest-new]").click()
    for key, text in (("", "Tante <b>"), ("Cannot", "gluten"), ("Avoid", "svampe"), ("Note", "Te")):
        await card.locator(f"[data-input=hmGuest{key}]").fill(text)
    await card.locator("[data-act=hm-guest-step][data-field=children][data-delta='1']").click()
    assert await card.locator("[data-input=hmGuest]").input_value() == "Tante <b>"
    await shot("gaestekort")
    await card.locator("[data-act=hm-guest-save]").click()
    chip = card.locator("[data-act=hm-guest]", has_text="Tante <b>")
    await chip.click()
    await card.locator(".got", has_text="gluten").first.wait_for()
    await chip.scroll_into_view_if_needed()
    await shot("gaester")
    await card.locator("[data-act=hm-guest-edit]").first.click()
    await card.locator("[data-act=hm-guest-drop]").click()
    await chip.wait_for(state="detached")
    assert not errors, errors
