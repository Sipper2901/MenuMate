"""Grænser for kød, slik og andre varer om måneden, og det, der blev smidt ud.

``MenuMateManager`` arver fra klassen her."""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .engine.budget import KEEP_DAYS
from .engine.purchases import CATEGORIES, by_month, category_label

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

LIMIT_NEAR = 0.8  # så stor en del af grænsen må være brugt, før der kommer besked
MONTHS = 6  # så mange måneder vises for hver slags varer
MAX_LIMIT = 100_000
MAX_THROWN = 1000


def _back(day: date, months: int) -> str:
    count = day.year * 12 + day.month - 1 - months
    return f"{count // 12}-{count % 12 + 1:02d}"


class SpendMixin(_Base):
    def setup_spend(self) -> None:
        self.limits: dict[str, float] = {}  # slags -> kr. om måneden
        self.limits_told: dict[str, Any] = {}  # {month, levels: {slags: 80 eller 100}}
        self.thrown: list[dict[str, Any]] = []  # {"id", "day", "name", "text", "cost"}

    def load_spend(self, data: Mapping[str, Any]) -> None:
        self.limits = {
            str(k): float(v) for k, v in (data.get("limits") or {}).items() if k in CATEGORIES
        }
        self.limits_told = dict(data.get("limits_told") or {})
        self.thrown = [dict(r) for r in data.get("thrown") or []]

    def save_spend(self) -> dict[str, Any]:
        return {"limits": self.limits, "limits_told": self.limits_told, "thrown": self.thrown}

    # --- smidt ud ---------------------------------------------------------------------------

    async def async_throw_out(self, name: str) -> float:
        """Varen er smidt ud: den ryger af lageret, og det skrives op, hvad den cirka kostede."""
        item = self.pantry.get(name) or self.pantry.find(name)
        if item is None:
            raise ServiceValidationError(self.tr("not_in_pantry", name=name))
        parts = item.parts()
        cost = round(sum(self.prices.estimate(p.name, p.amount, p.unit).price for p in parts), 2)
        today = dt_util.now().date()
        oldest = (today - timedelta(days=KEEP_DAYS)).isoformat()
        row = {
            "id": uuid.uuid4().hex[:8],
            "day": today.isoformat(),
            "name": item.name,
            "text": item.amount_text(self.language),
            "cost": cost,
        }
        self.thrown = [*(r for r in self.thrown if r["day"] >= oldest), row][-MAX_THROWN:]
        self.pantry.remove(item.name)
        self._pantry_changed()
        await self.async_save()
        self.notify()
        return cost

    def thrown_between(self, first: date, last: date) -> dict[str, Any]:
        rows = [r for r in self.thrown if first.isoformat() <= r["day"] <= last.isoformat()]
        items = [{k: r[k] for k in ("day", "name", "text", "cost")} for r in reversed(rows)]
        return {"total": round(sum(r["cost"] for r in rows), 2), "items": items}

    # --- grænser ----------------------------------------------------------------------------

    async def async_set_limit(self, category: str, amount: float) -> None:
        """Så meget vil I højst bruge på den slags om måneden. 0 = ingen grænse."""
        self.limits = {k: v for k, v in self.limits.items() if k != category}
        if amount > 0:
            self.limits[category] = round(float(amount), 2)
        await self.async_save()
        self.notify()

    def spend_state(self, first: date, last: date) -> dict[str, Any]:
        """Månederne op til perioden for hver slags varer, grænserne og det, der er smidt ud."""
        until = min(last, dt_util.now().date())
        months = [_back(until, n) for n in reversed(range(MONTHS))]
        found = by_month(self.ledger)
        return {
            "months": months,
            "history": {k: [round(v.get(m, 0.0), 2) for m in months] for k, v in found.items()},
            "limits": self.limits,
            "limit_names": {k: category_label(k, self.language) for k in self.limits},
            "thrown": self.thrown_between(first, last),
        }

    async def async_check_limits(self) -> None:
        """Sig til, når 80 % af en grænse er brugt, og når den er nået. Én gang om måneden."""
        month = dt_util.now().date().strftime("%Y-%m")
        same = self.limits_told.get("month") == month
        told = dict(self.limits_told.get("levels") or {}) if same else {}
        found = by_month(self.ledger)
        levels, lines = {}, []
        for key, limit in self.limits.items():
            spent = found.get(key, {}).get(month, 0.0)
            level = 100 if spent >= limit else 80 if spent >= limit * LIMIT_NEAR else 0
            levels[key] = level
            if level > told.get(key, 0):
                name = category_label(key, self.language)
                text = "limit_over" if level == 100 else "limit_near"
                lines.append(self.tr(text, name=name, amount=f"{spent:.0f}", limit=f"{limit:.0f}"))
        new = {"month": month, "levels": levels}
        if new == self.limits_told:
            return
        self.limits_told = new
        await self.async_save()
        if lines:
            await self.async_send_notification(
                self.tr("limit_title"), "\n".join(lines), notification_id=f"{DOMAIN}_limits"
            )
