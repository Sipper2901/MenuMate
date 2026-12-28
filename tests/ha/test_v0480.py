"""0.48.0: aftensmaden sammen med PostMate."""

from __future__ import annotations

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
