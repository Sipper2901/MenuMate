"""Hvad er der sket med madplanen og indkøbslisten siden sidst? Som korte linjer til en besked."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from typing import Any

from .i18n import msg

MAX_ITEMS = 8
WEEKDAYS = {
    "da": ("man", "tir", "ons", "tor", "fre", "lør", "søn"),
    "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
}


def _day(iso: str, language: str) -> str:
    day = date.fromisoformat(iso)
    return f"{WEEKDAYS.get(language, WEEKDAYS['da'])[day.weekday()]} {day.day}/{day.month}"


def _short(items: list[str], language: str) -> str:
    text = ", ".join(items[:MAX_ITEMS])
    if len(items) > MAX_ITEMS:
        text += " " + msg(language, "change_more", n=len(items) - MAX_ITEMS)
    return text


def menu_lines(menu: Mapping[str, str], today: date, language: str) -> list[str]:
    return [
        f"{_day(day, language)}: {dish}"
        for day, dish in sorted(menu.items())
        if day >= today.isoformat()
    ]


def changes(
    old: Mapping[str, Any], new: Mapping[str, Any], today: date, language: str = "da"
) -> list[str]:
    """Linjer om det nye. Tom, når intet er ændret (afkrydsning er ikke en ændring)."""
    lines: list[str] = []
    start = today.isoformat()
    before = {k: v for k, v in (old.get("menu") or {}).items() if k >= start}
    after = {k: v for k, v in (new.get("menu") or {}).items() if k >= start}
    changed = {k: v for k, v in after.items() if before.get(k) != v}
    if changed:
        whole = len(changed) == len(after) and len(after) > 1
        lines.append(msg(language, "change_new_menu" if whole else "change_menu"))
        lines += [f"• {x}" for x in menu_lines(changed, today, language)]
    gone = [k for k in before if k not in after]
    if gone and not changed:
        days = ", ".join(_day(k, language) for k in sorted(gone))
        lines.append(msg(language, "change_day_off", days=days))
    had, has = old.get("list") or {}, new.get("list") or {}
    if had == has:
        return lines
    if changed and len(changed) == len(after) and len(after) > 1:
        lines.append(msg(language, "change_list_new", n=len(has)))
        return lines
    added = [v for k, v in has.items() if k not in had]
    edited = [v for k, v in has.items() if k in had and had[k] != v]
    removed = [v for k, v in had.items() if k not in has]
    for key, items in (
        ("change_added", added),
        ("change_edited", edited),
        ("change_removed", removed),
    ):
        if items:
            lines.append(msg(language, key, items=_short(items, language)))
    return lines


def overview(new: Mapping[str, Any], today: date, language: str = "da") -> list[str]:
    """Når der ikke er noget nyt, men man alligevel vil sende: madplanen og antal varer."""
    lines = menu_lines(new.get("menu") or {}, today, language)
    return [*lines, msg(language, "change_list_new", n=len(new.get("list") or {}))]
