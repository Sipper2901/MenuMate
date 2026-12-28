"""Koblingen til BarMate: en flaske fra jeres egen bar til maden.

``MenuMateManager`` arver fra klassen her. BarMate vælger flasken og holder styr på lageret. Her
huskes kun, hvilken flaske der blev valgt til hvilken dag, så alle i huset ser det samme, og så den
kan sættes tilbage igen."""

from __future__ import annotations

import asyncio
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

BARMATE = "barmate"
KEEP_DAYS = 60


class BarMateMixin(_Base):
    def setup_barmate(self) -> None:
        self.bottles: dict[str, dict[str, Any]] = {}  # dato -> {"name", "cl", "log", "dish"}
        self._bottle_lock = asyncio.Lock()

    def load_barmate(self, data: dict[str, Any]) -> None:
        self.bottles = {
            str(day): dict(row)
            for day, row in (data.get("bottles") or {}).items()
            if isinstance(row, dict) and row.get("name") and row.get("log")
        }

    def save_barmate(self) -> dict[str, Any]:
        oldest = (dt_util.now().date() - timedelta(days=KEEP_DAYS)).isoformat()
        self.bottles = {day: row for day, row in self.bottles.items() if day >= oldest}
        return {"bottles": self.bottles}

    async def _barmate(self, service: str, data: dict[str, Any]) -> dict[str, Any]:
        if not self.hass.services.has_service(BARMATE, service):
            raise ServiceValidationError(self.tr("barmate_missing"))
        answer = await self.hass.services.async_call(
            BARMATE, service, data, blocking=True, return_response=True
        )
        return dict(answer or {})

    async def async_use_bottle(self, day: date, bottle: str, cl: float | None = None) -> None:
        """Tag flasken fra baren til dagens ret. BarMate trækker den fra lageret."""
        async with self._bottle_lock:  # to, der trykker samtidig, må ikke tage to flasker
            dinner = next((d for d in self.dinners if d.day == day), None)
            if dinner is None:
                raise ServiceValidationError(self.tr("bottle_no_dinner"))
            if day.isoformat() in self.bottles:
                raise ServiceValidationError(self.tr("bottle_taken"))
            data = {"bottle": bottle} if cl is None else {"bottle": bottle, "cl": cl}
            used = await self._barmate("use_bottle", data)
            if not used.get("log"):
                raise HomeAssistantError(self.tr("barmate_missing"))
            self.bottles[day.isoformat()] = {
                "name": str(used.get("name") or bottle),
                "cl": used.get("used"),
                "log": str(used["log"]),
                "dish": dinner.dish.name,
            }
            await self.async_save()
        self.notify()

    async def async_undo_bottle(self, day: date) -> None:
        """Sæt flasken tilbage i baren."""
        async with self._bottle_lock:
            if (row := self.bottles.get(day.isoformat())) is None:
                return
            # Er BarMate væk lige nu, bliver valget stående, så det kan fortrydes senere.
            await self._barmate("put_back", {"log": row["log"]})
            self.bottles.pop(day.isoformat(), None)
            await self.async_save()
        self.notify()

    def bottle_for(self, day: date) -> dict[str, Any] | None:
        """Det, kortet viser. Kvitteringen til BarMate er ikke noget, nogen skal se."""
        row = self.bottles.get(day.isoformat())
        return {k: row.get(k) for k in ("name", "cl", "dish")} if row else None
