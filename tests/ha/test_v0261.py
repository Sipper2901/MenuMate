"""0.26.1 i Home Assistant: søndagens ret, dage der er spist, og fejl, der ikke må koste noget."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from ..fakes import FakeProvider
from .test_v0150 import _attrs, _do, menu  # noqa: F401


def _today():
    return dt_util.now().date()


async def _generate_from(hass, manager, start) -> None:
    await manager.async_generate(start=start)
    await hass.async_block_till_done()


async def test_tonights_dish_stays_until_it_is_eaten(hass, setup) -> None:
    manager, today = setup.runtime_data, _today()
    await _generate_from(hass, manager, today)
    tonight = next(d for d in manager.dinners if d.day == today).dish
    manager.pantry.add(await _stock(tonight))
    # Den nye menu begynder først i morgen, ligesom når den laves søndag og starter mandag.
    await _generate_from(hass, manager, today + timedelta(days=1))
    assert manager.dinners[0].day == today and manager.dinners[0].dish == tonight
    assert len(manager.dinners) >= 2
    # Aftensmaden købes ikke ind igen, heller ikke når listen regnes om.
    before = sorted(i.name for i in manager.shopping.items)
    await _do(hass, "recalculate_shopping_list")
    assert sorted(i.name for i in manager.shopping.items) == before
    # Dagen efter trækkes den fra lageret, og så forsvinder den fra menuen.
    tomorrow = today + timedelta(days=1)
    await manager.async_auto_consume(tomorrow)
    assert today.isoformat() in manager.cooked
    await manager.async_archive_past(tomorrow)
    assert manager.dinners[0].day == tomorrow
    assert manager.archive.get(today).dish == tonight.name


async def _stock(dish):
    from custom_components.menumate.engine.pantry import PantryItem

    item = dish.ingredients[0]
    return PantryItem(item.match_name, item.amount * 3, item.unit)


async def test_changing_tonights_dish_puts_it_on_the_list(hass, setup) -> None:
    manager, today = setup.runtime_data, _today()
    await _generate_from(hass, manager, today)
    await _generate_from(hass, manager, today + timedelta(days=1))
    assert manager.carried == {today.isoformat()}
    await _do(hass, "set_day_guests", date=today.isoformat(), extra_adults=4)
    assert manager.carried == set()


async def test_undo_eating_out_survives_a_failure(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    day = manager.dinners[0].day
    dish = manager.dinners[0].dish.name
    await manager.async_eat_out(day)
    with (
        patch.object(manager, "_refresh", side_effect=ServiceValidationError("optaget")),
        pytest.raises(ServiceValidationError),
    ):
        await manager.async_eat_out(day, False)
    assert day.isoformat() in manager.eating_out
    await manager.async_eat_out(day, False)
    assert manager.dinners[0].dish.name == dish


async def test_an_unexpected_error_is_told(hass, setup) -> None:
    manager = setup.runtime_data
    with (
        patch.object(FakeProvider, "list_groceries", side_effect=KeyError("id")),
        pytest.raises(ServiceValidationError),
    ):
        await manager.async_generate(automatic=True)
    assert "uventet" in _attrs(hass)["last_error"]
    assert not manager.generating


async def test_reload_stops_the_chef_and_keeps_the_old_menu(hass, menu) -> None:  # noqa: F811
    import asyncio

    manager = menu.runtime_data
    names = [d.dish.name for d in manager.dinners]
    gate = asyncio.Event()

    async def slow(_prompt, *_):
        await gate.wait()
        return "{}"

    with patch.object(manager, "ask_ai", slow):
        task = hass.async_create_task(manager.async_generate())
        while manager._work_task is None:
            await asyncio.sleep(0)
        assert await hass.config_entries.async_reload(menu.entry_id)
        with pytest.raises(ServiceValidationError):
            await task
    await hass.async_block_till_done()
    assert [d.dish.name for d in menu.runtime_data.dinners] == names
