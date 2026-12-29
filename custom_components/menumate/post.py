"""Den fælles besked-hjerne. Filen er ens i alle syv Mate-apps.

Alle apps sender deres beskeder herfra. Så gælder ro om natten, "kun når jeg er hjemme" og én
samlet besked for dem alle på én gang. Den app, der starter først, laver hjernen, og den lever,
til den sidste app er stoppet.

Der er to slags beskeder. "now" er det, der ikke kan vente (røg, et ur, der ringer, en gæst, der
bestiller), og den bliver altid sendt med det samme. Alt andet er "normal" og må gerne vente.
"""

from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify

_LOGGER = logging.getLogger(__name__)
KEY = "mates_post"
CLOCK = re.compile(r"^([01]\d|2[0-3]):[0-5]\d\Z")
CLEAR = "clear_notification"
MAX_WAITING, MAX_LINES = 40, 10  # pr. telefon, og i den samlede besked
KEEP = timedelta(days=7)
GATHER = (0, 5, 15, 30, 60)
SETTINGS: dict[str, Any] = {
    "quiet": False, "from": "22:00", "to": "07:00",  # ro om natten
    "home": False,  # vent, til den, telefonen hører til, er hjemme
    "gather": 0,  # minutter, der samles beskeder i
}  # fmt: skip
SAY = {"many": ("{n} nyt fra hjemmet", "{n} updates from home")}


def clean(raw: Any) -> dict[str, Any]:
    raw = raw if isinstance(raw, Mapping) else {}
    new = dict(SETTINGS)
    for name in ("quiet", "home"):
        new[name] = raw.get(name) is True
    for name in ("from", "to"):
        if CLOCK.match(str(raw.get(name) or "")):
            new[name] = raw[name]
    if raw.get("gather") in GATHER:
        new["gather"] = int(raw["gather"])
    return new


def phones(hass: HomeAssistant) -> dict[str, str]:
    """Telefonen hos hver person, som Home Assistant selv kender den: {person: notify-navn}."""
    found: dict[str, str] = {}
    registry = er.async_get(hass)
    for state in hass.states.async_all("person"):
        for tracker in state.attributes.get("device_trackers") or ():
            row = registry.async_get(tracker)
            if row is None or row.platform != "mobile_app" or not row.config_entry_id:
                continue
            entry = hass.config_entries.async_get_entry(row.config_entry_id)
            name = slugify(entry.data.get("device_name") or "") if entry else ""
            if name and hass.services.has_service("notify", f"mobile_app_{name}"):
                found.setdefault(state.entity_id, f"mobile_app_{name}")
    return found


