"""0.59.0: brug det op-uge og gæstekort."""

from __future__ import annotations

from datetime import timedelta

import pytest
import voluptuous as vol
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine.ai_output import Dish, Ingredient
from custom_components.menumate.engine.pantry import Pantry, PantryItem
from custom_components.menumate.engine.useup import choose_home

from .test_v0460 import MENU, bar, do, kitchen, menu_state, new_menu, prompts  # noqa: F401


def _ret(name: str, *items: str) -> Dish:
    return Dish(name, 30, "", tuple(Ingredient(i, 400, "g") for i in items), ("Steg",))


def test_retterne_der_bruger_mest_op_bliver_valgt():
    dishes = [
        _ret("Bøf", "oksefilet", "asparges", "trøffel"),
        _ret("Suppe", "gulerødder", "porrer"),
        _ret("Gryde", "gulerødder", "porrer", "hakket oksekød"),
        _ret("Fad", "kartofler", "laks"),
    ]
    stock = Pantry([PantryItem(n, 500, "g") for n in ("gulerødder", "porrer", "kartofler")])
    assert [d.name for d in choose_home(dishes, 1, stock, 4)] == ["Suppe"]
    # Suppen har brugt gulerødder og porrer, så gryden sparer ikke noget. Det gør fadet.
    assert [d.name for d in choose_home(dishes, 2, stock, 4)] == ["Suppe", "Fad"]
    assert len(choose_home(dishes, 9, stock, 4)) == 4
    assert stock.items[0].amount == 500


async def test_brug_det_op(hass, kitchen, prompts):  # noqa: F811
    manager = kitchen.runtime_data
    start = dt_util.now().date().isoformat()
    manager.pantry = Pantry()
    with pytest.raises(ServiceValidationError, match="lageret"):
        await do(hass, "generate_plan", dinners=2, start_date=start, use_up=True)
    assert not manager.dinners and not prompts
    manager.pantry = Pantry(
        [
            PantryItem("kidneybønner", 2, "kg", use_first=False),
            PantryItem("hakkede tomater", 2, "kg"),
            PantryItem("laks", 2, "kg", frozen=True, use_first=False),
            PantryItem("broccoli", 2, "kg"),
        ]
    )
    await do(hass, "generate_plan", dinners=2, start_date=start, use_up=True)
    assert "det, vi har hjemme" in prompts[0] and "kidneybønner" in prompts[0]
    assert "laks" in prompts[0]
    assert {d.dish.name for d in manager.dinners} == {"Laks i fad", "Chili sin carne"}
    assert not manager.shopping.to_buy
    assert "bruger 4 af de 4" in manager.notes[0] and "ikke købes noget" in manager.notes[0]
    assert manager.spares  # de andre kan stadig vælges
    assert not manager.pantry.items[0].use_first  # lageret er ikke rettet
    before = len(prompts)
    await do(hass, "generate_plan", dinners=2, start_date=start)
    assert "Hele menuen skal laves" not in "".join(prompts[before:])


async def _kort(hass, **data) -> str:
    return (await do(hass, "save_guest", answer=True, **data))["id"]


async def test_gaestekort(hass, kitchen, prompts, bar):  # noqa: F811
    manager = await new_menu(hass, kitchen)
    mormor = await _kort(hass, name="  Mormor ", allergies="fisk", avoid="squash, svampe")
    holm = await _kort(hass, name="Familien Holm", adults=2, children=1, note="Tidligt hjem")
    state = menu_state(hass, kitchen)["guest_cards"]
    assert [c["name"] for c in state] == ["Familien Holm", "Mormor"]
    assert state[1]["allergies"] == ["fisk"] and state[1]["avoid"] == ["squash", "svampe"]
    for bad in ({"name": "mormor"}, {"name": " "}, {"id": "x"}, {"id": holm, "name": "Mormor"},
                {"id": holm, "adults": 0, "children": 0}):  # fmt: skip
        with pytest.raises(ServiceValidationError):
            await do(hass, "save_guest", **bad)
    with pytest.raises(vol.Invalid):
        await do(hass, "save_guest", name="Mange", adults=99)
    await do(hass, "save_guest", id=mormor, note="Kaffe")
    assert manager.cards(["MORMOR"])[0]["allergies"] == ["fish"]  # resten er urørt

    today = manager.dinners[0].day
    key = today.isoformat()
    prompts.clear()
    party = await do(hass, "plan_party", answer=True, date=key, guests=["Mormor", holm])
    assert (party["adults"], party["children"]) == (3, 1)
    assert party["who"] == ["Mormor", "Familien Holm"] and party["allergies"] == ["fisk"]
    text = "".join(prompts)
    assert "fisk" in text and "squash" in text
    assert "Mormor" not in text and "Holm" not in text  # navnene bliver hjemme
    dish = party["dish"]
    card = next(c for c in menu_state(hass, kitchen)["guest_cards"] if c["id"] == mormor)
    assert card["visits"] == [{"date": key, "dishes": [dish, *party["sides"]]}]

    # Næste gang får de noget andet, og beholder man retten, siges det til
    later = manager.dinners[2].day.isoformat()
    second = await do(hass, "plan_party", answer=True, date=later, guests="Mormor")
    assert second["dish"] != dish and set(second["sides"]).isdisjoint(party["sides"])
    assert len(menu_state(hass, kitchen)["guest_cards"][1]["visits"]) == 1  # ikke kommet endnu
    await do(hass, "cancel_party", date=later)
    assert [v["date"] for v in manager.cards([mormor])[0]["visits"]] == [key]
    manager.dinners[1] = manager.dinners[1].__class__(
        manager.dinners[1].day, manager.dinners[0].dish
    )
    third = await do(
        hass, "plan_party", answer=True, date=manager.dinners[1].day.isoformat(),
        guests="Mormor", keep_dish=True, dessert=False,
    )  # fmt: skip
    assert any("Mormor fik" in n for n in third["notes"])

    # Kortet er der efter en genstart, og en sletning kan fortrydes
    with pytest.raises(ServiceValidationError):
        await do(hass, "plan_party", date=later, guests="Ukendt")
    gone = await do(hass, "remove_guest", answer=True, id=mormor)
    assert [c["id"] for c in manager.guest_cards] == [holm]
    assert menu_state(hass, kitchen)["parties"][key]["who"] == ["Familien Holm"]
    assert await manager.async_undo(gone["undo"])
    assert len(manager.guest_cards) == 2
    assert await hass.config_entries.async_reload(kitchen.entry_id)
    await hass.async_block_till_done()
    again = kitchen.runtime_data
    assert again is not manager and again.guest_cards == manager.guest_cards


async def test_besoeget_bliver_husket_naar_dagen_er_gaaet(hass, kitchen, freezer):  # noqa: F811
    manager = await new_menu(hass, kitchen)
    guest = await _kort(hass, name="Bo")
    day = manager.dinners[1].day
    await do(hass, "plan_party", date=day.isoformat(), guests=guest, dessert=False)
    dish = next(d.dish.name for d in manager.dinners if d.day == day)
    freezer.move_to(dt_util.now() + timedelta(days=9))
    await new_menu(hass, kitchen)
    assert not manager.parties
    assert manager.cards([guest])[0]["visits"] == [{"date": day.isoformat(), "dishes": [dish]}]
    manager.load_guests({"guest_cards": [None, {"id": 1}, {"id": "a", "name": "A", "visits": [3]}]})
    assert manager.guest_cards == []
    assert DOMAIN and MENU
