"""Fortryd en sletning i MenuMate.

``undo.py`` er ens i alle apps og kender kun lister og ordbøger. Her bliver lageret, fryseren,
kvitteringerne, opskrifterne og listerne i indstillingerne lavet om til dem og tilbage igen.

``MenuMateManager`` arver fra klassen her."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from copy import deepcopy
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse

from .engine.budget import Ledger
from .engine.pantry import Pantry
from .engine.pricebook import PriceBook
from .undo import Undo

if TYPE_CHECKING:
    from .manager import MenuMateManager
    from .manager import MenuMateManager as _Base
else:
    _Base = object

BOOK = ("recipes", "recipe_info", "recipe_bin")
NAMES = ("options", "pantry", "meals", "ledger", "prices", "manual_items", "manual_stores", "weeks",
         "thrown", "guest_cards", *BOOK)  # fmt: skip


def _named(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Giv hver række et id ud fra navnet, så de andre rækker gerne må ændre sig imens."""
    seen: dict[str, int] = {}
    out = []
    for row in rows:
        name = str(row["name"])
        seen[name] = seen.get(name, 0) + 1
        out.append({**row, "id": f"{name}|{seen[name]}"})
    return out


def regret(
    manager: Callable[[HomeAssistant], MenuMateManager],
    handler: Callable[[ServiceCall], Awaitable[Any]],
) -> Callable[[ServiceCall], Awaitable[ServiceResponse]]:
    """En handling, der sletter noget, så den svarer med nøglen til at fortryde det."""

    async def call(service: ServiceCall) -> ServiceResponse:
        found = await manager(service.hass).async_regret(handler(service))
        return found if service.return_response else None

    return call


def _plain(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{k: v for k, v in row.items() if k != "id"} for row in rows]


class UndoMixin(_Base):
    def setup_undo(self) -> None:
        self._frame = SimpleNamespace()
        self._regretting = asyncio.Lock()
        self.regrets = Undo(lambda: self._frame, NAMES)

    def _snapshot(self) -> SimpleNamespace:
        book = self.save_cookbook()
        return SimpleNamespace(
            options=deepcopy(dict(self.entry.options)),
            pantry=_named(self.pantry.to_list()),
            meals=deepcopy(self.meals),
            ledger=deepcopy(self.ledger.to_dict()),
            prices=deepcopy(self.prices.to_dict()),
            manual_items=list(self.manual_items),
            manual_stores=dict(self.manual_stores),
            weeks=deepcopy(self.weeks),
            thrown=list(self.thrown),
            guest_cards=deepcopy(self.guest_cards),
            recipes=_named(book["recipes"]),
            recipe_info=deepcopy(book["recipe_info"]),
            recipe_bin=deepcopy(book["recipe_bin"]),
        )

    async def async_regret(self, work: Awaitable[Any]) -> dict[str, Any]:
        """Slet noget, og svar med nøglen til at fortryde det."""

        async def act() -> Any:
            result = await work
            self._frame = self._snapshot()
            return result

        async with self._regretting:  # to på én gang må ikke se hinandens billede
            self._frame = self._snapshot()
            try:
                return await self.regrets.run(act()) or {}
            finally:
                self._frame = SimpleNamespace()

    async def async_undo(self, key: Any) -> bool:
        """Læg det, der lige blev slettet, tilbage."""
        async with self._regretting:
            return await self._undo(key)

    async def _undo(self, key: Any) -> bool:
        old = self._snapshot()
        self._frame = deepcopy(old)
        try:
            if not self.regrets.use(key):
                return False
            new = self._frame
        finally:
            self._frame = SimpleNamespace()
        changed = {name for name in NAMES if getattr(old, name) != getattr(new, name)}
        if "options" in changed:
            self.hass.config_entries.async_update_entry(self.entry, options=new.options)
        if "pantry" in changed:
            self.pantry = Pantry.from_list(_plain(new.pantry))
        if "ledger" in changed:
            self.ledger = Ledger.from_dict(new.ledger)
        if "prices" in changed:
            self.prices = PriceBook.from_dict(new.prices)
        for name in ("meals", "manual_items", "manual_stores", "weeks", "thrown", "guest_cards"):
            if name in changed:
                setattr(self, name, getattr(new, name))
        if changed.intersection(BOOK):
            self.load_cookbook(
                {
                    **self.save_cookbook(),
                    "recipes": _plain(new.recipes),
                    "recipe_info": new.recipe_info,
                    "recipe_bin": new.recipe_bin,
                }
            )
            self.recipe_rev += 1
        if changed & {"pantry", "options"}:
            self._pantry_changed()
        await self.async_save()
        self.notify()
        return True
