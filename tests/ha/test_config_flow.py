from datetime import date, timedelta

from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.menumate.const import DOMAIN
from custom_components.menumate.manager import default_start


async def test_user_flow_creates_entry(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"name": " Simon ", "sex": "male", "age": 35, "town": "5000 Odense C", "radius_km": 7},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    options = result["options"]
    assert options["town"] == "5000 Odense C"
    assert options["radius_km"] == 7.0
    [person] = options["persons"]
    assert person["name"] == "Simon"
    assert person["sex"] == "male"
    assert person["age"] == 35
    assert person["age_as_of"] == date.today().isoformat()


async def test_user_flow_requires_name(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "  ", "sex": "other", "age": 30, "town": "", "radius_km": 5}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"name": "name_required"}


async def test_only_one_entry_allowed(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_options_add_and_remove_person(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    result = await hass.config_entries.options.async_init(setup.entry_id)
    assert result["type"] is FlowResultType.MENU

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "add_person"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"name": "Maja", "sex": "female", "age": 3}
    )
    assert result["type"] is FlowResultType.MENU  # tilbage til menuen

    # Dublet afvises
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "add_person"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"name": "maja", "sex": "female", "age": 3}
    )
    assert result["errors"] == {"name": "name_exists"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"name": "Karl", "sex": "male", "age": 71}
    )

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "remove_person"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"persons": ["p3"]},  # Emil
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "finish"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    names = [p["name"] for p in setup.options["persons"]]
    assert names == ["Simon", "Simone", "Maja", "Karl"]
    # Ændringen genindlæser integrationen, og portionerne følger med
    assert len(setup.runtime_data.persons) == 4


async def test_cannot_remove_everyone(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    result = await hass.config_entries.options.async_init(setup.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "remove_person"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"persons": ["p1", "p2", "p3"]}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"persons": "last_person"}


async def test_options_plan_and_stores(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    result = await hass.config_entries.options.async_init(setup.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "plan"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "dinners": 5,
            "max_minutes": 30,
            "repeat_weeks": 2,
            "dislike_block_weeks": 8,
            "dislike_forever": True,
            "wishes": "ingen svampe",
        },
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "stores"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"town": "Odense", "radius_km": 12, "include_online": True, "use_app_price": False},
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "finish"}
    )
    await hass.async_block_till_done()

    settings = setup.runtime_data.settings
    assert settings.dinners == 5
    assert settings.max_minutes == 30
    assert settings.radius_km == 12.0
    assert settings.include_online is True
    assert settings.use_app_price is False
    assert settings.rules.repeat_weeks == 2
    assert settings.rules.dislike_block_weeks is None  # aldrig igen
    assert settings.wishes == "ingen svampe"
    assert setup.runtime_data.location.near == "Odense"


async def test_removed_person_is_cleaned_from_ratings(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await hass.services.async_call(
        DOMAIN, "generate_plan", {"start_date": date.today()}, blocking=True
    )
    manager = setup.runtime_data
    first = manager.dinners[0].dish.name
    await hass.services.async_call(
        DOMAIN,
        "rate_dish",
        {"dish": first, "verdict": "dislike", "disliked_by": ["Emil"]},
        blocking=True,
    )
    options = dict(setup.options)
    options["persons"] = [p for p in options["persons"] if p["id"] != "p3"]
    hass.config_entries.async_update_entry(setup, options=options)
    await hass.async_block_till_done()
    entry = setup.runtime_data.history.latest_for(first)
    assert entry.disliked_by == ()
    assert entry.verdict is None  # ingen er tilbage, som kunne lide det


def test_default_start_is_monday_on_weekends() -> None:
    assert default_start(date(2026, 12, 19)) == date(2026, 12, 21)  # lørdag
    assert default_start(date(2026, 12, 20)) == date(2026, 12, 21)  # søndag
    assert default_start(date(2026, 12, 21)) == date(2026, 12, 21)  # mandag
    assert default_start(date(2026, 12, 23)) == date(2026, 12, 23)  # onsdag


async def test_weekly_schedule_generates_on_chosen_weekday(
    hass: HomeAssistant, options: dict, ai_calls: list, freezer
) -> None:
    from homeassistant.util import dt as dt_util

    from custom_components.menumate.engine.models import Person  # noqa: F401

    from ..fakes import FakeProvider

    options = {**options, "auto_generate": True, "auto_weekday": 6, "auto_hour": 7}
    entry = MockConfigEntry(domain=DOMAIN, title="MenuMate", data={}, options=options)
    entry.add_to_hass(hass)
    hass.config.latitude = 55.3959
    hass.config.longitude = 10.3883
    # Fredag 18. december 2026 kl. 06:59 lokal tid
    freezer.move_to(dt_util.as_utc(dt_util.parse_datetime("2026-12-18T06:59:30-08:00")))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    entry.runtime_data._provider = FakeProvider()

    # Fredag kl. 07:00: forkert ugedag, intet sker
    freezer.tick(timedelta(seconds=40))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert ai_calls == []

    # Søndag kl. 07:00: nu laves menuen
    freezer.move_to(dt_util.as_utc(dt_util.parse_datetime("2026-12-20T06:59:59-08:00")))
    freezer.tick(timedelta(seconds=2))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(ai_calls) == 1
    assert len(entry.runtime_data.dinners) == 3
    assert entry.runtime_data.dinners[0].day == date(2026, 12, 21)  # starter mandag
