"""0.13.0 i Home Assistant: forslag, godkendelse, travle dage, smag, kvittering og bakker."""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import pytest
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.menumate.const import ACTION_APPROVE, ACTION_SWAP_PRICIEST, DOMAIN
from custom_components.menumate.engine.models import Verdict

from ..fakes import FakeProvider
from .test_integration import entity_id, today
from .test_new_features import dinners, make_menu


async def _options(hass: HomeAssistant, entry: MockConfigEntry, **changes) -> None:
    hass.config_entries.async_update_entry(entry, options={**entry.options, **changes})
    await hass.async_block_till_done()
    entry.runtime_data._provider = FakeProvider()


# --- andre forslag ---------------------------------------------------------------------------


async def test_saving_mode_keeps_the_other_dishes_as_suggestions(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    await _options(hass, setup, pool_factor=2, dinners=2)
    await make_menu(hass)
    manager = setup.runtime_data
    assert len(manager.dinners) == 2
    assert len(manager.spares) == 2
    on_menu = {d.dish.name for d in manager.dinners}
    assert not on_menu & {x.dish.name for x in manager.spares}

    first = dinners(hass, setup)[0]
    alternatives = first["alternatives"]
    assert alternatives and alternatives[0]["estimated_cost"] is not None
    calls = len(ai_calls)
    old = first["dish"]
    await hass.services.async_call(
        DOMAIN,
        "use_alternative",
        {"date": first["date"], "dish": alternatives[0]["dish"]},
        blocking=True,
    )
    assert len(ai_calls) == calls  # AI'en bruges ikke
    assert dinners(hass, setup)[0]["dish"] == alternatives[0]["dish"]
    assert any(x.dish.name == old for x in manager.spares)  # den gamle er nu et forslag
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "use_alternative", {"date": first["date"], "dish": "Findes ikke"}, blocking=True
        )
    # Forslagene overlever en genstart
    await hass.config_entries.async_reload(setup.entry_id)
    await hass.async_block_till_done()
    assert len(hass.config_entries.async_get_entry(setup.entry_id).runtime_data.spares) == 2


