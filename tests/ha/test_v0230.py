"""0.23.0 i Home Assistant: egne priser i baggrunden, push efter valg og stille besked."""

from __future__ import annotations

import pytest
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.menumate import list_ha
from custom_components.menumate.const import DOMAIN

from .test_v0150 import _attrs, _do, menu  # noqa: F401


def _price(hass) -> dict:
    return next(s.attributes for s in hass.states.async_all("sensor") if "lists" in s.attributes)


def _row(hass, text: str) -> dict:
    return next(i for x in _price(hass)["lists"] for i in x["items"] if i["text"].endswith(text))


async def test_own_items_get_a_price_by_themselves(hass, setup, ai_calls, monkeypatch) -> None:
    monkeypatch.setattr(list_ha, "PRICE_DELAY", 0)
    manager = setup.runtime_data
    await _do(hass, "add_shopping_item", item="løg")
    await _do(hass, "add_shopping_item", item="batterier")
    await manager._own_task
    row = _row(hass, "løg")
    assert (row["price"] or row["guess"]) > 0 and row["own"] is True
    unknown = _row(hass, "batterier")
    assert unknown["price"] is None and unknown["guess"] is None
    assert _price(hass)["own_total"] == (row["price"] or row["guess"])
    # AI'en spørges kun om stavningen af det, der ikke findes
    await manager._spell_task
    assert len(ai_calls) == 1 and '["batterier"]' in ai_calls[0].data["instructions"]
    # Slås ikke op igen samme dag, og overlever en genstart
    before = len(manager._provider.offer_calls)
    manager.notify()
    assert manager._own_task.done() and len(manager._provider.offer_calls) == before
    await manager.async_load()
    assert _row(hass, "løg")["price"] == row["price"]
    out = await hass.services.async_call(
        DOMAIN, "update_own_prices", {}, blocking=True, return_response=True
    )
    assert out == {"priced": 1} and len(manager._provider.offer_calls) > before


async def test_a_push_only_to_the_chosen_phones(hass, menu) -> None:  # noqa: F811
    ida = async_mock_service(hass, "notify", "mobile_app_ida")
    bo = async_mock_service(hass, "notify", "mobile_app_bo")
    await _do(hass, "add_shopping_item", item="kaffe")
    assert ida == [] and bo == []  # uden et valg sendes der ikke noget
    values = [p["value"] for p in _attrs(hass)["preferences"]["phones"]]
    assert values == ["notify.mobile_app_bo", "notify.mobile_app_ida"]
    await _do(hass, "send_to_phones", phones=["notify.mobile_app_ida"])
    assert len(ida) == 1 and bo == [] and "Indkøbslisten:" in ida[0].data["message"]
    await _do(hass, "add_shopping_item", item="toiletpapir")
    await _do(hass, "send_to_phones", phones=values)
    # Nu kun det, der er nyt siden sidst
    assert ida[1].data["message"] == bo[0].data["message"] == "Ny på listen: toiletpapir"
    for phones in ([], ["notify.ukendt"]):
        with pytest.raises(ServiceValidationError):
            await _do(hass, "send_to_phones", phones=phones)


async def test_a_phone_that_fails_is_told(hass, menu) -> None:  # noqa: F811
    async def broken(call) -> None:
        raise HomeAssistantError("væk")

    hass.services.async_register("notify", "mobile_app_ida", broken)
    with pytest.raises(ServiceValidationError, match="mobile_app_ida"):
        await _do(hass, "send_to_phones", phones=["notify.mobile_app_ida"])
    assert menu.runtime_data.pushed is None


async def _notice(hass, entry, on: bool) -> None:
    hass.config_entries.async_update_entry(entry, options={**entry.options, "change_notice": on})
    await hass.async_block_till_done()


async def test_changes_are_shown_quietly_in_home_assistant(hass, menu) -> None:  # noqa: F811
    await _notice(hass, menu, True)
    manager = menu.runtime_data
    shown = async_mock_service(hass, "persistent_notification", "create")
    push = async_mock_service(hass, "notify", "mobile_app_ida")
    await manager.async_change_notice()
    shown.clear()
    await _do(hass, "add_shopping_item", item="kaffe")
    assert manager._notice_task is not None and not manager._notice_task.done()
    assert await manager.async_change_notice() == ["Ny på listen: kaffe"]
    assert shown[0].data["notification_id"] == "menumate_changes" and push == []
    key = next(r.key for r in manager.rows() if r.text == "kaffe")
    await manager.async_set_done([key], True)
    assert await manager.async_change_notice() == []  # afkrydsning er ikke en ændring


async def test_the_quiet_notice_can_be_turned_off(hass, setup) -> None:
    await _notice(hass, setup, False)
    await _do(hass, "add_shopping_item", item="kaffe")
    assert setup.runtime_data._notice_task is None