class Post:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.settings = dict(SETTINGS)
        self.waiting: dict[str, list[dict[str, Any]]] = {}  # telefon -> beskeder, ældste først
        self.away = False  # på rejse skal beskeder ikke vente på, at man kommer hjem
        self.users = 0
        self._store: Store[dict[str, Any]] = Store(hass, 1, KEY)
        self._lock = asyncio.Lock()
        self._loaded = False
        self._stop: CALLBACK_TYPE | None = None

    async def load(self) -> None:
        async with self._lock:
            if self._loaded:
                return
            data = await self._store.async_load() or {}
            self.settings = clean(data.get("settings"))
            self.waiting = data.get("waiting") or {}
            self._loaded = True

    @callback
    def start(self) -> None:
        self.users += 1
        if self._stop is None:
            self._stop = async_track_time_change(self.hass, self._minute, second=5)

    @callback
    def leave(self) -> None:
        self.users -= 1
        if self.users <= 0 and self._stop:
            self._stop()
            self._stop = None

    async def _save(self) -> None:
        await self._store.async_save({"settings": self.settings, "waiting": self.waiting})

    async def change(self, raw: Any) -> None:
        self.settings = clean({**self.settings, **(raw if isinstance(raw, Mapping) else {})})
        await self._save()
        await self.flush()

    # --- må den sendes nu? -----------------------------------------------------------------

    def silent(self) -> bool:
        """Er det nat?"""
        start, end = self.settings["from"], self.settings["to"]
        if not self.settings["quiet"] or start == end:
            return False
        now = f"{dt_util.now():%H:%M}"
        return start <= now < end if start < end else now >= start or now < end

    def out(self, phone: str) -> bool:
        """Er den, telefonen hører til, ude? En telefon uden ejer er aldrig ude."""
        if not self.settings["home"] or self.away:
            return False
        for person, own in phones(self.hass).items():
            if own == phone:
                state = self.hass.states.get(person)
                return state is not None and state.state not in ("home", "unknown", "unavailable")
        return False

    def ready(self, phone: str) -> bool:
        """Må det, der venter til telefonen, sendes nu?"""
        rows = self.waiting.get(phone)
        if not rows or self.silent() or self.out(phone):
            return False
        if not self.hass.services.has_service("notify", phone):
            return False  # lige efter en genstart er telefonen her ikke endnu
        first = dt_util.parse_datetime(rows[0]["at"]) or dt_util.utcnow()
        return dt_util.utcnow() - first >= timedelta(minutes=self.settings["gather"])

    # --- send ------------------------------------------------------------------------------

    async def send(self, phone: str, data: dict[str, Any], level: str = "normal") -> None:
        """Send nu, eller gem den til et bedre tidspunkt."""
        tag = (data.get("data") or {}).get("tag")
        rows = self.waiting.get(phone, [])
        # Den nyeste besked om det samme afløser den gamle, som den også gør på telefonen
        kept = [r for r in rows if not tag or r["tag"] != tag]
        dropped = len(kept) != len(rows)
        self._put(phone, kept)
        wait = self.silent() or self.out(phone) or self.settings["gather"]
        if level == "now" or data.get("message") == CLEAR or not wait:
            if dropped:
                await self._save()
            await self._call(phone, data)
            return
        kept.append({"at": dt_util.utcnow().isoformat(), "tag": tag, "data": data})
        self._put(phone, kept[-MAX_WAITING:])
        await self._save()

    def _put(self, phone: str, rows: list[dict[str, Any]]) -> None:
        if rows:
            self.waiting[phone] = rows
        else:
            self.waiting.pop(phone, None)

    async def _call(self, phone: str, data: dict[str, Any]) -> None:
        await self.hass.services.async_call("notify", phone, data, blocking=True)

    async def _minute(self, _now: datetime) -> None:
        await self.flush()

    async def flush(self) -> None:
        """Send det, der har ventet. Flere beskeder uden knapper bliver til én."""
        for phone in [p for p in self.waiting if self.ready(p)]:
            rows = self.waiting.pop(phone, [])
            await self._save()  # først væk, så en genstart ikke sender dem igen
            oldest = (dt_util.utcnow() - KEEP).isoformat()
            rows = [r["data"] for r in rows if r["at"] >= oldest]
            alone = [d for d in rows if (d.get("data") or {}).get("actions")]
            plain = [d for d in rows if d not in alone]
            for data in (*([self.gather(plain)] if len(plain) > 1 else plain), *alone):
                try:
                    await self._call(phone, data)
                except Exception as err:  # én telefon må ikke stoppe de andre
                    _LOGGER.warning("Beskeden til %s kunne ikke sendes: %s", phone, err)

    def gather(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        lines = []
        for row in rows[-MAX_LINES:]:
            text = str(row.get("message") or "").split("\n")[0]
            title = str(row.get("title") or "")
            lines.append("• " + " – ".join(x for x in (title, text) if x)[:160])
        urls = {(r.get("data") or {}).get("url") for r in rows}
        url = urls.pop() if len(urls) == 1 else None
        danish = (self.hass.config.language or "en").startswith("da")
        return {
            "title": SAY["many"][0 if danish else 1].format(n=len(rows)),
            "message": "\n".join(lines),
            "data": {"tag": "mates", **({"url": url, "clickAction": url} if url else {})},
        }


async def attach(hass: HomeAssistant, entry: ConfigEntry) -> Post:
    """Hver app kalder den, når den starter."""
    post = hass.data.setdefault(KEY, Post(hass))
    await post.load()
    post.start()
    entry.async_on_unload(post.leave)
    return post


async def send(
    hass: HomeAssistant, phone: str, data: dict[str, Any], level: str = "normal"
) -> None:
    """Send en besked. Fejler telefonen, får appen altid en HomeAssistantError, så én telefon
    aldrig kan stoppe beskederne til de andre."""
    try:
        if (post := hass.data.get(KEY)) is not None and post.users > 0:
            await post.send(phone, data, level)
        else:
            await hass.services.async_call("notify", phone, data, blocking=True)
    except HomeAssistantError:
        raise
    except Exception as err:
        raise HomeAssistantError(f"{type(err).__name__}: {err}") from err
