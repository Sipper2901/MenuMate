"""Hvorfor kom retten på menuen? Skrives af koden ud fra det, der faktisk talte med.

AI'en bliver ikke spurgt: den ville bare finde på en god forklaring."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import date

from .ai_output import Dish
from .history import History, Verdict
from .i18n import msg
from .matcher import name_matches
from .pantry import Pantry, PantryItem

MAX_REASONS = 3
MAX_ITEMS = 3


def _uses(dish: Dish, items: Iterable[PantryItem]) -> list[PantryItem]:
    names = [i.match_name for i in dish.ingredients]
    return [x for x in items if any(name_matches(n, x.name) for n in names)][:MAX_ITEMS]


def reasons(
    dish: Dish,
    *,
    pantry: Pantry,
    history: History,
    today: date,
    on_offer: Iterable[str] = (),
    theme: str = "",
    quota: str = "",
    minutes: int | None = None,
    freezer_first: bool = False,
    language: str = "da",
) -> list[str]:
    """Højst tre korte grunde, de vigtigste først."""
    found: list[str] = []
    if theme:
        found.append(msg(language, "why_theme", theme=theme))
    if quota:
        found.append(msg(language, "why_weekly", text=quota))
    urgent = pantry.use_first(today, freezer=freezer_first)
    parts = []
    for item in _uses(dish, urgent):
        text = item.name
        if item.expires:
            text += f" ({msg(language, 'pantry_expires', date=f'{item.expires:%d.%m}')})"
        parts.append(text)
    if parts:
        found.append(msg(language, "why_pantry", items=", ".join(parts)))
    # Det, der er hjemme, skal ikke købes, så tilbuddet på det var ikke grunden.
    home = _uses(dish, pantry.items)
    offers = [n for n in dict.fromkeys(on_offer) if not any(name_matches(n, x.name) for x in home)][
        :MAX_ITEMS
    ]
    if offers:
        found.append(msg(language, "why_offer", items=", ".join(offers)))
    if dish.own:
        found.append(msg(language, "why_own"))
    entry = history.latest_for(dish.name)
    if entry is not None and entry.verdict is Verdict.HIT:
        found.append(msg(language, "why_hit"))
    if not freezer_first:
        frozen = _uses(dish, [i for i in pantry.items if i.frozen and i not in urgent])
        if frozen:
            found.append(msg(language, "why_freezer", items=", ".join(i.name for i in frozen)))
    if minutes is not None and dish.minutes <= minutes:
        found.append(msg(language, "why_quick", minutes=dish.minutes))
    return found[:MAX_REASONS] or [msg(language, "why_chef")]


def keyed(rows: Mapping[str, list[str]]) -> dict[str, list[str]]:
    """Fra lageret: kun tekstlister."""
    return {str(k): [str(x) for x in v] for k, v in rows.items() if isinstance(v, list)}
