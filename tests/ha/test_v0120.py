"""0.12.0 i Home Assistant: betalte priser, egne opskrifter, spisetid, advarsler og modtagere."""

from dataclasses import replace
from datetime import datetime, timedelta

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine.ai_output import Dish, Ingredient
from custom_components.menumate.targets import notify_options, notify_targets

from .test_integration import entity_id
from .test_new_features import dinners, make_menu

# --- betalte priser ----------------------------------------------------------------------


async def test_paid_price_ticks_the_item_counts_in_economy_and_is_remembered(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    row = next(
        r for r in manager.rows() if r.item and not r.item.covered_by_pantry and not r.item.on_offer
    )
    await hass.services.async_call(
        DOMAIN, "set_paid_price", {"key": row.key, "price": 37.5}, blocking=True
    )
    assert row.key in manager.checked
    assert manager.paid[row.key] == 37.5
    purchase = manager.ledger.purchases[f"{manager.menu_id}|{row.key}"]
    assert purchase.amount == 37.5 and not purchase.estimated
    entry = next(iter(v for k, v in manager.prices.seen.items() if v.paid is not None))
    assert entry.paid and entry.paid > 0
    # Ret prisen: samme køb, nyt beløb
    await hass.services.async_call(
        DOMAIN, "set_paid_price", {"key": row.key, "price": 40}, blocking=True
    )
    assert manager.ledger.purchases[f"{manager.menu_id}|{row.key}"].amount == 40
    # Kortet får prisen med
    lists = manager.store_lists()
    item = next(i for lst in lists for i in lst["items"] if i["key"] == row.key)
    assert item["paid"] == 40 and item["can_pay"]


async def test_paid_price_needs_a_menu_item(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await make_menu(hass)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "set_paid_price", {"key": "findes-ikke", "price": 10}, blocking=True
        )


# --- egne opskrifter ---------------------------------------------------------------------


async def test_own_recipes_come_on_the_menu(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    await hass.services.async_call(
        DOMAIN,
        "add_recipe",
        {
            "name": "Mormors boller i karry",
            "minutes": 40,
            "ingredients": "500 g hakket svinekød\n2 løg\n300 g ris\n1 spsk karry",
            "steps": "1. Rør farsen\n2. Kog bollerne\n3. Lav sovsen",
        },
        blocking=True,
    )
    manager = setup.runtime_data
    assert [r.name for r in manager.recipes] == ["Mormors boller i karry"]
    assert manager.recipes[0].steps[0] == "Rør farsen"
    await hass.services.async_call(DOMAIN, "set_own_recipe_count", {"count": 1}, blocking=True)
    await make_menu(hass)
    own = [d for d in dinners(hass, setup) if d["own"]]
    assert [d["dish"] for d in own] == ["Mormors boller i karry"]
    prefs = hass.states.get(entity_id(hass, setup, "menu")).attributes["preferences"]
    assert prefs["own_count"] == 1 and prefs["recipes"][0]["minutes"] == 40

    # Samme navn igen: fejl, medmindre der overskrives
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "add_recipe",
            {"name": "mormors boller i karry", "minutes": 30, "ingredients": "1 løg"},
            blocking=True,
        )
    await hass.services.async_call(
        DOMAIN, "remove_recipe", {"name": "Mormors boller i karry"}, blocking=True
    )
    assert manager.recipes == []


async def test_only_own_recipes_skip_the_ai(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    for name in ("Egen ret et", "Egen ret to", "Egen ret tre"):
        await hass.services.async_call(
            DOMAIN,
            "add_recipe",
            {"name": name, "minutes": 20, "ingredients": "800 g kartofler, 2 løg"},
            blocking=True,
        )
    await hass.services.async_call(DOMAIN, "set_own_recipe_count", {"count": 3}, blocking=True)
    calls = len(ai_calls)
    await make_menu(hass)
    assert len(ai_calls) == calls
    assert all(d["own"] for d in dinners(hass, setup))


async def test_save_dish_from_menu_as_recipe(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await make_menu(hass)
    first = dinners(hass, setup)[0]
    await hass.services.async_call(DOMAIN, "save_as_recipe", {"date": first["date"]}, blocking=True)
    manager = setup.runtime_data
    assert [r.name for r in manager.recipes] == [first["dish"]]
    assert manager.recipes[0].own


async def test_bad_recipe_text_is_refused(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "add_recipe",
            {"name": "Tom", "minutes": 10, "ingredients": "  \n "},
            blocking=True,
        )


# --- spisetid og besked om at starte ------------------------------------------------------


async def test_start_message_comes_once_before_dinner(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    await hass.services.async_call(
        DOMAIN, "set_dinner_time", {"time": "18:00", "lead": 10}, blocking=True
    )
    tonight = next(d for d in manager.dinners if d.day == dt_util.now().date())
    created = async_mock_service(hass, "persistent_notification", "create")
    zone = dt_util.get_default_time_zone()
    eat = datetime.combine(tonight.day, datetime.min.time(), tzinfo=zone) + timedelta(hours=18)
    start = eat - timedelta(minutes=tonight.dish.minutes)

    assert not await manager.async_check_start(start - timedelta(minutes=30))
    assert await manager.async_check_start(start - timedelta(minutes=10))
    assert not await manager.async_check_start(start)  # kun én gang om dagen
    assert len(created) == 1
    assert tonight.dish.name in created[0].data["title"]
    assert start.strftime("%H:%M") in created[0].data["message"]
    assert dinners(hass, setup)[0]["start_at"] == start.strftime("%H:%M")

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "set_dinner_time", {"time": "kl. 6"}, blocking=True)
    await hass.services.async_call(DOMAIN, "set_dinner_time", {"time": ""}, blocking=True)
    assert manager.dinner_time is None


async def test_no_start_message_for_a_cooked_dish(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    await hass.services.async_call(DOMAIN, "set_dinner_time", {"time": "18:00"}, blocking=True)
    tonight = manager.dinners[0]
    await manager.async_mark_cooked(tonight.day)
    zone = dt_util.get_default_time_zone()
    at = datetime.combine(tonight.day, datetime.min.time(), tzinfo=zone) + timedelta(hours=17)
    assert not await manager.async_check_start(at)


# --- advarsel om navn og ingredienser -----------------------------------------------------


async def test_existing_dish_without_promised_pasta_is_flagged(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    bad = Dish(
        name="Oksekødgryde med pasta og tomater",
        minutes=40,
        description="",
        ingredients=(
            Ingredient("oksekød", 500, "g"),
            Ingredient("hakkede tomater", 2, "dåse"),
        ),
        steps=("Brun kødet", "Simr"),
    )
    manager.dinners[0] = replace(manager.dinners[0], dish=bad)
    manager.notify()
    await hass.async_block_till_done()
    assert dinners(hass, setup)[0]["title_missing"] == ["pasta"]
    assert dinners(hass, setup)[1]["title_missing"] == []


# --- modtagere af beskeder ----------------------------------------------------------------


def test_old_single_target_becomes_a_list() -> None:
    assert notify_targets("notify.mobile_app_telefon") == ["notify.mobile_app_telefon"]
    assert notify_targets("mobile_app_a, notify.mobile_app_b") == [
        "notify.mobile_app_a",
        "notify.mobile_app_b",
    ]
    assert notify_targets(["notify.x", "notify.x"]) == ["notify.x"]
    assert notify_targets("") == [] and notify_targets(None) == []


async def test_messages_go_to_every_chosen_phone(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    first = async_mock_service(hass, "notify", "mobile_app_simon")
    second = async_mock_service(hass, "notify", "mobile_app_simone")
    hass.config_entries.async_update_entry(
        setup,
        options={
            **setup.options,
            "notify_target": ["notify.mobile_app_simon", "notify.mobile_app_simone"],
        },
    )
    await hass.async_block_till_done()
    manager = hass.config_entries.async_get_entry(setup.entry_id).runtime_data
    await manager.async_send_notification("Titel", "Besked")
    assert len(first) == 1 and len(second) == 1
    options = notify_options(hass, ["notify.gammel"])
    values = [o["value"] for o in options]
    assert values[:2] == ["notify.mobile_app_simon", "notify.mobile_app_simone"]
    assert "notify.gammel" in values
    assert options[0]["label"].startswith("📱")
