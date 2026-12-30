"""Home Assistant-delen af Netto, føtex og Bilka: nøglen, køen med prisopslag og madspild.

``MenuMateManager`` arver fra klassen her. Motoren ligger i ``engine/salling.py``."""

from __future__ import annotations

import asyncio
import logging
from datetime import date
from typing import TYPE_CHECKING, Any

from aiohttp import ClientError, ClientTimeout
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import CONF_FOOD_WASTE, CONF_SALLING_KEY, CONF_SALLING_STORES, DOMAIN
from .engine.lists import Row
from .engine.pantry import parse_pantry_text
from .engine.providers.base import ProviderError
from .engine.salling import (
    API_NAMES,
    SALLING_URL,
    Salling,
    SallingError,
    Waste,
)
from .engine.service import PlanError
from .engine.units import price_offer

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

_LOGGER = logging.getLogger(__name__)
_TIMEOUT = ClientTimeout(total=60)
_STORAGE_VERSION = 1
MAX_WASTE_SHOWN = 40
MAX_CHECKS = 3  # opslag pr. tjek; Salling tillader ikke mange lige efter hinanden


class SallingMixin(_Base):
    salling: Salling | None

    def setup_salling(self) -> None:
        self.salling = None
        self._fill_task: asyncio.Task[None] | None = None
        self._waste_told: date | None = None
        self._stores_checked: date | None = None
        if not str(self.options.get(CONF_SALLING_KEY) or ""):
            return
        store: Store[dict[str, Any]] = Store(
            self.hass, _STORAGE_VERSION, f"{DOMAIN}.{self.entry.entry_id}.salling"
        )
        self.salling = Salling(
            self._fetch_salling,
            load=store.async_load,
            save=store.async_save,
            chosen=self.options.get(CONF_SALLING_STORES) or (),
        )

    async def _fetch_salling(self, path: str) -> Any:
        """Hent fra Salling. Fejltekster indeholder aldrig nøglen."""
        session = async_get_clientsession(self.hass)
        key = str(self.options.get(CONF_SALLING_KEY) or "")
        try:
            async with session.get(
                SALLING_URL + path,
                headers={"Authorization": f"Bearer {key}", "Accept": "application/json"},
                timeout=_TIMEOUT,
                allow_redirects=False,
            ) as response:
                if response.status in (301, 302, 303, 307, 308):
                    target = response.headers.get("Location", "")
                elif response.status != 200:
                    wait = response.headers.get("Retry-After", "")
                    raise SallingError(
                        f"Salling: HTTP {response.status}",
                        response.status,
                        float(wait) if wait.isdigit() else 0,
                    )
                else:
                    return await response.json(content_type=None)
            # Sortimentet ligger som en fil et andet sted. Den hentes uden nøglen.
            if not target.startswith("https://"):
                raise SallingError("Salling: uventet svar / unexpected answer (redirect)")
            async with session.get(target, timeout=_TIMEOUT) as response:
                if response.status != 200:
                    raise SallingError(f"Salling: HTTP {response.status}", response.status)
                return await response.json(content_type=None)
        except (ClientError, TimeoutError, ValueError) as err:
            raise SallingError(f"Salling: {type(err).__name__}") from None

    # --- priserne hentes stille i baggrunden -------------------------------------------

    def start_salling_fill(self) -> None:
        """Hent de priser, menuen mangler, og regn så listen om."""
        if self.salling is None or not self.salling.queue:
            return
        if self._fill_task is not None and not self._fill_task.done():
            return
        self._fill_task = self.entry.async_create_background_task(
            self.hass, self._fill_salling(), name="menumate salling prices"
        )

    async def _fill_salling(self) -> None:
        assert self.salling is not None
        menu = self.menu_id
        try:
            done = await self.salling.fill(lambda: dt_util.now().date())
        except Exception:
            _LOGGER.exception("Uventet fejl, da Salling-priserne skulle hentes")
            return
        if not done:
            self.notify()  # en fejl vises som en note på menuen
            return
        if not self.dinners or self.menu_id != menu:
            return
        if self.checked or self._lock.locked():
            # I er i gang med at handle: listen skal ikke ændre sig af sig selv.
            self.list_stale = True
            await self.async_save()
            self.notify()
            return
        # Resten af køen (dagens opslag er brugt) venter til næste gang.
        self._fill_task = None
        self.salling.queue.clear()
        try:
            await self.async_refresh_list()
        except (HomeAssistantError, PlanError) as err:
            _LOGGER.debug("Listen kunne ikke regnes om med Salling-priserne: %s", err)

    async def async_check_salling(self, items: list[str]) -> dict[str, Any]:
        """Virker nøglen? Vis butikkerne, og slå op til tre varer op."""
        if self.salling is None:
            raise ServiceValidationError(self.tr("salling_no_key"))
        salling, today = self.salling, dt_util.now().date()
        await salling.load()
        if not salling.stores:
            await self._find_salling_stores(today)
        rows = []
        per_store = max(1, MAX_CHECKS // max(1, len(salling.stores)))
        for brand, store in salling.stores.items():
            for name in items[:per_store]:
                rows.append(
                    {
                        "store": store.get("name") or brand,
                        "item": name,
                        "matches": [
                            {
                                "name": o.name,
                                "size": o.description,
                                "price": o.price,
                                "unit_price": round(price_offer(o).unit_price or 0, 2),
                                "unit": price_offer(o).unit,
                            }
                            for o in await salling.price_now(name, brand, today)
                        ],
                    }
                )
        await salling.save(today)
        waste = await salling.refresh_waste(force=True) if self.waste_mode != "off" else []
        self.notify()
        return {
            "status": next(iter(salling.errors.values()), "ok" if salling.stores else "no_stores"),
            "errors": {API_NAMES.get(k, k): v for k, v in salling.errors.items()},
            "stores": [
                {"chain": b, "name": s.get("name"), "address": s.get("address")}
                for b, s in salling.stores.items()
            ],
            "lookups_today": salling.calls_today(today),
            "food_waste": len(waste),
            "items": rows,
        }

    async def _find_salling_stores(self, today: date) -> None:
        """Før den første menu: spørg eTilbudsavis, hvilke Salling-butikker der er i nærheden."""
        assert self.salling is not None
        provider, radius = self.provider(), self.settings.radius_km
        try:
            groceries = [
                b
                for b in await provider.list_groceries(self.location)
                if self.salling.covers(b.name)
            ]
            found = await provider.find_stores(self.location, radius, [b.id for b in groceries])
        except (ProviderError, PlanError) as err:
            raise ServiceValidationError(self.tr("stores_failed", err=err)) from err
        nearest = {s.business_id: s for s in reversed(found)}
        await self.salling.prepare([(b.name, nearest.get(b.id)) for b in groceries], today)

    # --- madspild ------------------------------------------------------------------------

    @property
    def waste_mode(self) -> str:
        if self.salling is None:
            return "off"
        return str(self.options.get(CONF_FOOD_WASTE) or "show")

    async def _waste_stores(self) -> None:
        """Madspild vises for alle Salling-butikker i nærheden, også dem, I ikke har som faste.
        Butikkerne slås efter én gang om dagen."""
        assert self.salling is not None
        today = dt_util.now().date()
        if self._stores_checked == today:
            return
        self._stores_checked = today
        try:
            await self._find_salling_stores(today)
        except ServiceValidationError as err:
            _LOGGER.debug("Salling-butikkerne kunne ikke findes: %s", err)

    async def async_waste_hints(self, start: date) -> list[str]:
        """Madspild til AI'en, når menuen begynder i dag eller i morgen."""
        if self.salling is None or self.waste_mode == "off":
            return []
        if (start - dt_util.now().date()).days > 1:
            return []
        await self._waste_stores()
        await self.salling.refresh_waste()
        favorites = self.favorite_stores
        return self.salling.waste_hints(favorites or tuple(self.salling.stores), self.language)

    def waste_for_row(self, row: Row) -> Waste | None:
        if self.salling is None or self.waste_mode == "off" or not self.salling.waste:
            return None
        if row.item is not None:
            return self.salling.waste_for(row.item.name)
        try:
            return self.salling.waste_for(parse_pantry_text(row.text).name)
        except ValueError:
            return None

    async def async_check_waste(self) -> list[str]:
        """Hent madspild, og giv højst én gang om dagen besked, hvis noget passer til listen."""
        self.start_salling_fill()  # opslag, der ikke kunne nås i går
        if self.salling is None or self.waste_mode == "off":
            return []
        await self._waste_stores()
        before = self.salling.waste
        await self.salling.refresh_waste()
        if self.salling.waste != before:
            self.notify()
        today = dt_util.now().date()
        if self.waste_mode != "notify" or self._waste_told == today:
            return []
        lines: dict[str, str] = {}
        for row in self.rows():
            found = self.waste_for_row(row) if row.key not in self.checked else None
            if found is not None:
                lines.setdefault(found.ean, f"• {found.store}: {found.text(self.language)}")
        if not lines:
            return []
        self._waste_told = today
        await self.async_send_notification(
            self.tr("waste_title"),
            "\n".join(list(lines.values())[:8]),
            notification_id=f"{DOMAIN}_waste",
        )
        return list(lines.values())

    def waste_state(self) -> list[dict[str, Any]]:
        """Madspild pr. butik til kortet, størst besparelse først."""
        if self.salling is None or self.waste_mode == "off":
            return []
        stores: dict[str, list[Waste]] = {}
        for item in self.salling.waste:
            stores.setdefault(item.store, []).append(item)
        return [
            {
                "store": store,
                "chain": items[0].brand,
                "count": len(items),
                "items": [
                    w.to_dict() for w in sorted(items, key=lambda w: -w.percent)[:MAX_WASTE_SHOWN]
                ],
            }
            for store, items in stores.items()
        ]
