"""0.48.0: aftensmaden sammen med PostMate."""

from __future__ import annotations

from datetime import timedelta

from custom_components.menumate import mates
from custom_components.menumate.const import DOMAIN


async def test_aftensmaden_kan_ses_og_aendres_udefra(hass, setup) -> None:
    manager = setup.runtime_data
    [today] = manager.mate_dinner()
    assert today["dish"] == "" and not today["can_change"] and today["people"]
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    rows = mates.ask(hass, "dinner")["menumate"]
    row = next(r for r in rows if r["can_change"])
    who = row["people"][0]
    assert row["cook"] == "" and not manager.cooks_on
    assert await mates.call(hass, DOMAIN, "set_dinner", {"day": row["day"], "cook": who})
    assert manager.cooks_on  # rollen er taget, så den er slået til
    assert next(r for r in manager.mate_dinner() if r["day"] == row["day"])["cook"] == who
    # En forkert dag eller person ændrer ingenting og vælter ingen
    assert await mates.call(hass, DOMAIN, "set_dinner", {"day": "x", "cook": who}) is None
    bad = {"day": row["day"], "cook": "Findes ikke"}
    assert await mates.call(hass, DOMAIN, "set_dinner", bad) is None


async def test_et_andet_forslag_udefra(hass, setup) -> None:
    manager = setup.runtime_data
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    row = next((r for r in manager.mate_dinner() if r["options"]), None)
    if row is None:  # puljen havde ingen, der passede. Så findes en ny ret i stedet
        row = next(r for r in manager.mate_dinner() if r["can_change"])
        assert await mates.call(hass, DOMAIN, "set_dinner", {"day": row["day"], "wish": "suppe"})
        return
    dish = row["options"][0]["dish"]
    assert await mates.call(hass, DOMAIN, "set_dinner", {"day": row["day"], "dish": dish})
    assert next(r for r in manager.mate_dinner() if r["day"] == row["day"])["dish"] == dish


async def test_maden_haster_ikke_mere_efter_spisetid(hass, setup, freezer) -> None:
    """I ✨-menuen stod aftensmaden som "nu" helt til midnat."""
    manager = setup.runtime_data
    await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    await manager.async_set_dinner_time("18:00")
    dinner = next(d for d in manager.dinners if not d.is_leftovers)
    start = manager.start_time(dinner)

    def level(when) -> str:
        freezer.move_to(when)
        return next(r for r in manager.mate_today() if r["id"] == "dinner")["level"]

    assert level(start - timedelta(minutes=5)) == "today"
    assert level(start + timedelta(minutes=5)) == "now"
    assert level(start + timedelta(minutes=dinner.dish.minutes + 90)) == "today"


async def test_uret_siges_paa_dansk(hass, setup) -> None:
    manager = setup.runtime_data
    assert await manager.async_say("sæt et ur på 1 minut") == "Uret går: 1 minut."
