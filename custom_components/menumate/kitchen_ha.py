"""Køkkenmaskiner, faste dage, det til hver uge, ugens tema og «Hvorfor denne ret?».

``MenuMateManager`` arver fra klassen her. Motoren ligger i ``engine/kitchen.py`` og
``engine/themes.py``."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import ServiceValidationError

from .const import (
    CONF_FIXED_DAYS,
    CONF_FIXED_DAYS_ON,
    CONF_KITCHEN,
    CONF_WEEKLY,
)
from .engine.kitchen import machines_for, parse_kitchen
from .engine.planner import PlannedDinner
from .engine.themes import MAX_THEME, MAX_WEEKLY, clean_themes, clean_weekly

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object


class KitchenMixin(_Base):
    def setup_kitchen(self) -> None:
        self.next_theme = ""  # tema til den næste menu; ryddes, når den er lavet
        self.why: dict[str, list[str]] = {}  # retnavn -> hvorfor den kom på menuen

    # --- køkkenmaskiner --------------------------------------------------------------

    @property
    def kitchen(self) -> tuple[str, ...]:
        return parse_kitchen(self.options.get(CONF_KITCHEN), self.language)

    async def async_add_kitchen(self, name: str) -> None:
        items = parse_kitchen(name)
        if not items:
            raise ServiceValidationError(self.tr("item_needs_name"))
        known = {m.casefold() for m in self.kitchen}
        new = [i for i in items if i.casefold() not in known]
        if not new:
            raise ServiceValidationError(self.tr("kitchen_exists", name=name))
        self._set_options(**{CONF_KITCHEN: list(parse_kitchen([*self.kitchen, *new]))})
        self.notify()

    async def async_remove_kitchen(self, name: str) -> None:
        kept = [m for m in self.kitchen if m.casefold() != name.strip().casefold()]
        if len(kept) == len(self.kitchen):
            raise ServiceValidationError(self.tr("kitchen_missing", name=name))
        self._set_options(**{CONF_KITCHEN: kept})
        self.notify()

    # --- faste dage og hver uge -------------------------------------------------

    @property
    def fixed_days_on(self) -> bool:
        return bool(self.options.get(CONF_FIXED_DAYS_ON, False))

    @property
    def fixed_days(self) -> dict[int, str]:
        """Det, der er skrevet, også når det er slået fra."""
        return clean_themes(self.options.get(CONF_FIXED_DAYS))

    async def async_set_fixed_days(
        self, *, enabled: bool | None = None, days: list[int] | None = None, text: str | None = None
    ) -> None:
        """Slå faste dage til eller fra, eller skriv, hvad en ugedag skal være (tom = frit)."""
        changes: dict[str, Any] = {}
        if enabled is not None:
            changes[CONF_FIXED_DAYS_ON] = enabled
        if days and text is not None:
            themes: dict[Any, str] = dict(self.fixed_days)
            themes.update(dict.fromkeys(days, text))
            clean = clean_themes(themes)
            changes[CONF_FIXED_DAYS] = {str(d): t for d, t in clean.items()}
        self._set_options(**changes)
        self.notify()

    @property
    def weekly(self) -> dict[str, int]:
        """Det, I gerne vil have på hver menu: {"fisk": 1, "kylling": 2}."""
        return clean_weekly(self.options.get(CONF_WEEKLY))

    async def async_set_weekly(self, name: str, times: int = 1) -> None:
        """Mindst så mange retter med det på hver ny menu. 0 = fjern det igen."""
        clean = " ".join(name.split()).strip(" .")
        if not clean:
            raise ServiceValidationError(self.tr("item_needs_name"))
        key = clean.casefold()
        current = self.weekly
        old = next((k for k in current if k.casefold() == key), None)
        if old is None and times <= 0:
            raise ServiceValidationError(self.tr("weekly_missing", name=clean))
        if old is None and len(current) >= MAX_WEEKLY:
            raise ServiceValidationError(self.tr("weekly_full", n=MAX_WEEKLY))
        current[old or clean] = times
        self._set_options(**{CONF_WEEKLY: clean_weekly(current)})
        self.notify()

    def kitchen_settings(self) -> dict[str, Any]:
        """Til ``PlanSettings``."""
        return {
            "kitchen": self.kitchen,
            "themes": tuple(self.fixed_days.items()) if self.fixed_days_on else (),
            "weekly": tuple(self.weekly.items()),
        }

    # --- tema til næste menu -----------------------------------------------------------

    async def async_set_theme(self, theme: str) -> None:
        self.next_theme = " ".join(theme.split())[:MAX_THEME]
        await self.async_save()
        self.notify()

    def kitchen_state(self) -> dict[str, Any]:
        """Til kortet."""
        return {
            "kitchen": list(self.kitchen),
            "fixed_days_on": self.fixed_days_on,
            "fixed_days": {str(d): t for d, t in self.fixed_days.items()},
            "weekly": [{"name": k, "times": v} for k, v in self.weekly.items()],
            "next_theme": self.next_theme,
        }

    def why_state(self, dinner: PlannedDinner) -> dict[str, Any]:
        if dinner.is_leftovers:
            return {"why": [], "machines": []}
        return {
            "why": self.why.get(dinner.dish.name, []),
            "machines": machines_for(dinner.dish, self.kitchen),
        }
