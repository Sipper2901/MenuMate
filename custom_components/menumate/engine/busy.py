"""Travle dage: aftaler i kalenderen omkring spisetid giver en hurtig ret den dag."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import date, datetime, timedelta
from typing import Any

Window = Callable[[date], tuple[datetime, datetime]]


def _when(value: Any) -> datetime | None:
    """Et tidspunkt fra kalenderen. Heldagsaftaler (kun en dato) giver None."""
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str) or ("T" not in value and " " not in value.strip()):
        return None
    try:
        return datetime.fromisoformat(value.strip())
    except ValueError:
        return None


def busy_days(response: Mapping[str, Any], window: Window) -> dict[str, str]:
    """Dage (ISO-dato -> aftalens navn), hvor en aftale ligger i ``window`` for dagen.

    ``response`` er svaret fra ``calendar.get_events``: {kalender: {"events": [...]}}.
    Heldagsaftaler tæller ikke: en fødselsdag gør ikke aftenen travl.
    """
    found: dict[str, str] = {}
    for calendar in response.values():
        if not isinstance(calendar, Mapping):
            continue
        events = calendar.get("events") or []
        for event in events:
            start, end = _when(event.get("start")), _when(event.get("end"))
            if start is None:
                continue
            if end is None or end < start:
                end = start
            if start.tzinfo is None:
                tz = window(start.date())[0].tzinfo
                start, end = start.replace(tzinfo=tz), end.replace(tzinfo=tz)
            day = start.date()
            while day <= end.date():
                low, high = window(day)
                if start < high and end > low:
                    key = day.isoformat()
                    name = str(event.get("summary") or "").strip() or "-"
                    if key not in found:
                        found[key] = name
                day += timedelta(days=1)
    return dict(sorted(found.items()))
