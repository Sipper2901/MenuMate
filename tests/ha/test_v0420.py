"""0.42.0: guiden, gemte indstillinger, siden kan gemmes, og «Har I stadig det?»."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import probatio
import pytest
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine.stockcheck import DEFAULT_DAYS

from .test_config_flow import open_options
from .test_integration import entity_id
from .test_v0150 import _do

PHONE = "notify.mobile_app_telefon"


@pytest.fixture
def phone(hass, setup):
    calls = async_mock_service(hass, "notify", "mobile_app_telefon")
    setup.runtime_data._set_options(notify_target=[PHONE])
    return calls


def _frontend(fields: list[dict[str, Any]]) -> dict[str, Any]:
    """Det, Home Assistants side starter med at have udfyldt (compute-initial-ha-form-data.ts)."""
    data: dict[str, Any] = {}
    for f in fields:
        suggested = (f.get("description") or {}).get("suggested_value")
        if suggested is not None:
            data[f["name"]] = suggested
        elif "default" in f:
            data[f["name"]] = f["default"]
        elif f.get("type") == "expandable":
            inner = _frontend(f["schema"])
            if f.get("required") or inner:
                data[f["name"]] = inner
    return data


def _missing(fields: list[dict[str, Any]], data: dict[str, Any]) -> list[str]:
    """Felterne, siden siger mangler (step-flow-form.ts)."""
    found = []
    for f in fields:
        value = data.get(f["name"])
        if f.get("required") and value in ("", None):
            found.append(f["name"])
        elif f.get("type") == "expandable" and (f.get("required") or value is not None):
            found += _missing(f["schema"], value)
    return found


def _serialize(schema) -> list[dict[str, Any]]:
    return probatio.to_field_list(schema, custom_serializer=cv.custom_serializer)


async def test_the_settings_can_be_saved_without_opening_every_section(hass, setup) -> None:
    """0.41.0: siden sagde «ikke alle felter er udfyldt», og intet kunne gemmes."""
    result = await open_options(hass, setup)
    fields = _serialize(result["data_schema"])
    data = _frontend(fields)
    assert _missing(fields, data) == []
    data["menu"]["skip_dates"] = "21.12.2026, 22.12.2026"
    result = await hass.config_entries.options.async_configure(result["flow_id"], data)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert setup.options["skip_dates"] == "21.12.2026, 22.12.2026"
    assert setup.options["stock_check_days"] == DEFAULT_DAYS


async def test_a_wrong_date_is_told_and_nothing_is_lost(hass, setup) -> None:
    result = await open_options(hass, setup)
    data = _frontend(_serialize(result["data_schema"]))
    data["menu"]["skip_dates"] = "juleaften"
    data["stock"]["days_dairy"] = 14
    result = await hass.config_entries.options.async_configure(result["flow_id"], data)
    assert result["errors"] == {"base": "bad_dates"}
    again = _frontend(_serialize(result["data_schema"]))
    assert again["menu"]["skip_dates"] == "juleaften" and again["stock"]["days_dairy"] == 14


async def test_sections_that_are_not_sent_keep_what_was_saved(hass, setup) -> None:
    setup.runtime_data._set_options(price_watch=True, stock_check=False)
    await hass.async_block_till_done()
    result = await open_options(hass, setup)
    data = _frontend(_serialize(result["data_schema"]))
    del data["smart"], data["stock"]
    await hass.config_entries.options.async_configure(result["flow_id"], data)
    assert setup.options["price_watch"] is True and setup.options["stock_check"] is False


# --- guiden -----------------------------------------------------------------------------------


async def _guide(hass, flow_id: str, adults: str = "Simon", **changes) -> dict[str, Any]:
    """Tryk Næste på hvert trin med det, siden selv har udfyldt, og ``changes``."""
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"adults": adults, "more": True, **changes.get("people", {})}
    )
    for step in ("shop", "food", "menu", "phone"):
        assert result["type"] is FlowResultType.FORM and result["step_id"] == step, result
        fields = _serialize(result["data_schema"])
        data = {**_frontend(fields), **changes.get(step, {})}
        assert _missing(fields, data) == []
        result = await hass.config_entries.flow.async_configure(result["flow_id"], data)
    return result


async def test_the_guide_goes_all_the_way(hass) -> None:
    hass.states.async_set("ai_task.ollama", "unknown")
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["step_id"] == "people"
    result = await _guide(
        hass,
        result["flow_id"],
        adults="Simone 25 og Simon",
        people={"notify_target": ["notify.x"], "ai_task_entity": "ai_task.ollama"},
        shop={"town": "8000 Aarhus"},
        menu={"menu_days": ["0", "1", "2"]},
        phone={"external_list": "todo.indkob"},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    options = result["options"]
    assert [p["name"] for p in options["persons"]] == ["Simone", "Simon"]
    assert options["favorite_stores"] == []  # ingen butikker er valgt på forhånd
    assert options["dinners"] == 3 and options["town"] == "8000 Aarhus"
    assert options["fail_target"] == ["notify.x"] and options["external_write"] is True
    assert options["ai_task_entity"] == "ai_task.ollama"
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    prefs = entry.runtime_data.preferences()
    assert prefs["new_here"] is True and prefs["ai_ready"] is True


async def test_one_page_is_enough(hass) -> None:
    """Kom i gang på ét minut: navne og et tryk. Det hele er de samme valg som i de lange trin."""
    hass.states.async_set("person.simon", "home", {"friendly_name": "Simon"})
    hass.states.async_set("ai_task.ollama", "unknown")
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    fields = {str(k): k for k in result["data_schema"].schema}
    assert fields["adults"].description == {"suggested_value": "Simon"}
    assert fields["ai_task_entity"].description == {"suggested_value": "ai_task.ollama"}
    flow = result["flow_id"]
    for given, wrong in (
        ({"adults": " , "}, {"adults": "name_required"}),
        ({"adults": "Simon", "children": "Emil"}, {"children": "child_age"}),
        ({"adults": "Simon", "children": "simon 7"}, {"children": "name_exists"}),
        ({"adults": "12"}, {"adults": "name_required"}),
    ):
        result = await hass.config_entries.flow.async_configure(flow, given)
        assert result["errors"] == wrong, given
    result = await hass.config_entries.flow.async_configure(
        flow, {"adults": "Simon, Simone 25", "children": "Emil 7 år; Maja (3)"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    short = dict(result["options"])
    people = [(p["name"], p["age"], p["kind"]) for p in short.pop("persons")]
    assert people == [
        ("Simon", 30, "adult"), ("Simone", 25, "adult"), ("Emil", 7, "child"), ("Maja", 3, "child"),
    ]  # fmt: skip
    await hass.async_block_till_done()
    await hass.config_entries.async_remove(result["result"].entry_id)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "people"}
    )
    result = await _guide(hass, result["flow_id"])
    long = {k: v for k, v in result["options"].items() if k != "persons"}
    assert long == short


async def test_a_wrong_choice_of_stores_is_told(hass) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"adults": "Simon", "more": True}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"radius_km": 5, "favorite_stores": ["Netto", "Bilka"], "max_stores": "1",
         "monthly_budget": 0},
    )  # fmt: skip
    assert result["step_id"] == "shop" and result["errors"] == {"base": "max_below_favorites"}


async def test_deleting_and_adding_again_brings_everything_back(hass, setup) -> None:
    setup.runtime_data._set_options(
        avoid_items="svampe", salling_key="hemmelig", rema_accounts=[{"id": "a"}]
    )
    await _do(hass, "add_pantry_item", name="2 kg kartofler")
    old = dict(setup.options)
    await hass.config_entries.async_remove(setup.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == ["restore", "people"]
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "restore"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    secrets = ("salling_key", "rema_accounts")
    assert dict(entry.options) == {k: v for k, v in old.items() if k not in secrets}
    assert [i.name for i in entry.runtime_data.pantry.items] == ["kartofler"]


async def test_you_can_also_start_over(hass, setup) -> None:
    await hass.config_entries.async_remove(setup.entry_id)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "people"}
    )
    result = await _guide(hass, result["flow_id"])
    assert [p["name"] for p in result["options"]["persons"]] == ["Simon"]


# --- har I stadig det? ------------------------------------------------------------------------


def _age(manager, name: str, days: int) -> None:
    manager.stock.checks[name].since = dt_util.now().date() - timedelta(days=days)


def _pantry(hass, setup) -> dict[str, Any]:
    return hass.states.get(entity_id(hass, setup, "pantry")).attributes


async def test_the_daily_question(hass, setup, phone) -> None:
    await _do(hass, "add_pantry_item", name="1 l mælk, pasta")
    await hass.async_block_till_done()
    manager = setup.runtime_data
    _age(manager, "mælk", 10)
    now = dt_util.now().replace(hour=15, minute=0, second=6, microsecond=0)
    async_fire_time_changed(hass, now + timedelta(days=0 if now > dt_util.now() else 1))
    await hass.async_block_till_done()
    [call] = phone
    assert call.data["title"] == "Har I stadig det her på lageret?"
    assert call.data["message"] == "• 1 l mælk"
    assert call.data["data"]["tag"] == "menumate_stock"  # må ikke overskrive «menuen er klar»
    assert [a["title"] for a in call.data["data"]["actions"]] == [
        "Ja, den er der", "Nej, den er brugt", "Spørg om en uge",
    ]  # fmt: skip
    assert [i["name"] for i in _pantry(hass, setup)["stock_due"]] == ["mælk"]
    await manager.async_check_stock()
    assert len(phone) == 1  # først igen om en uge


async def _press(hass, action: str) -> None:
    hass.bus.async_fire("mobile_app_notification_action", {"action": action})
    await hass.async_block_till_done()


async def test_the_buttons_on_the_phone(hass, setup, phone) -> None:
    await _do(hass, "add_pantry_item", name="1 l mælk")
    manager = setup.runtime_data
    _age(manager, "mælk", 30)
    await _do(hass, "check_stock")
    await _press(hass, "MENUMATE_STOCK_YES")
    assert manager.stock_due() == [] and manager.pantry.get("mælk")
    # Den anden telefon trykker bagefter: der sker ikke mere
    await _press(hass, "MENUMATE_STOCK_GONE")
    assert manager.pantry.get("mælk")
    _age(manager, "mælk", 30)
    await _do(hass, "check_stock")
    await _press(hass, "MENUMATE_STOCK_GONE")
    assert manager.pantry.get("mælk") is None


async def test_answers_from_the_card(hass, setup, phone) -> None:
    await _do(hass, "add_pantry_item", name="1 l mælk, 200 g skinke, pasta")
    manager = setup.runtime_data
    for name in ("mælk", "skinke"):
        _age(manager, name, 30)
    await _do(hass, "answer_stock_check", answer="gone", names=["skinke"])
    assert manager.pantry.get("skinke") is None
    await _do(hass, "answer_stock_check", answer="yes")
    assert manager.stock_due() == []
    with pytest.raises(ServiceValidationError):
        await _do(hass, "answer_stock_check", answer="yes", names=["østers"])


async def test_your_own_date_and_a_restart(hass, setup, phone) -> None:
    await _do(hass, "add_pantry_item", name="1 kg kylling på frost")
    today = dt_util.now().date()
    await _do(hass, "set_check_date", name="kylling", date=today.isoformat())
    await hass.config_entries.async_reload(setup.entry_id)
    await hass.async_block_till_done()
    manager = setup.runtime_data
    manager._set_options(stock_check=False)  # en valgt dato gælder stadig
    [item] = _pantry(hass, setup)["items"]
    assert item["check"] == today.isoformat() and item["check_own"] is True
    assert [i.name for i in manager.stock_due()] == ["kylling"]
    await _do(hass, "set_check_date", name="kylling")
    assert manager.stock_due() == []


async def test_changing_the_amount_counts_as_an_answer(hass, setup) -> None:
    await _do(hass, "add_pantry_item", name="1 l mælk")
    manager = setup.runtime_data
    _age(manager, "mælk", 30)
    await _do(hass, "update_pantry_item", name="mælk", amount=0.5, unit="l")
    assert manager.stock_due() == []
