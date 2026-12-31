from datetime import date, timedelta

from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.menumate.const import DOMAIN
from custom_components.menumate.manager import default_start


async def test_user_flow_requires_name(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"adults": "  "})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"adults": "name_required"}


async def test_only_one_entry_allowed(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


SECTIONS = (
    "people",
    "change",
    "food",
    "menu",
    "shop",
    "lists",
    "rema_app",
    "pantry",
    "stock",
    "rules",
    "ai",
    "schedule",
    "smart",
)


def age_key(hass: HomeAssistant, name: str) -> str:
    return f"{name} – {'alder' if hass.config.language.startswith('da') else 'age'}"


async def submit(hass: HomeAssistant, flow_id: str, **sections: dict):
    """Send siden med de givne sektioner. Resten får standardværdierne fra siden."""
    return await hass.config_entries.options.async_configure(
        flow_id, {name: sections.get(name, {}) for name in SECTIONS}
    )


async def open_options(hass: HomeAssistant, entry: MockConfigEntry):
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    return result


async def test_settings_are_one_page_with_everything(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    result = await open_options(hass, setup)
    schema = result["data_schema"].schema
    assert [str(k) for k in schema] == list(SECTIONS)
    people = next(v for k, v in schema.items() if str(k) == "people").schema.schema
    names = ["Simon", "Simone", "Emil"]
    assert {str(k) for k in people} == {*names, *(age_key(hass, n) for n in names)}
    # Siden viser, hvem der er i husstanden
    assert "Emil (child, 7 years)" in result["description_placeholders"]["persons"]


async def test_submitting_saves_at_once(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    result = await open_options(hass, setup)
    result = await submit(hass, result["flow_id"])
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert [p["name"] for p in setup.options["persons"]] == ["Simon", "Simone", "Emil"]


async def test_add_a_child_and_a_teenager_as_adult(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    result = await open_options(hass, setup)
    result = await submit(
        hass,
        result["flow_id"],
        change={"new_name": "Maja", "new_kind": "child", "new_sex": "female", "new_age": 3},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    result = await open_options(hass, setup)
    result = await submit(
        hass,
        result["flow_id"],
        change={"new_name": "Alma", "new_kind": "adult", "new_sex": "female", "new_age": 15},
    )
    await hass.async_block_till_done()

    persons = {p["name"]: p for p in setup.options["persons"]}
    assert list(persons) == ["Simon", "Simone", "Emil", "Maja", "Alma"]
    assert persons["Maja"]["kind"] == "child"
    assert persons["Alma"]["kind"] == "adult"
    # En 15-årig, der er valgt som voksen, tæller med som voksen
    summary = {p["name"]: p for p in setup.runtime_data.household_summary()}
    assert summary["Alma"]["adult"] is True
    assert summary["Maja"]["adult"] is False
    assert summary["Emil"]["adult"] is False


async def test_change_adult_or_child_and_age_for_existing_people(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    result = await open_options(hass, setup)
    result = await submit(
        hass,
        result["flow_id"],
        people={"Emil": "adult", age_key(hass, "Emil"): 14, "Simon": "adult"},
    )
    await hass.async_block_till_done()
    persons = {p["name"]: p for p in setup.options["persons"]}
    assert persons["Emil"]["kind"] == "adult"
    assert persons["Emil"]["age"] == 14
    assert persons["Emil"]["age_as_of"] == dt_util.now().date().isoformat()
    # Uændrede valg fylder ikke noget ekstra i de gemte data
    assert "kind" not in persons["Simon"]
    assert persons["Simon"]["age"] == 35
    assert setup.runtime_data.household_summary()[2]["adult"] is True


async def test_duplicate_and_missing_age_are_refused(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    result = await open_options(hass, setup)
    result = await submit(
        hass, result["flow_id"], change={"new_name": "emil", "new_kind": "child", "new_age": 5}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "name_exists"}

    result = await submit(hass, result["flow_id"], change={"new_name": "Karl"})
    assert result["errors"] == {"base": "age_required"}

    result = await submit(hass, result["flow_id"], change={"new_name": "Karl", "new_age": 71})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_remove_a_person_and_re_add_the_same_name(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    result = await open_options(hass, setup)
    result = await submit(
        hass,
        result["flow_id"],
        change={"remove": ["p3"], "new_name": "Emil", "new_kind": "child", "new_age": 8},
    )
    await hass.async_block_till_done()
    persons = setup.options["persons"]
    assert [p["name"] for p in persons] == ["Simon", "Simone", "Emil"]
    assert persons[2]["age"] == 8 and persons[2]["id"] != "p3"


async def test_cannot_remove_everyone(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    result = await open_options(hass, setup)
    result = await submit(hass, result["flow_id"], change={"remove": ["p1", "p2", "p3"]})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "last_person"}


async def test_add_more_saves_and_shows_the_page_again(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    result = await open_options(hass, setup)
    result = await submit(
        hass,
        result["flow_id"],
        change={"new_name": "Maja", "new_kind": "child", "new_age": 3, "add_more": True},
    )
    assert result["type"] is FlowResultType.FORM  # siden vises igen
    await hass.async_block_till_done()
    assert [p["name"] for p in setup.options["persons"]][-1] == "Maja"  # allerede gemt
    assert "Maja (child, 3 years)" in result["description_placeholders"]["persons"]

    result = await submit(
        hass, result["flow_id"], change={"new_name": "Karl", "new_kind": "adult", "new_age": 71}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert [p["name"] for p in setup.options["persons"]][-2:] == ["Maja", "Karl"]


async def test_diet_spice_and_saving_are_saved(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    result = await open_options(hass, setup)
    result = await submit(
        hass,
        result["flow_id"],
        food={
            "diets": ["vegetarian", "high_protein", "kid_friendly"],
            "spice": "medium",
            "wishes": "ingen svampe",
        },
        shop={"pool_factor": "3"},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    settings = setup.runtime_data.settings
    assert settings.diets == ("kid_friendly", "high_protein", "vegetarian")
    assert settings.spice == "medium"
    assert settings.pool_factor == 3
    assert settings.wishes == "ingen svampe"


async def test_max_stores_and_favorite_stores_are_saved(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    result = await open_options(hass, setup)
    shop = next(v for k, v in result["data_schema"].schema.items() if str(k) == "shop")
    fields = {str(k): k for k in shop.schema.schema}
    assert {"max_stores", "favorite_stores"} <= set(fields)
    # Kæderne fra seneste menu og de almindelige kan vælges (andre kan skrives)
    selector = shop.schema.schema[fields["favorite_stores"]]
    assert selector.config["custom_value"] is True
    assert "Netto" in [o["value"] if isinstance(o, dict) else o for o in selector.config["options"]]

    result = await submit(
        hass,
        result["flow_id"],
        shop={"max_stores": "2", "favorite_stores": [" Netto ", "Lidl", "netto"]},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    settings = setup.runtime_data.settings
    assert settings.max_stores == 2
    assert settings.favorite_stores == ("Netto", "Lidl")
    prefs = setup.runtime_data.preferences()
    assert prefs["max_stores"] == 2 and prefs["favorite_stores"] == ["Netto", "Lidl"]


async def test_no_limit_is_the_default(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    assert setup.runtime_data.settings.max_stores == 0
    assert setup.runtime_data.settings.favorite_stores == ()


async def test_more_than_two_favorites_is_refused(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    result = await open_options(hass, setup)
    result = await submit(
        hass,
        result["flow_id"],
        shop={"max_stores": "0", "favorite_stores": ["Netto", "Lidl", "Rema 1000"]},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "too_many_favorites"}
    shop = next(v for k, v in result["data_schema"].schema.items() if str(k) == "shop")
    defaults = {
        str(k): k.default() for k in shop.schema.schema if callable(getattr(k, "default", None))
    }
    assert defaults["favorite_stores"] == ["Netto", "Lidl", "Rema 1000"]  # intet er mistet


async def test_limit_below_the_favorites_is_refused(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    result = await open_options(hass, setup)
    result = await submit(
        hass,
        result["flow_id"],
        shop={"max_stores": "1", "favorite_stores": ["Netto", "Lidl"]},
    )
    assert result["errors"] == {"base": "max_below_favorites"}


async def test_options_menu_stores_and_schedule(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    result = await open_options(hass, setup)
    result = await submit(
        hass,
        result["flow_id"],
        menu={"dinners": 5, "max_minutes": 30},
        rules={"repeat_weeks": 2, "dislike_block_weeks": 8, "dislike_forever": True},
        shop={
            "town": "Odense",
            "radius_km": 12,
            "include_online": True,
            "use_app_price": False,
            "pool_factor": "1",
        },
        schedule={"auto_generate": True, "auto_weekday": "2", "auto_hour": 18},
    )
    await hass.async_block_till_done()

    settings = setup.runtime_data.settings
    assert settings.dinners == 5
    assert settings.max_minutes == 30
    assert settings.radius_km == 12.0
    assert settings.include_online is True
    assert settings.use_app_price is False
    assert settings.pool_factor == 1
    assert settings.rules.repeat_weeks == 2
    assert settings.rules.dislike_block_weeks is None  # aldrig igen
    assert setup.runtime_data.location.near == "Odense"
    assert (setup.options["auto_weekday"], setup.options["auto_hour"]) == (2, 18)


async def test_page_keeps_what_was_typed_when_something_is_wrong(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    result = await open_options(hass, setup)
    result = await submit(
        hass,
        result["flow_id"],
        food={"diets": ["vegan"], "spice": "hot"},
        change={"new_name": "Emil", "new_age": 5},
    )
    assert result["errors"] == {"base": "name_exists"}
    food = next(v for k, v in result["data_schema"].schema.items() if str(k) == "food")
    defaults = {
        str(k): k.default() for k in food.schema.schema if callable(getattr(k, "default", None))
    }
    assert defaults["diets"] == ["vegan"] and defaults["spice"] == "hot"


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


async def test_new_child_without_chosen_kind_is_a_child(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    result = await open_options(hass, setup)
    result = await submit(hass, result["flow_id"], change={"new_name": "Ida", "new_age": 6})
    await hass.async_block_till_done()
    persons = {p["name"]: p for p in setup.options["persons"]}
    assert "kind" not in persons["Ida"]
    summary = {h["name"]: h for h in setup.runtime_data.household_summary()}
    assert summary["Ida"]["adult"] is False


async def test_settings_labels_follow_the_language(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    hass.config.language = "da"
    result = await open_options(hass, setup)
    assert "Emil (barn, 7 år)" in result["description_placeholders"]["persons"]


async def test_options_choose_several_phones_for_messages(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    async_mock_service(hass, "notify", "mobile_app_simon")
    async_mock_service(hass, "notify", "mobile_app_simone")
    result = await open_options(hass, setup)
    result = await submit(
        hass,
        result["flow_id"],
        schedule={
            "auto_generate": False,
            "auto_weekday": "6",
            "auto_hour": 9,
            "notify_target": ["notify.mobile_app_simon", "notify.mobile_app_simone"],
        },
    )
    await hass.async_block_till_done()
    assert setup.options["notify_target"] == [
        "notify.mobile_app_simon",
        "notify.mobile_app_simone",
    ]


async def test_a_person_whose_name_is_a_number(hass: HomeAssistant) -> None:
    """Et script kan give en enhed et tal som navn. Det må ikke stoppe opsætningen."""
    hass.states.async_set("person.a", "home", {"friendly_name": 2})
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.FORM


async def test_real_birthday(hass, setup):
    from custom_components.menumate.engine.models import Person

    flow = await open_options(hass, setup)
    person = setup.options["persons"][0]
    await submit(
        hass,
        flow["flow_id"],
        change={"birthday_person": person["id"], "birthday_date": "2008-02-29"},
    )
    await hass.async_block_till_done()
    saved = Person.from_dict(setup.options["persons"][0])
    assert saved.age_on(date(2026, 2, 27)) == 17
    assert saved.age_on(date(2026, 2, 28)) == 18
    assert saved.age_on(date(2028, 2, 28)) == 19
