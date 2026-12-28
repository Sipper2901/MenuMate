"""Samspillet med de andre Mate-apps. Uden dem sker der ingenting.

``MenuMateManager`` arver fra klassen her."""

from __future__ import annotations

from datetime import date, time, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.util import dt as dt_util

from . import mates
from .const import DOMAIN

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

FIXMATE, WATTMATE = "fixmate", "wattmate"
MAX_PICTURES = 5
DAYS_AHEAD = 7  # så langt frem ser de andre apps aftensmaden
MAX_PICTURE = 15 * 1024 * 1024
SLOW_MINUTES = 120  # så lang en ret må godt blive færdig før tid og holdes varm
KEEP_WARM = timedelta(minutes=90)
OVEN_KW = 0.8  # en varm ovn i gennemsnit
WORTH = 0.2  # så meget billigere skal det være, før det er værd at sige


class MatesMixin(_Base):
    def setup_mates(self) -> None:
        self._receipt_pictures: dict[str, bytes] = {}  # de seneste kvitteringer, kun til FixMate

    @callback
    def join_mates(self, entry: ConfigEntry) -> None:
        entry.async_on_unload(async_dispatcher_connect(self.hass, mates.APPS, self._mates_changed))
        entry.async_on_unload(
            mates.join(
                self.hass,
                DOMAIN,
                "MenuMate",
                "",  # kortet bor på et dashboard, så der åbnes en enhed i stedet
                today=self.mate_today,
                shop=self.mate_shop,
                guests=self.async_guests_tonight,
                dinner=self.mate_dinner,
                set_dinner=self.async_mate_set_dinner,
            )
        )

    @callback
    def _mates_changed(self) -> None:
        self._push()

    # --- det, MenuMate tilbyder ----------------------------------------------------------

    def mate_today(self) -> list[dict[str, Any]]:
        """Aftenens ret, og hvornår man skal gå i gang."""
        now = dt_util.now()
        key = now.date().isoformat()
        rows: list[dict[str, Any]] = []
        entity = er.async_get(self.hass).async_get_entity_id(
            "sensor", DOMAIN, f"{self.entry.entry_id}_today"
        )
        party = self.parties.get(key)
        dinner = next((d for d in self.dinners if d.day == now.date()), None)
        done = key in self.cooked or key in self.skipped
        if dinner is not None and not done:
            start = self.start_time(dinner)
            rows.append(
                {
                    "id": "dinner",
                    "icon": "🍽️",
                    "text": dinner.dish.name,
                    "note": self.tr("mate_start", time=f"{start:%H:%M}") if start else "",
                    "when": start.isoformat() if start else None,
                    "level": "now" if start and start <= now else "today",
                }
            )
        if party:
            guests = self._guest_text(party["adults"], party["children"])
            rows.append(
                {
                    "id": "party",
                    "icon": "🎉",
                    "text": self.tr("mate_guests", guests=guests, time=party["time"] or "").strip(),
                    "level": "today",
                }
            )
        return [{**row, "entity": entity} for row in rows]

    def mate_dinner(self) -> list[dict[str, Any]]:
        """Den næste uges aftensmad, hvem der laver den, og hvad den kan skiftes til."""
        today = dt_util.now().date()
        dinners = {d.day: d for d in self.dinners}
        rows = []
        for day in (today + timedelta(days=n) for n in range(DAYS_AHEAD)):
            dinner = dinners.get(day)
            if dinner is None and day != today:
                continue
            key = day.isoformat()
            done = key in self.cooked
            start = self.start_time(dinner) if dinner and not done else None
            rows.append(
                {
                    "id": key,
                    "day": key,
                    "dish": dinner.dish.name if dinner else "",
                    "minutes": dinner.dish.minutes if dinner else 0,
                    "start": start.isoformat() if start else None,
                    "cook": self.cook_name(day) or "",
                    "people": [p.name for p in self.persons],
                    "options": [
                        {"dish": o["dish"], "minutes": o["minutes"]}
                        for o in (self.alternatives_for(dinner) if dinner else [])
                    ],
                    "can_change": dinner is not None and not done and not dinner.is_leftovers,
                    "done": done,
                    "busy": self._lock.locked(),
                }
            )
        return rows

    async def async_mate_set_dinner(self, data: dict[str, Any]) -> bool:
        """En anden app har valgt, hvem der laver maden, eller hvad der skal være i stedet."""
        day = date.fromisoformat(data["day"])
        if "cook" in data:
            if not self.cooks_on:  # nogen har lige taget rollen, så den er ønsket
                await self.async_set_cook_options(enabled=True)
            await self.async_set_cook(day, str(data["cook"] or ""))
        elif data.get("dish"):
            await self.async_use_alternative(day, str(data["dish"]))
        else:
            await self.async_replace(dates=[day], wishes=str(data.get("wish") or "")[:200])
        return True

    async def mate_shop(self, app: str, text: str) -> bool:
        """En anden app mangler noget. Teksten er én vare og bliver ikke delt."""
        clean = " ".join(str(text).split())[:200]
        if not clean:
            return False
        self.add_manual(clean)
        await self.async_save()
        self.notify()
        return True

    async def async_guests_tonight(self, data: dict[str, Any] | None = None) -> dict[str, Any]:
        """Ét tryk: menu, drinks, indkøb og lys til i aften. Som sidst, hvis intet er valgt."""
        data = data or {}
        now = dt_util.now()
        adults, children = data.get("adults"), data.get("children")
        if adults is None and children is None:
            adults, children = self.last_guests
        at = self.dinner_time or time(18)
        if at <= now.time():  # gæsterne er her næsten
            soon = min(now + timedelta(minutes=30), now.replace(hour=23, minute=59))
            at = time(soon.hour, soon.minute)
        dinner = next((d for d in self.dinners if d.day == now.date()), None)
        keep = dinner is not None and not dinner.is_leftovers
        return await self.async_plan_party(
            now.date(), adults=adults or 0, children=children or 0, at=at, keep_dish=keep
        )

    # --- det, MenuMate bruger ------------------------------------------------------------

    async def keep_picture(self, receipt_id: str, picture: bytes | None) -> None:
        if picture:
            self._receipt_pictures.pop(receipt_id, None)
            self._receipt_pictures[receipt_id] = picture
            while len(self._receipt_pictures) > MAX_PICTURES:
                del self._receipt_pictures[next(iter(self._receipt_pictures))]

    async def read_picture(self, media_id: str) -> bytes | None:
        """Billedet af kvitteringen, før det bliver slettet. Kun når FixMate kan bruge det."""
        if not mates.has(self.hass, FIXMATE, "thing"):
            return None
        try:
            from homeassistant.components import media_source

            media = await media_source.async_resolve_media(self.hass, media_id, None)
            if (path := getattr(media, "path", None)) is None:
                return None
            return await self.hass.async_add_executor_job(_read, Path(path))
        except (HomeAssistantError, OSError):
            return None

    async def async_save_to_fixmate(self, receipt_id: str, index: int) -> dict[str, Any]:
        """Noget fra en kvittering med garanti: FixMate får navn, pris, butik, dato og billede."""
        receipt = self._receipt_by_id(receipt_id)
        if not 0 <= index < len(receipt.lines):
            raise ServiceValidationError(self.tr("receipt_unknown"))
        line = receipt.lines[index]
        data = {
            "name": line.name or line.text,
            "price": line.price,
            "shop": receipt.store,
            "bought": None if receipt.no_date else receipt.day.isoformat(),
            "file_name": self.tr("mate_receipt", store=receipt.store).strip(),
        }
        found = await mates.call(
            self.hass, FIXMATE, "thing", data, self._receipt_pictures.get(receipt_id)
        )
        if not found:
            raise ServiceValidationError(self.tr("mate_failed", app="FixMate"))
        return found

    async def async_cheap_oven(self, day: Any) -> dict[str, Any]:
        """En langtidsret kan blive billigere ved at starte lidt før. Tom, når det er lige meget."""
        dinner = next((d for d in self.dinners if d.day == day), None)
        if dinner is None or dinner.dish.minutes < SLOW_MINUTES:
            return {}
        start, now = self.start_time(dinner), dt_util.now()
        if start is None or start <= now or day.isoformat() in self.cooked:
            return {}
        length = timedelta(minutes=dinner.dish.minutes)
        need = {"hours": length / timedelta(hours=1), "kwh": length / timedelta(hours=1) * OVEN_KW}
        eat = start + length
        ask = (self.hass, WATTMATE, "best")
        usual = await mates.call(*ask, {**need, "after": start, "before": eat})
        early = max(now, start - KEEP_WARM)
        best = await mates.call(*ask, {**need, "after": early, "before": eat})
        if not usual or not best or best["start"] >= start:
            return {}
        saved = usual["cost"] - best["cost"]
        if saved <= 0 or saved < WORTH * abs(usual["cost"]):
            return {}
        begin = dt_util.as_local(best["start"])
        return {
            "start": f"{begin:%H:%M}",
            "end": f"{begin + length:%H:%M}",
            "saved": round(saved, 2),
        }


def _read(path: Path) -> bytes | None:
    return path.read_bytes() if path.stat().st_size <= MAX_PICTURE else None
