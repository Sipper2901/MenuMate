"""«Har I stadig det her?»: beskeden, knapperne på den og svarene.

``MenuMateManager`` arver fra klassen her. Reglerne ligger i ``engine/stockcheck.py``."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .const import (
    ACTION_STOCK_GONE,
    ACTION_STOCK_LATER,
    ACTION_STOCK_YES,
    CONF_STOCK_CHECK,
    CONF_STOCK_DAYS,
    DOMAIN,
)
from .engine.ingredients import normalise_name as _key
from .engine.pantry import PantryItem
from .engine.stockcheck import MAX_LISTED, StockChecks, valid_days

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

_ANSWERS = {ACTION_STOCK_YES: "yes", ACTION_STOCK_GONE: "gone", ACTION_STOCK_LATER: "later"}


class StockMixin(_Base):
    def setup_stock(self) -> None:
        self.stock = StockChecks()
        self.stock_asked: list[str] = []  # det, den seneste besked spurgte om

    def load_stock(self, data: dict[str, Any]) -> None:
        self.stock.load(data.get("stock_checks"))
        self.stock_asked = [str(x) for x in data.get("stock_asked") or []]
        self.stock.sync(self.pantry.items, dt_util.now().date())

    def save_stock(self) -> dict[str, Any]:
        self.stock.sync(self.pantry.items, dt_util.now().date())
        return {"stock_checks": self.stock.to_dict(), "stock_asked": self.stock_asked}

    @property
    def stock_on(self) -> bool:
        return bool(self.options.get(CONF_STOCK_CHECK, True))

    def _stock_days(self) -> dict[str, int]:
        if not self.stock_on:  # de datoer, man selv har valgt, gælder stadig
            return {}
        return valid_days(self.options.get(CONF_STOCK_DAYS))

    def check_date(self, item: PantryItem) -> date | None:
        return self.stock.due_on(item, self._stock_days(), dated=self.expiry_days >= 0)

    def own_check(self, item: PantryItem) -> bool:
        """Har man selv valgt datoen?"""
        check = self.stock.checks.get(_key(item.name))
        return check is not None and check.on is not None

    def stock_due(self) -> list[PantryItem]:
        return self.stock.due(
            self.pantry.items,
            self._stock_days(),
            dt_util.now().date(),
            dated=self.expiry_days >= 0,
        )

    async def async_check_stock(self, *, force: bool = False) -> list[PantryItem]:
        """Spørg, om tingene stadig er der. Den samme ting nævnes højst én gang om ugen."""
        today = dt_util.now().date()
        due = self.stock_due()
        items = due if force else self.stock.untold(due, today)
        if not items:
            return due
        shown = items[:MAX_LISTED]
        self.stock.mark_told(items, today)
        self.stock_asked = [i.name for i in shown]
        await self.async_save()
        self.notify()
        lines = [f"• {i.text(self.language)}" for i in shown]
        if len(items) > len(shown):
            lines.append(self.tr("stock_more", n=len(items) - len(shown)))
        one = len(shown) == 1
        actions = [
            {"action": ACTION_STOCK_YES, "title": self.tr("stock_yes" if one else "stock_all")}
        ]
        if one:
            actions.append({"action": ACTION_STOCK_GONE, "title": self.tr("stock_gone")})
        actions.append({"action": ACTION_STOCK_LATER, "title": self.tr("stock_later")})
        await self.async_send_notification(
            self.tr("stock_title"),
            "\n".join(lines),
            notification_id=f"{DOMAIN}_stock",
            actions=actions,
        )
        return due

    async def async_answer_stock(self, answer: str, names: Iterable[str]) -> None:
        """ "yes": den er der, "gone": den er brugt, "later": spørg igen om en uge."""
        today = dt_util.now().date()
        found = []
        for name in names:
            item = self.pantry.get(name)
            if item is None:
                raise ServiceValidationError(self.tr("not_in_pantry", name=name))
            found.append(item)
        for item in found:
            if answer == "yes":
                self.stock.confirm(item.name, today)
            elif answer == "later":
                self.stock.later(item.name, today)
            else:
                self.pantry.remove(item.name)
        if answer == "gone" and found:
            self._pantry_changed()
        answered = {_key(i.name) for i in found}
        self.stock_asked = [n for n in self.stock_asked if _key(n) not in answered]
        await self.async_save()
        self.notify()

    async def async_stock_action(self, action: str) -> bool:
        """En knap på telefonen. Den gælder kun det, beskeden spurgte om, og kun én gang."""
        answer = _ANSWERS.get(action)
        if answer is None:
            return False
        names = [n for n in self.stock_asked if self.pantry.get(n) is not None]
        self.stock_asked = []
        if names:
            await self.async_answer_stock(answer, names)
        return True

    async def async_set_check_date(self, name: str, day: date | None) -> None:
        item = self.pantry.get(name) or self.pantry.find(name)
        if item is None:
            raise ServiceValidationError(self.tr("not_in_pantry", name=name))
        self.stock.sync(self.pantry.items, dt_util.now().date())
        self.stock.set_date(item.name, day)
        await self.async_save()
        self.notify()
