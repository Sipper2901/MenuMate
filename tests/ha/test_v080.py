"""Version 0.8.0 i Home Assistant: byt retterne på to dage, og kokkens skiftende tekster."""

import asyncio
from datetime import timedelta

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.menumate.const import DOMAIN

from .test_new_features import dinners, make_menu


async def call(hass: HomeAssistant, service: str, data: dict | None = None) -> None:
    await hass.services.async_call(DOMAIN, service, data or {}, blocking=True)
    await hass.async_block_till_done()


async def test_swap_two_days(hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    before = dinners(hass, setup)
    a, c = before[0], before[2]
    shopping = [(i.name, i.amount) for i in manager.shopping.items]
    calls = len(ai_calls)

    await call(hass, "swap_dishes", {"date": a["date"], "other_date": c["date"]})

    after = dinners(hass, setup)
    assert len(ai_calls) == calls  # AI'en bruges ikke
    assert after[0]["dish"] == c["dish"] and after[2]["dish"] == a["dish"]
    assert after[0]["date"] == a["date"] and after[1] == before[1]
    # Samme retter og samme mængder: listen er den samme
    assert [(i.name, i.amount) for i in manager.shopping.items] == shopping
    # Historikken følger retten til den nye dag
    served = {e.dish: e.served_on.isoformat() for e in manager.history.entries}
    assert served[a["dish"]] == c["date"] and served[c["dish"]] == a["date"]

    # Og tilbage igen; samme dag to gange gør ingenting
    await call(hass, "swap_dishes", {"date": c["date"], "other_date": a["date"]})
    await call(hass, "swap_dishes", {"date": a["date"], "other_date": a["date"]})
    assert [d["dish"] for d in dinners(hass, setup)] == [d["dish"] for d in before]


async def test_guests_stay_on_the_day(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await make_menu(hass)
    first, second = dinners(hass, setup)[:2]
    await call(hass, "set_day_guests", {"date": first["date"], "extra_adults": 3})
    await call(hass, "swap_dishes", {"date": first["date"], "other_date": second["date"]})
    after = dinners(hass, setup)
    assert after[0]["dish"] == second["dish"] and after[0]["extra_adults"] == 3
    assert after[1]["dish"] == first["dish"] and after[1]["extra_adults"] == 0
    # Gæsterne spiser nu den anden ret, så den er der regnet mere til
    assert after[0]["portions"] > after[1]["portions"]


async def test_leftovers_follow_the_cooking_day(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    first, _, third = dinners(hass, setup)[:3]
    await call(hass, "set_leftovers", {"date": first["date"]})
    await call(hass, "swap_dishes", {"date": first["date"], "other_date": third["date"]})
    after = dinners(hass, setup)
    # Der laves stadig dobbelt den første dag, nu bare af den anden ret
    assert after[0]["dish"] == third["dish"] and after[0]["leftovers_for"] == after[1]["date"]
    assert after[1]["dish"] == third["dish"] and after[1]["leftovers_from"] == first["date"]
    assert after[2]["dish"] == first["dish"] and after[2]["leftovers_from"] is None


async def test_what_cannot_be_moved(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await make_menu(hass)
    days = [d["date"] for d in dinners(hass, setup)]
    with pytest.raises(ServiceValidationError, match="ingen ret"):
        await call(hass, "swap_dishes", {"date": days[0], "other_date": "2030-01-01"})
    await call(hass, "set_leftovers", {"date": days[0]})
    with pytest.raises(ServiceValidationError, match="restedag"):
        await call(hass, "swap_dishes", {"date": days[2], "other_date": days[1]})
    await call(hass, "mark_cooked", {"date": days[2]})
    with pytest.raises(ServiceValidationError, match="lavet"):
        await call(hass, "swap_dishes", {"date": days[2], "other_date": days[0]})


async def test_more_guests_after_shopping_only_buys_the_rest(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    row = next(r for r in manager.rows() if r.item and "kartofler" in r.text)
    bought = row.item.amount
    await manager.async_set_done([row.key], True)  # købt: ligger nu på lageret
    first = dinners(hass, setup)[0]
    await call(hass, "set_day_guests", {"date": first["date"], "extra_adults": 4})
    item = next((i for i in manager.shopping.items if i.name == row.item.name), None)
    # Det, der allerede er købt, købes ikke igen; kun det, der mangler
    assert item is None or item.covered_by_pantry or item.amount < bought


async def test_the_chef_says_new_things_while_working(
    hass: HomeAssistant, setup: MockConfigEntry, monkeypatch: pytest.MonkeyPatch
) -> None:
    import custom_components.menumate.manager as manager_module

    monkeypatch.setattr(manager_module, "ROTATE_SECONDS", 0.01)
    manager = setup.runtime_data
    release = asyncio.Event()
    seen: list[str] = []

    async def work():
        manager._on_progress("ask", {"have": 2, "attempt": 1})
        for _ in range(20):
            await asyncio.sleep(0.02)
            seen.append(manager.progress)
        await release.wait()
        return None

    task = hass.async_create_task(manager._locked(work))
    await asyncio.sleep(0.5)
    release.set()
    await task
    fun = {p.split(" · ")[0] for p in seen}
    assert len(fun) > 3  # mange forskellige
    assert all(" · " in p for p in seen)  # den nyttige del er der hele tiden
    assert len({p.split(" · ", 1)[1] for p in seen}) == 1
    assert manager.progress is None and manager._rotator is None


async def test_dates_before_today_cannot_be_moved(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    old = manager.dinners[0]
    from dataclasses import replace

    manager.dinners[0] = replace(old, day=old.day - timedelta(days=7))
    with pytest.raises(ServiceValidationError, match="gået"):
        await manager.async_swap_days(manager.dinners[0].day, manager.dinners[1].day)


# --- tid pr. dag, bruges gerne og krydring ----------------------------------------


async def test_cooking_time_per_day(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    manager = setup.runtime_data
    await call(hass, "set_cooking_time", {"minutes": 25})
    assert manager.settings.max_minutes == 25 and manager.day_minutes == ()
    await call(hass, "set_cooking_time", {"minutes": 90, "days": ["sat", "sun"]})
    assert manager.day_minutes == ((5, 90), (6, 90))
    # Sat til det samme som standarden: så er den ikke længere en undtagelse
    await call(hass, "set_cooking_time", {"minutes": 25, "days": ["sun"]})
    assert manager.day_minutes == ((5, 90),)
    await call(hass, "set_cooking_time", {"minutes": 0, "days": ["sat"]})
    assert manager.day_minutes == ()
    with pytest.raises(ServiceValidationError):
        await call(hass, "set_cooking_time", {"minutes": 0})
    # Det kræver ikke en genstart, og kortet kan se det
    await call(hass, "set_cooking_time", {"minutes": 60, "days": ["fri"]})
    assert setup.runtime_data is manager
    assert manager.preferences()["day_minutes"] == {"4": 60}


async def test_favorites(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    manager = setup.runtime_data
    await call(hass, "add_favorite_item", {"name": "kylling, citron"})
    await call(hass, "add_favorite_item", {"name": "hvidløg", "always": True})
    assert manager.settings.favorites == ("kylling", "citron")
    assert manager.settings.always == ("hvidløg",)
    # Skift en til "altid"
    await call(hass, "add_favorite_item", {"name": "Kylling", "always": True})
    assert manager.settings.always == ("kylling", "hvidløg")
    with pytest.raises(ServiceValidationError):
        await call(hass, "add_favorite_item", {"name": "kylling", "always": True})
    await call(hass, "remove_favorite_item", {"name": "citron"})
    assert manager.settings.favorites == ()
    with pytest.raises(ServiceValidationError):
        await call(hass, "remove_favorite_item", {"name": "citron"})
    await call(hass, "add_avoid_item", {"name": "svampe"})
    with pytest.raises(ServiceValidationError, match="ikke vil have"):
        await call(hass, "add_favorite_item", {"name": "svampe"})


async def test_seasoning_is_separate_from_chili(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    manager = setup.runtime_data
    assert manager.settings.seasoning == "normal"
    await call(hass, "set_seasoning", {"level": "bold"})
    await call(hass, "set_spice", {"spice": "none"})
    assert manager.settings.seasoning == "bold" and manager.settings.spice == "none"
    assert manager.preferences()["seasoning"] == "bold"
