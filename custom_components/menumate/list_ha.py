"""Priser på egne varer, og besked om ændringer i madplanen og indkøbslisten.

``MenuMateManager`` arver fra klasserne her. Motoren ligger i ``engine/ownprice.py`` og
``engine/changes.py``."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import TYPE_CHECKING, Any

from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util

from .const import CONF_CHANGE_NOTICE, DOMAIN
from .engine.changes import changes, overview
from .engine.ingredients import normalise_name
from .engine.lists import Row, split_store
from .engine.ownprice import price_own
from .engine.progress import listening
from .engine.service import PlanError
from .targets import notify_options, notify_targets

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

_LOGGER = logging.getLogger(__name__)
PRICE_DELAY = 2  # sekunder: flere varer lige efter hinanden slås op på én gang
PRICE_RETRY = 1800
NOTICE_DELAY = 60  # så flere ændringer i træk bliver til én besked
NOTICE_ID = f"{DOMAIN}_changes"
TAG = "menumate_changes"


class OwnPriceMixin(_Base):
    def setup_own_prices(self) -> None:
        self.own_prices: dict[str, dict[str, Any]] = {}  # «vare|butik» -> pris og dagen
        self._own_task: asyncio.Task[None] | None = None
        self._own_retry = 0.0

    def _own_key(self, row: Row) -> tuple[str, str]:
        """(nøgle, teksten uden butik)."""
        _, plain = split_store(row.text, [row.store] if row.store else [])
        return f"{normalise_name(plain)}|{row.store}", plain

    def own_price(self, row: Row) -> dict[str, Any]:
        if row.item is not None:
            return {}
        return self.own_prices.get(self._own_key(row)[0], {})

    def own_total(self, store: str | None = None) -> float:
        """Egne varer med pris eller skøn, i alt eller i én butik."""
        total = 0.0
        for row in self.rows():
            if store is None or row.store == store:
                found = self.own_price(row)
                total += found.get("price") or found.get("guess") or 0.0
        return round(total, 2)

    def _own_missing(self, *, force: bool = False) -> list[tuple[str, str, str]]:
        today = dt_util.now().date().isoformat()
        wanted: dict[str, tuple[str, str, str]] = {}
        for row in self.rows():
            if row.item is not None or row.key in self.checked:
                continue
            key, plain = self._own_key(row)
            if force or self.own_prices.get(key, {}).get("day") != today:
                wanted[key] = (key, plain, row.store)
        return list(wanted.values())

    @callback
    def schedule_own_prices(self) -> None:
        """Find priser på nye egne varer lidt efter. Hver vare slås højst op én gang om dagen."""
        if self._own_task is not None and not self._own_task.done():
            return
        if time.monotonic() < self._own_retry or not self._own_missing():
            return
        self._own_task = self.hass.async_create_background_task(
            self._own_later(), name="menumate own prices"
        )

    async def _own_later(self) -> None:
        await asyncio.sleep(PRICE_DELAY)
        try:
            # Varer, der bliver skrevet, mens der slås op, tages i næste runde.
            for _ in range(5):
                if not self._own_missing() or not await self.async_find_own_prices():
                    return
        except Exception:
            self._own_retry = time.monotonic() + PRICE_RETRY
            _LOGGER.exception("Uventet fejl, da priserne på egne varer skulle findes")

    async def async_find_own_prices(self, *, force: bool = False) -> bool:
        """Slå priserne op nu. False, når tilbuddene ikke kunne hentes (så er der kun skøn)."""
        items = self._own_missing(force=force)
        if not items:
            return True
        now = dt_util.now().date()
        try:
            location = self.location
        except PlanError:
            self._own_retry = time.monotonic() + PRICE_RETRY
            return False
        with listening(lambda step, values: None):  # kokkens status hører til menuen
            found, ok = await price_own(
                items,
                provider=self.provider(),
                location=location,
                settings=self.settings,
                today=now,
                prices=self._price_book(now),
                shelves=self.shelves,
            )
        if not ok:
            self._own_retry = time.monotonic() + PRICE_RETRY
        day = now.isoformat() if ok else ""
        for key, value in found.items():
            if value or ok or key not in self.own_prices:
                self.own_prices[key] = {**value, "day": day}
        known = {self._own_key(r)[0] for r in self.rows() if r.item is None}
        self.own_prices = {k: v for k, v in self.own_prices.items() if k in known}
        await self.async_save()
        self._push()
        return ok

    async def async_update_own_prices(self) -> int:
        """Knappen «Opdatér priser». Svarer med, hvor mange egne varer der har en pris."""
        if not await self.async_find_own_prices(force=True):
            raise ServiceValidationError(self.tr("own_failed"))
        rows = [r for r in self.rows() if r.item is None]
        return sum(1 for r in rows if {"price", "guess"} & set(self.own_price(r)))


class NoticeMixin(_Base):
    def setup_notices(self) -> None:
        self.told: dict[str, Any] | None = None  # sådan så det ud ved den seneste besked i HA
        self.pushed: dict[str, Any] | None = None  # ... og ved den seneste til en mobil
        self._notice_task: asyncio.Task[None] | None = None

    def snapshot(self) -> dict[str, Any]:
        return {
            "menu": {
                key: d.dish.name
                for d in self.dinners
                if (key := d.day.isoformat()) not in self.carried
            },
            "list": {r.key: r.text for r in self.rows()},
        }

    @property
    def change_notice(self) -> bool:
        return bool(self.options.get(CONF_CHANGE_NOTICE, True))

    @callback
    def schedule_notice(self) -> None:
        if not self.change_notice:
            return
        if self.told is None:
            self.told = self.snapshot()  # første gang: intet at sammenligne med
            return
        if self._notice_task is not None and not self._notice_task.done():
            return
        self._notice_task = self.hass.async_create_background_task(
            self._notice_later(), name="menumate change notice"
        )

    @callback
    def async_stop_lists(self) -> None:
        """Integrationen lukkes: stop det, der venter i baggrunden."""
        for task in (self._own_task, self._notice_task):
            if task is not None and not task.done():
                task.cancel()

    async def _notice_later(self) -> None:
        await asyncio.sleep(NOTICE_DELAY)
        while self.generating:
            await asyncio.sleep(NOTICE_DELAY)
        try:
            await self.async_change_notice()
        except HomeAssistantError as err:
            _LOGGER.warning("Beskeden om ændringer kunne ikke vises: %s", err)

    async def async_change_notice(self) -> list[str]:
        """Vis ændringerne under Notifikationer i Home Assistant. Det er ikke en push-besked."""
        now = self.snapshot()
        lines = changes(self.told or {}, now, dt_util.now().date(), self.language)
        self.told = now
        if not lines:
            return []
        await self.hass.services.async_call(
            "persistent_notification",
            "create",
            {
                "title": self.tr("change_title"),
                "message": "\n".join(lines),
                "notification_id": NOTICE_ID,
            },
            blocking=True,
        )
        await self.async_save()
        return lines

    def phones(self) -> list[dict[str, str]]:
        return [{"value": o["value"], "label": o["label"]} for o in notify_options(self.hass, [])]

    async def async_tell_phones(self, targets: list[str]) -> list[str]:
        """Push til de mobiler, der er valgt denne gang. Valget huskes ikke."""
        chosen = notify_targets(targets)
        known = {p["value"] for p in self.phones()}
        if not chosen:
            raise ServiceValidationError(self.tr("tell_none"))
        unknown = [c for c in chosen if c not in known]
        if unknown:
            raise ServiceValidationError(self.tr("tell_unknown", name=", ".join(unknown)))
        now, today = self.snapshot(), dt_util.now().date()
        lines = changes(self.pushed or {}, now, today, self.language) if self.pushed else []
        lines = lines or overview(now, today, self.language)
        failed = []
        for target in chosen:
            if not await self._push_to(target, self.tr("change_title"), "\n".join(lines)):
                failed.append(target.removeprefix("notify."))
        if len(failed) < len(chosen):
            self.pushed = now
            await self.async_save()
        if failed:
            raise ServiceValidationError(self.tr("tell_failed", name=", ".join(failed)))
        return lines

    async def _push_to(self, target: str, title: str, message: str) -> bool:
        name = target.removeprefix("notify.")
        try:
            if self.hass.services.has_service("notify", name):
                data: dict[str, Any] = {"title": title, "message": message}
                if name.startswith("mobile_app"):
                    data["data"] = {"tag": TAG}
                await self.hass.services.async_call("notify", name, data, blocking=True)
            else:
                await self.hass.services.async_call(
                    "notify",
                    "send_message",
                    {"entity_id": target, "title": title, "message": message},
                    blocking=True,
                )
        except HomeAssistantError as err:
            _LOGGER.warning("Beskeden kunne ikke sendes til %s: %s", target, err)
            return False
        return True
