"""0.39.1: et opslag, der fejler, må ikke ligne en tom liste, og fejl må ikke ændre halvt."""

from __future__ import annotations

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .test_v0150 import _do, menu  # noqa: F401
from .test_write_to_list import REGULAR, _items, _settle, _turn_on, regular  # noqa: F401


async def test_a_failed_read_keeps_your_own_items(hass, setup, regular) -> None:  # noqa: F811
    manager = await _turn_on(hass, setup)
    assert [t for _, t in manager.external_items] == ["Toiletpapir"]
    read, count = manager._read_external, 0

    async def flaky(entity):
        nonlocal count
        count += 1
        return None if count == 2 else await read(entity)  # lige efter, at varen er skrevet

    manager._read_external = flaky
    manager.add_manual("batterier", "REMA 1000")
    await manager.async_refresh_external()
    assert count == 2
    assert [t for _, t in manager.external_items] == ["Toiletpapir"]
    manager._read_external = read
    manager.schedule_sync(force=True)
    await _settle(hass, manager)
    texts = [i["summary"] for i in await _items(hass)]
    assert "Toiletpapir" in texts
    assert sum("batterier" in t for t in texts) == 1


async def test_clearing_stops_when_the_list_cannot_be_read(hass, setup, regular) -> None:  # noqa: F811
    manager = await _turn_on(hass, setup)

    async def down(_entity):
        return None

    manager._read_external = down
    with pytest.raises(ServiceValidationError):
        await manager.async_clear_shopping()
    assert [t for _, t in manager.external_items] == ["Toiletpapir"]


async def test_a_cooked_day_does_not_turn_off_the_weekday(hass, menu) -> None:  # noqa: F811
    manager = menu.runtime_data
    day = next(d.day for d in manager.dinners if d.day >= dt_util.now().date())
    await _do(hass, "mark_cooked", date=day.isoformat())
    before = manager.weekdays
    with pytest.raises(ServiceValidationError):
        await _do(hass, "eat_out", date=day.isoformat(), every_week=True)
    assert manager.weekdays == before


async def test_a_busy_chef_is_not_a_failure(hass, setup) -> None:
    manager = setup.runtime_data
    async with manager._lock:
        manager.generating = True
        assert not await manager.async_auto_menu(dt_util.now().date())
        manager.generating = False
    assert manager.retry["tries"] == 0 and manager.last_error is None
    await manager.async_drop_retry()
