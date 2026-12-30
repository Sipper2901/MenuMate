"""Samspillet med de andre Mate-apps. Uden dem sker der ingenting.

``MenuMateManager`` arver fra klassen her."""

from __future__ import annotations

import logging
from datetime import date, time, timedelta
from pathlib import Path
from secrets import token_hex
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.util import dt as dt_util

from . import hub, mates, problems
from .const import CONF_AI_ENTITY, CONF_FAIL_TARGET, CONF_NOTIFY_TARGET, CONF_WEEK_REPORT, DOMAIN
from .targets import notify_targets

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

FIXMATE, POSTMATE, WATTMATE = "fixmate", "postmate", "wattmate"
CAKE_DAYS = 3  # så tæt på en fødselsdag bliver kagen foreslået
MAX_PICTURES = 5
DAYS_AHEAD = 7  # så langt frem ser de andre apps aftensmaden
MAX_PICTURE = 15 * 1024 * 1024
SLOW_MINUTES = 120  # så lang en ret må godt blive færdig før tid og holdes varm
KEEP_WARM = timedelta(minutes=90)
EATEN = timedelta(hours=1)  # så længe efter spisetid haster maden ikke mere
OVEN_KW = 0.8  # en varm ovn i gennemsnit
AWAY_DAYS = 60  # så langt frem bliver aftener taget af menuen, når ingen kender hjemkomsten
WORTH = 0.2  # så meget billigere skal det være, før det er værd at sige


_LOGGER = logging.getLogger(__name__)