async def test_without_saving_mode_there_are_no_suggestions(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    assert all(d["alternatives"] == [] for d in dinners(hass, setup))


# --- godkendelse og knapper på telefonen -----------------------------------------------------


async def test_items_wait_for_approval_before_they_reach_your_list(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await _options(hass, setup, external_list="todo.shopping_list", external_write=True)
    await _options(hass, setup, approve_first=True)
    manager = setup.runtime_data
    await make_menu(hass)
    assert manager.waiting_for_approval
    assert manager._wanted() == []  # menuens varer venter
    attrs = hass.states.get(entity_id(hass, setup, "menu")).attributes
    assert attrs["waiting_for_approval"] is True

    await hass.services.async_call(DOMAIN, "approve_menu", {}, blocking=True)
    assert not manager.waiting_for_approval and manager.approved_at is not None
    assert manager._wanted()  # nu kommer menuens varer med
    await hass.services.async_call(DOMAIN, "approve_menu", {"approved": False}, blocking=True)
    assert manager.waiting_for_approval
    # En ny menu skal godkendes igen
    await hass.services.async_call(DOMAIN, "approve_menu", {}, blocking=True)
    await make_menu(hass)
    assert manager.waiting_for_approval


async def test_the_ready_message_has_buttons_and_they_work(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    phone = async_mock_service(hass, "notify", "mobile_app_simon")
    await _options(hass, setup, notify_target=["notify.mobile_app_simon"], pool_factor=2, dinners=2)
    manager = setup.runtime_data
    await manager.async_generate(automatic=True, start=dt_util.now().date())
    actions = phone[-1].data["data"]["actions"]
    assert [a["action"] for a in actions] == [ACTION_APPROVE, ACTION_SWAP_PRICIEST]

    hass.bus.async_fire("mobile_app_notification_action", {"action": ACTION_APPROVE})
    await hass.async_block_till_done()
    assert manager.approved_at is not None
    assert "godkendt" in phone[-1].data["title"]

    priciest = manager.priciest_day()
    old = priciest.dish.name
    calls = len(ai_calls)
    hass.bus.async_fire("mobile_app_notification_action", {"action": ACTION_SWAP_PRICIEST})
    await hass.async_block_till_done()
    new = next(d.dish.name for d in manager.dinners if d.day == priciest.day)
    assert new != old
    assert len(ai_calls) == calls  # et af de andre forslag blev brugt
    assert old in phone[-1].data["title"]
    # Andre apps' knapper rører MenuMate ikke
    hass.bus.async_fire("mobile_app_notification_action", {"action": "NOGET_ANDET"})
    await hass.async_block_till_done()


# --- travle dage fra kalenderen ---------------------------------------------------------------


async def test_busy_evenings_in_the_calendar_get_a_quick_dish(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    start = dt_util.now().date()
    busy = start + timedelta(days=1)
    zone = dt_util.get_default_time_zone()
    at = datetime.combine(busy, datetime.min.time(), tzinfo=zone) + timedelta(hours=17)
    async_mock_service(
        hass,
        "calendar",
        "get_events",
        response={
            "calendar.familie": {
                "events": [
                    {"start": at.isoformat(), "end": (at + timedelta(hours=1)).isoformat(),
                     "summary": "Fodbold"},
                    {"start": start.isoformat(), "end": busy.isoformat(), "summary": "Fødselsdag"},
                ]
            }
        },
        supports_response=SupportsResponse.ONLY,
    )  # fmt: skip
    await _options(hass, setup, busy_calendars=["calendar.familie"], easy_minutes=15)
    manager = setup.runtime_data
    await make_menu(hass)
    assert manager.busy == {busy.isoformat(): "Fodbold"}
    assert manager.settings.limit_for(busy) == 15
    assert manager.settings.limit_for(start) == manager.settings.max_minutes
    day = next(d for d in dinners(hass, setup) if d["date"] == busy.isoformat())
    assert day["busy"] == "Fodbold"
    assert any("Fodbold" in n for n in manager.all_notes())
    assert "15" in ai_calls[0].data["instructions"]


# --- lært af bedømmelserne -----------------------------------------------------------------


async def test_ingredients_in_disliked_dishes_are_learned(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    from custom_components.menumate.engine.ai_output import Dish, Ingredient

    aubergine = [Ingredient("aubergine", 300, "g"), Ingredient("ris", 300, "g")]
    manager.recipes = [
        Dish("Aubergine i ovn", 30, "", tuple(aubergine), ("Bag",)),
        Dish("Moussaka", 60, "", (*aubergine, Ingredient("hakket lam", 400, "g")), ("Bag",)),
    ]
    day = dt_util.now().date()
    manager.history.rate("Aubergine i ovn", Verdict.DISLIKE, day, disliked_by=("p3",))
    manager.history.rate(
        "Moussaka", Verdict.DISLIKE, day - timedelta(days=7), disliked_by=("p3",),
        served_on=day - timedelta(days=7),
    )  # fmt: skip
    learned = manager.preferences()["learned_dislikes"]
    assert [x["item"] for x in learned] == ["aubergine"]
    assert learned[0]["who"] == ["Emil"]
    await make_menu(hass)
    prompt = ai_calls[-1].data["instructions"]
    assert "Brug helst ikke: aubergine" in prompt
    assert "Emil" not in prompt  # navne sendes aldrig
    # Står det på Undgå, er det ikke længere "lært"
    await hass.services.async_call(DOMAIN, "add_avoid_item", {"name": "aubergine"}, blocking=True)
    assert manager.preferences()["learned_dislikes"] == []


# --- kvittering fra et billede ------------------------------------------------------------


async def test_a_receipt_photo_becomes_a_receipt_and_paid_prices(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    potatoes = next(r for r in manager.rows() if r.item and r.item.name == "kartofler")
    body = json.dumps(
        {
            "store": "Netto",
            "date": dt_util.now().date().isoformat(),
            "total": "231,75",
            "items": [
                {"text": "KARTOFLER 2KG", "price": 18.5},
                {"text": "PANT", "price": 3},
                {"text": "CHOKOLADE", "price": 22},
            ],
        }
    )
    reader = async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"conversation_id": "x", "data": body},
        supports_response=SupportsResponse.ONLY,
    )
    result = await hass.services.async_call(
        DOMAIN,
        "read_receipt",
        {"image": {"media_content_id": "media-source://camera/camera.bon"}},
        blocking=True,
        return_response=True,
    )
    sent = reader[0].data
    assert sent["attachments"][0]["media_content_id"] == "media-source://camera/camera.bon"
    assert result["total"] == 231.75
    assert [m["price"] for m in result["matched"]] == [18.5]
    assert manager.paid[potatoes.key] == 18.5 and potatoes.key in manager.checked
    receipt = manager.ledger.receipts[-1]
    assert receipt.amount == 231.75 and receipt.note == "Læst fra billede"

    bad = async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"conversation_id": "x", "data": "Jeg kan ikke se noget"},
        supports_response=SupportsResponse.ONLY,
    )
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "read_receipt", {"image": "media-source://camera/camera.bon"}, blocking=True
        )
    assert bad


# --- bakker og rester ------------------------------------------------------------------------


async def test_a_whole_meat_tray_goes_to_the_pantry_and_the_rest_stays(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": today(hass), "saving": False}, blocking=True
    )
    manager = setup.runtime_data
    meat = next((r for r in manager.rows() if r.item and r.item.name == "hakket svinekød"), None)
    assert meat is not None
    item = meat.item
    if item.bought_amount is None:
        pytest.skip("tilbuddet passede præcis til mængden")
    await manager.async_set_done([meat.key], True)
    have = manager.pantry.get("hakket svinekød")
    assert have.amount == pytest.approx(item.bought_amount)
    # Frisk kød, der bliver tilovers, får en kort holdbarhed, så det bruges først
    assert have.expires == dt_util.now().date() + timedelta(days=3)
    day = next(d.day for d in manager.dinners if "Frikadeller" in d.dish.name)
    await manager.async_mark_cooked(day)
    left = manager.pantry.get("hakket svinekød")
    assert left is not None and left.amount == pytest.approx(item.bought_amount - item.amount)


async def test_the_list_shows_what_to_buy(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    items = [i for lst in manager.store_lists() for i in lst["items"]]
    packed = [r for r in manager.rows() if r.item and r.item.packages and r.item.packages > 1]
    for row in packed:
        assert "×" in row.text or " stk " in row.text
        shown = next(i for i in items if i["key"] == row.key)
        assert shown["uses"].startswith("menuen bruger")


# --- 0.13.2 ----------------------------------------------------------------------------------


async def test_days_without_dinner_are_skipped(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    start = dt_util.now().date()
    skip = start + timedelta(days=1)
    await _options(hass, setup, skip_dates=f"{skip:%d.%m.%Y}", dinners=3)
    await make_menu(hass)
    manager = setup.runtime_data
    days = [d.day for d in manager.dinners]
    assert skip not in days and len(days) == 2
    assert any("uden aftensmad" in n for n in manager.all_notes())


async def test_cold_limit_and_tray_sizes_come_from_the_options(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    await _options(hass, setup, cold_max=0, meat_packs="500, 1000")
    manager = setup.runtime_data
    assert manager.settings.max_cold == 0 and manager.settings.meat_packs == (0.5, 1.0)
    await make_menu(hass)
    assert "Alle retter skal være varm aftensmad" in ai_calls[-1].data["instructions"]
    prefs = manager.preferences()
    assert prefs["cold_max"] == 0 and prefs["meat_packs"] == "500, 1000"
    assert all(d["cold"] is False for d in dinners(hass, setup))


# --- 0.13.3: vi spiser ude -------------------------------------------------------------------


async def test_eating_out_takes_the_dish_off_and_can_be_undone(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    day = manager.dinners[1].day
    dish = manager.dinners[1].dish.name
    calls = len(ai_calls)
    await hass.services.async_call(DOMAIN, "eat_out", {"date": day.isoformat()}, blocking=True)
    assert day not in [d.day for d in manager.dinners]
    assert len(ai_calls) == calls  # AI'en bruges ikke
    out = hass.states.get(entity_id(hass, setup, "menu")).attributes["eating_out"]
    assert out == [{"date": day.isoformat(), "weekday": out[0]["weekday"], "dish": dish}]
    assert day in manager.settings.skip_dates  # næste menu springer dagen over

    await hass.services.async_call(
        DOMAIN, "eat_out", {"date": day.isoformat(), "eating_out": False}, blocking=True
    )
    assert next(d.dish.name for d in manager.dinners if d.day == day) == dish
    assert manager.eating_out == {}


async def test_eating_out_every_week_and_leftovers_move(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    first, second = manager.dinners[0], manager.dinners[1]
    await manager.async_set_leftovers(first.day)
    await hass.services.async_call(
        DOMAIN, "eat_out", {"date": first.day.isoformat(), "every_week": True}, blocking=True
    )
    after = next(d for d in manager.dinners if d.day == second.day)
    assert not after.is_leftovers and after.dish.name == first.dish.name  # laves dagen efter
    assert first.day.weekday() not in manager.settings.weekdays
    # En ny menu springer dagen over
    await make_menu(hass)
    assert first.day not in [d.day for d in manager.dinners]
