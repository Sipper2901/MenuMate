"""0.47.0: kopierede beskeder, samspil med de andre Mate-apps."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.menumate import mates
from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine.ai_output import Dish
from custom_components.menumate.engine.planner import PlannedDinner
from custom_components.menumate.engine.purchases import Bought

from ..fakes import dish_json


async def test_en_kopieret_besked_bliver_til_flere_varer(hass, setup) -> None:
    manager = setup.runtime_data
    text = "Hej skat, husk:\n- mælk\n- 2 æg\nNetto:\nbrød"
    with patch.object(manager, "auto_candidates", return_value=["Lidl"]):
        await hass.services.async_call(DOMAIN, "add_shopping_item", {"item": text}, blocking=True)
    assert manager.manual_items == ["mælk", "2 æg", "brød"]
    assert list(manager.manual_stores.values()) == ["Netto"]


async def test_ogsaa_fra_to_do_listen_og_til_lageret(hass, setup) -> None:
    manager = setup.runtime_data
    todo = er.async_get(hass).async_get_entity_id("todo", DOMAIN, f"{setup.entry_id}_shopping")
    await hass.services.async_call(
        "todo", "add_item", {"entity_id": todo, "item": "ost, 10 æg og brød"}, blocking=True
    )
    assert manager.manual_items == ["ost", "10 æg", "brød"]
    await manager.async_add_pantry_text("Vi har:\n• 2 kg kartofler\n• 6 æg\nKnus")
    assert {i.name for i in manager.pantry.items} == {"kartofler", "æg"}


async def test_uden_de_andre_apps(hass, setup) -> None:
    manager = setup.runtime_data
    helpers = manager.helpers_state()
    assert not helpers["fixmate"] and not helpers["wattmate"]
    assert await manager.read_picture("media-source://media_source/local/x.jpg") is None
    assert await manager.async_cheap_oven(dt_util.now().date()) == {}


async def test_en_anden_app_saetter_paa_listen(hass, setup) -> None:
    manager = setup.runtime_data
    assert mates.has(hass, "menumate", "shop")
    assert await mates.call(hass, "menumate", "shop", "PrintMate", "Filament: PLA, sort og blå")
    assert manager.manual_items == ["Filament: PLA, sort og blå"]
    await hass.config_entries.async_unload(setup.entry_id)
    assert not mates.has(hass, "menumate", "shop")


async def test_kvittering_til_fixmate(hass, setup) -> None:
    manager, got = setup.runtime_data, []
    receipt = manager.ledger.add_receipt(dt_util.now().date(), 899, "Netto", "")
    receipt.lines = [Bought(text="STØVSUGER X", price=899.0, name="støvsuger")]
    with pytest.raises(ServiceValidationError):
        await manager.async_save_to_fixmate(receipt.id, 0)
    mates.join(
        hass, "fixmate", "FixMate", "/fixmate", thing=lambda d, f: got.append((d, f)) or {"id": "1"}
    )
    await manager.keep_picture(receipt.id, b"jpg")
    await hass.services.async_call(
        DOMAIN, "save_to_fixmate", {"id": receipt.id, "line": 0}, blocking=True
    )
    (data, picture), *_ = got
    assert data["name"] == "støvsuger" and data["price"] == 899 and picture == b"jpg"
    assert data["shop"] == "Netto" and data["bought"] == dt_util.now().date().isoformat()
    assert manager.helpers_state()["fixmate"]


async def test_billig_ovn(hass, setup, freezer) -> None:
    manager = setup.runtime_data
    now = dt_util.now().replace(hour=9, minute=0, second=0, microsecond=0)
    freezer.move_to(now)
    dish = Dish.from_dict({**dish_json("Pulled pork", 300)})
    manager.dinners = [PlannedDinner(now.date(), dish)]
    manager._set_options(dinner_time="18:00")
    price = {"value": 1.0}

    def best(data):
        early = data["after"].astimezone(now.tzinfo).hour < 13
        return {"start": data["after"], "cost": price["value"] if early else 4.0, "now": 4.0}

    mates.join(hass, "wattmate", "WattMate", "/wattmate", best=best)
    found = await manager.async_cheap_oven(now.date())
    assert found == {"start": "11:30", "end": "16:30", "saved": 3.0}
    price["value"] = 3.9  # for lille en forskel til at være besværet værd
    assert await manager.async_cheap_oven(now.date()) == {}
    row = mates.ask(hass, "today")["menumate"][0]
    assert row["text"] == "Pulled pork" and "13:00" in row["note"]


async def test_gaester_med_et_tryk(hass, setup) -> None:
    manager = setup.runtime_data
    with patch.object(manager, "async_plan_party", return_value={}) as plan:
        await hass.services.async_call(DOMAIN, "guests_tonight", {}, blocking=True)
        assert plan.call_args.kwargs["adults"] == 2
        manager.last_guests = (4, 1)
        button = er.async_get(hass).async_get_entity_id(
            "button", DOMAIN, f"{setup.entry_id}_guests_tonight"
        )
        await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
        assert plan.call_args.kwargs["adults"] == 4
        assert plan.call_args.args[0] == dt_util.now().date()
        assert not plan.call_args.kwargs["keep_dish"]  # der er ingen ret i dag