class MatesMixin(_Base):
    def setup_mates(self) -> None:
        self._receipt_pictures: dict[str, bytes] = {}  # de seneste kvitteringer, kun til FixMate
        # Rejsen: {"days": aftener, den selv slog fra, "back": dagen, I kommer hjem, eller None}
        self.away: dict[str, Any] | None = None

    def load_mates(self, data: dict[str, Any]) -> None:
        away, self.away = data.get("away"), None
        if isinstance(away, dict):
            days = [str(d) for d in away.get("days") or []]
            self.away = {"days": days, "back": away.get("back") or None}

    def save_mates(self) -> dict[str, Any]:
        return {"away": self.away}

    @callback
    def join_mates(self, entry: ConfigEntry) -> None:
        problems.Problems(self.hass, entry, self.problems)
        entry.async_on_unload(async_dispatcher_connect(self.hass, mates.APPS, self._mates_changed))
        entry.async_on_unload(
            mates.join(
                self.hass,
                DOMAIN,
                "MenuMate",
                "",  # kortet bor på et dashboard, så der åbnes en enhed i stedet
                today=self.mate_today,
                night=self.mate_night,
                shop=self.mate_shop,
                guests=self.async_guests_tonight,
                dinner=self.mate_dinner,
                set_dinner=self.async_mate_set_dinner,
                setup=self.mate_setup,
                use_setup=self.async_mate_use_setup,
                saved=self.mate_saved,
                trip=self.async_mate_trip,
                receipt=self.async_mate_receipt,
                backup=self.async_save_backup,
                look_backup=self.async_look_backup,
                use_backup=self.async_use_backup,
                find=self.mate_find,
                week=self.mate_week,
                undo=self.async_undo,
            )
        )

    @callback
    def problems(self) -> problems.Found:
        """Det, der er galt lige nu, til Reparationer."""
        chosen: list[str] = []
        for key in (CONF_NOTIFY_TARGET, CONF_FAIL_TARGET):
            chosen += notify_targets(self.options.get(key))
        out = problems.phones(self.hass, chosen)
        out |= problems.entity(self.hass, "ai", "AI", self.options.get(CONF_AI_ENTITY) or "")
        if self.rema.error:
            out["rema"] = (2 * problems.DAY, {})
        return out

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
            late = (start or now) + timedelta(minutes=dinner.dish.minutes) + EATEN
            rows.append(
                {
                    "id": "dinner",
                    "icon": "🍽️",
                    "text": dinner.dish.name,
                    "note": self.tr("mate_start", time=f"{start:%H:%M}") if start else "",
                    "when": start.isoformat() if start else None,
                    "level": "now" if start and start <= now < late else "today",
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
        for row in mates.ask(self.hass, "birthdays").get(POSTMATE, []):
            if row["days"] <= CAKE_DAYS:
                text = {"text": row["text"], "note": self.tr("mate_cake"), "level": "today"}
                rows.append({"id": f"birthday-{row['id']}", "icon": "🎂", **text})
        return [{**row, "entity": entity} for row in rows]

    def mate_night(self) -> list[dict[str, Any]]:
        """Det, der skal op af fryseren i aften, for at maden kan nå at tø."""
        today = dt_util.now().date()
        rows = []
        for dinner in sorted(self.dinners, key=lambda d: d.day):
            key = dinner.day.isoformat()
            if not self.thaw_on or dinner.day <= today or key in self.cooked or key in self.skipped:
                continue
            due = [r["text"] for r in self.thaw_info(dinner) if r["take_out"] == today.isoformat()]
            if due:
                text = self.tr("mate_thaw", items=", ".join(due))
                rows.append({"icon": "❄️", "text": text, "note": dinner.dish.name})
        return rows

    def mate_find(self) -> list[dict[str, Any]]:
        """Alt, man kan søge i fra ✨-menuen: menuen, opskrifter, lager, fryser og kvitteringer."""
        rows = [
            {"icon": "🍽️", "text": d.dish.name, "note": f"{d.day:%d.%m.%Y}"} for d in self.dinners
        ]
        rows += [
            {"icon": "📖", "text": r.name, "note": self.tr("mate_recipe"),
             "words": " ".join(i.name for i in r.ingredients)}
            for r in self.recipes
        ]  # fmt: skip
        rows += [
            {"icon": "❄️" if i.frozen else "🥫", "text": i.text(self.language),
             "note": f"{i.expires:%d.%m.%Y}" if i.expires else self.tr("mate_pantry")}
            for i in self.pantry.items
        ]  # fmt: skip
        rows += [
            {"icon": "❄️", "text": m["dish"].name, "note": f"{left} × {m['made']:%d.%m.%Y}"}
            for m in self.meals
            if (left := m["meals"] - len(m["eaten"])) > 0
        ]
        for receipt in reversed(self.ledger.receipts):
            store = receipt.store or self.tr("mate_receipt", store="").strip()
            amount = f"{receipt.amount:.2f}"
            if self.language == "da":
                amount = amount.replace(".", ",")
            words = " ".join(f"{x.name} {x.text}" for x in receipt.lines)
            note = f"{receipt.day:%d.%m.%Y} · {amount}"
            rows.append({"icon": "🧾", "text": store, "note": note, "words": words})
        return rows

    def mate_week(self) -> list[dict[str, Any]]:
        """Aftensmad, gæster og mad, der udløber, de næste syv dage."""
        today = dt_util.now().date()
        last = today + timedelta(days=DAYS_AHEAD)
        rows = [
            {"icon": "🍽️", "text": d.dish.name, "day": d.day.isoformat()}
            for d in self.dinners
            if today <= d.day <= last and d.day.isoformat() not in self.skipped
        ]
        for day, party in self.parties.items():
            if today.isoformat() <= day <= last.isoformat():
                guests = self._guest_text(party["adults"], party["children"])
                text = self.tr("mate_guests", guests=guests, time="").strip()
                rows.append({"icon": "🎉", "text": text, "day": day, "time": party["time"] or ""})
        rows += [
            {
                "icon": "⏳",
                "text": self.tr("mate_expires", name=i.name),
                "day": i.expires.isoformat(),
            }
            for i in self.pantry.items
            if i.expires and not i.frozen and today <= i.expires <= last
        ]
        return rows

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

    def mate_setup(self) -> list[dict[str, Any]]:
        """Det, der mangler, før MenuMate kan det hele."""
        phones = notify_targets(self.options.get(CONF_NOTIFY_TARGET))
        chosen = {"phones": phones, "ai": self.options.get(CONF_AI_ENTITY)}
        rows = hub.setup_rows(self.hass, self.language == "da", chosen)
        if phones:
            done = bool(self.options.get(CONF_WEEK_REPORT, False))
            rows.append({"id": "week", "icon": "💰", "text": self.tr("mate_week"), "done": done})
        return rows

    async def async_mate_use_setup(self, ids: list[str]) -> None:
        new: dict[str, Any] = {}
        for row in self.mate_setup():
            if row["done"] or row["id"] not in ids:
                continue
            if row["id"] == "phones":
                new[CONF_NOTIFY_TARGET] = [f"notify.{phone}" for phone in row["value"]]
                new.setdefault(CONF_FAIL_TARGET, new[CONF_NOTIFY_TARGET])
            elif row["id"] == "ai":
                new[CONF_AI_ENTITY] = row["value"]
            else:
                new[CONF_WEEK_REPORT] = True
        self._set_options(**new)

    def mate_saved(self) -> list[dict[str, Any]]:
        """Det, tilbuddene og den reddede mad har sparet i måneden og i året."""
        today = dt_util.now().date()
        bought = [(p.day.isoformat(), p.saved) for p in self.ledger.purchases.values() if p.saved]
        kept = [(str(r["day"]), float(r.get("value") or 0)) for r in self.rescued]
        return [
            {
                "id": key,
                "icon": icon,
                "text": self.tr(f"mate_{key}"),
                "month": round(sum(v for d, v in rows if d[:7] == f"{today:%Y-%m}"), 2),
                "year": round(sum(v for d, v in rows if d[:4] == f"{today:%Y}"), 2),
                "guess": key == "rescued",
            }
            for key, icon, rows in (("saved", "🏷️", bought), ("rescued", "🥕", kept))
        ]

    def away_all_week(self, start: date) -> bool:
        """Er I på rejse hele den uge, menuen skulle laves til?"""
        if self.away is None:
            return False
        back = self.away["back"]
        return back is None or date.fromisoformat(back) >= start + timedelta(days=7)

    async def async_mate_trip(self, on: bool, back: date | None = None) -> list[str]:
        """Vi rejser: ingen aftensmad de dage. Hjemme igen: dagene, der er tilbage, kommer på."""
        today = dt_util.now().date()
        if not on:
            away, self.away = self.away, None
            for key in reversed(away["days"]) if away else ():
                if key < today.isoformat() or key not in self.eating_out:
                    continue
                if not self.eating_out[key]:
                    del self.eating_out[key]
                    continue
                try:
                    await self.async_eat_out(date.fromisoformat(key), False)
                except HomeAssistantError as err:
                    _LOGGER.info("Retten %s kunne ikke komme tilbage: %s", key, err)
            await self.async_save()
            self.notify()
            return [self.tr("mate_back")] if away else []
        count = min((back - today).days, AWAY_DAYS) if back else AWAY_DAYS
        planned = {d.day for d in self.dinners}
        self.away = {"days": [], "back": back.isoformat() if back else None}
        taken = 0
        for day in (today + timedelta(days=n) for n in range(count)):
            key = day.isoformat()
            if key in self.eating_out or key in self.cooked:
                continue  # det har I selv bestemt, eller maden er lavet
            if day in planned:
                try:
                    await self.async_eat_out(day)
                except HomeAssistantError as err:
                    _LOGGER.info("Retten %s kunne ikke tages af: %s", key, err)
                    continue
                taken += 1
            else:
                self.eating_out[key] = []
            self.away["days"].append(key)
        await self.async_save()
        self.notify()
        return [self.tr("mate_away", n=taken) if taken else self.tr("mate_away_none")]

    async def async_mate_receipt(self, photo: bytes, ending: str) -> dict[str, Any] | None:
        """En madkvittering fra ✨-menuen. Den bliver læst i baggrunden, og svaret er en linje."""
        if not self.hass.config.media_dirs or ending not in ("jpg", "png"):
            return None
        folder, path = next(iter(self.hass.config.media_dirs.items()))
        file = Path(path) / f"menumate-{token_hex(8)}.{ending}"

        def write() -> None:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(photo)

        await self.hass.async_add_executor_job(write)

        async def read() -> None:
            try:
                await self.async_read_receipt(f"media-source://media_source/{folder}/{file.name}")
            except HomeAssistantError as err:
                _LOGGER.info("Kvitteringen kunne ikke læses: %s", err)  # kortet viser fejlen
            finally:
                await self.hass.async_add_executor_job(lambda: file.unlink(missing_ok=True))

        self.hass.async_create_background_task(read(), "menumate receipt")
        return {"did": self.tr("mate_reading")}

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
