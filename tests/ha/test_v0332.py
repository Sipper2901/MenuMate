"""0.33.2: der laves mad på alle de valgte dage, også juleaften og nytårsaften."""

from __future__ import annotations

from datetime import date

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine.planner import menu_days


@pytest.mark.parametrize("today", [date(2026, 12, 24), date(2026, 12, 31)])
async def test_no_day_is_skipped_unless_it_is_written(
    hass: HomeAssistant, options: dict, freezer, today: date
) -> None:
    freezer.move_to(f"{today} 09:00:00+01:00")
    del options["skip_dates"]  # feltet er aldrig gemt
    options |= {"dinners": 7, "menu_days": [str(d) for d in range(7)]}
    entry = MockConfigEntry(domain=DOMAIN, title="MenuMate", data={}, options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    settings = entry.runtime_data.settings
    assert settings.skip_dates == ()
    days = menu_days(today, settings.count, settings.weekdays)
    assert len(days) == 7 and days[0] == today

    # Skriver man selv datoen, springes den stadig over.
    hass.config_entries.async_update_entry(entry, options={**options, "skip_dates": "24.12, 31.12"})
    await hass.async_block_till_done()
    assert today in entry.runtime_data.settings.skip_dates
