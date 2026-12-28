"""Ugens menu som kalender: én heldagsbegivenhed pr. aftensmad."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import MenuMateConfigEntry
from .const import WEEKDAYS
from .engine.archive import ArchivedDinner
from .engine.planner import PlannedDinner
from .entity import MenuMateEntity
from .manager import MenuMateManager


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MenuMateConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([MenuCalendar(entry.runtime_data)])


def _event(manager: MenuMateManager, dinner: PlannedDinner) -> CalendarEvent:
    dish = dinner.dish
    if dinner.leftovers_from is not None:
        day = WEEKDAYS[manager.language][dinner.leftovers_from.weekday()]
        summary = manager.tr("leftovers_name", dish=dish.name)
        description = manager.tr("frozen_note" if dinner.frozen else "leftovers_note", day=day)
    else:
        summary = dish.name
        parts = [p for p in (dish.description, f"{dish.minutes} min") if p]
        if any(d.eats_from(dinner.day) for d in manager.dinners):
            parts.append(manager.tr("leftovers_cook_double"))
        attrs = manager.dinner_attributes(dinner)
        if attrs["ingredients"]:
            parts.append("\n".join(f"• {line}" for line in attrs["ingredients"]))
        if attrs["steps"]:
            parts.append("\n".join(f"{i}. {s}" for i, s in enumerate(attrs["steps"], 1)))
        description = "\n\n".join(parts)
    return CalendarEvent(
        start=dinner.day,
        end=dinner.day + timedelta(days=1),
        summary=summary,
        description=description or None,
        uid=f"menumate-{dinner.day.isoformat()}",
    )


def _archived_event(manager: MenuMateManager, item: ArchivedDinner) -> CalendarEvent:
    parts = [p for p in (item.description, f"{item.minutes} min" if item.minutes else "") if p]
    if item.ingredients:
        parts.append("\n".join(f"• {line}" for line in item.ingredients))
    if item.steps:
        parts.append("\n".join(f"{i}. {s}" for i, s in enumerate(item.steps, 1)))
    summary = item.dish
    if item.leftovers_from is not None:
        summary = manager.tr("leftovers_name", dish=item.dish)
    return CalendarEvent(
        start=item.day,
        end=item.day + timedelta(days=1),
        summary=summary,
        description="\n\n".join(parts) or None,
        uid=f"menumate-{item.day.isoformat()}",
    )


class MenuCalendar(MenuMateEntity, CalendarEntity):
    """Retterne på menuen som heldagsbegivenheder. Kun til at læse."""

    _attr_icon = "mdi:calendar-star"

    def __init__(self, manager: MenuMateManager) -> None:
        super().__init__(manager, "menu_calendar")

    @property
    def event(self) -> CalendarEvent | None:
        """Dagens ret, ellers den næste."""
        today = dt_util.now().date()
        upcoming = sorted((d for d in self.manager.dinners if d.day >= today), key=lambda d: d.day)
        return _event(self.manager, upcoming[0]) if upcoming else None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        def overlaps(day: date) -> bool:
            begins = dt_util.start_of_local_day(day)
            ends = dt_util.start_of_local_day(day + timedelta(days=1))
            return begins < end_date and ends > start_date

        events = [
            _event(self.manager, d)
            for d in sorted(self.manager.dinners, key=lambda d: d.day)
            if overlaps(d.day)
        ]
        # Tidligere uger fra historikken (de dage, ugens menu ikke selv har)
        current = {d.day for d in self.manager.dinners}
        oldest = dt_util.now().date() - timedelta(days=self.manager.history_days)
        for item in self.manager.archive.between(oldest, dt_util.now().date()):
            if item.day not in current and overlaps(item.day):
                events.append(_archived_event(self.manager, item))
        return sorted(events, key=lambda e: e.start)
