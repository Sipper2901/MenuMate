"""Problemer, der bliver ved, under Reparationer i Home Assistant. Filen er ens i alle syv apps.

Hver app svarer på, hvad der er galt lige nu: {"nøgle": (timer, {navne til teksten})}. Er det
stadig galt efter så mange timer, bliver det vist, og det forsvinder af sig selv, når det er i
orden igen. Står nøglen som "phone:mobile_app_anna", er teksten den, der hedder "phone".
Teksterne er i appens translations under "issues". Sundhedstjekket i ✨-menuen spørger også her.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable, Mapping
from datetime import datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

_LOGGER = logging.getLogger(__name__)
KEY = "mates_problems"  # {app: Problems}
DISK = "mates_disk"  # True, når der ikke kan gemmes (se health.py)
STEP = timedelta(minutes=10)
DAY = 24  # timer. En telefon eller en enhed kan være væk lidt, mens noget bliver opdateret
type Found = dict[str, tuple[float, Mapping[str, str]]]


class Problems:
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, find: Callable[[], Found]) -> None:
        self.hass = hass
        self.domain = entry.domain
        self.find = find
        self.since: dict[str, datetime] = {}
        self.shown: set[str] = set()
        self.found: Found = {}
        hass.data.setdefault(KEY, {})[self.domain] = self
        entry.async_on_unload(async_track_time_interval(hass, self.look, STEP))
        entry.async_on_unload(self.stop)

    @callback
    def look(self, _now: datetime | None = None) -> None:
        now = dt_util.utcnow()
        if (found := self._ask()) is None:
            return
        self.found = found
        self.since = {key: self.since.get(key, now) for key in found}
        for key in self.shown - found.keys():
            self._gone(key)
        for key, (hours, names) in found.items():
            if now - self.since[key] < timedelta(hours=hours):
                continue
            self.shown.add(key)
            ir.async_create_issue(
                self.hass,
                self.domain,
                key,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=key.split(":")[0],
                translation_placeholders={k: str(v) for k, v in names.items()},
            )

    def _ask(self) -> Found | None:
        try:
            found = dict(self.find())
        except Exception:  # det her må aldrig vælte appen
            _LOGGER.warning("%s kunne ikke se efter problemer", self.domain, exc_info=True)
            return None
        # Disken er fælles, så kun den første app siger det
        if self.hass.data.get(DISK) and self.domain == min(self.hass.data[KEY]):
            found["disk"] = (0, {})
        return found

    def now(self) -> Found:
        """Det, der er galt lige nu, også når det lige er begyndt."""
        return self._ask() or {}

    def lasting(self) -> Found:
        """Det, der har varet ved og står under Reparationer."""
        return {k: self.found[k] for k in sorted(self.shown) if k in self.found}

    @callback
    def _gone(self, key: str) -> None:
        self.shown.discard(key)
        ir.async_delete_issue(self.hass, self.domain, key)

    @callback
    def stop(self) -> None:
        if self.hass.data[KEY].get(self.domain) is self:
            del self.hass.data[KEY][self.domain]
        for key in list(self.shown):
            self._gone(key)


def phones(hass: HomeAssistant, chosen: Iterable[str]) -> Found:
    """Telefoner, der er valgt, men ikke findes mere. Til dem forsvinder beskederne i stilhed."""
    return {
        f"phone:{name}": (DAY, {"phone": name.removeprefix("mobile_app_").replace("_", " ")})
        for raw in chosen
        if not hass.services.has_service("notify", name := str(raw).removeprefix("notify."))
        and hass.states.get(f"notify.{name}") is None
    }


def entity(hass: HomeAssistant, kind: str, name: str, entity_id: str) -> Found:
    """En enhed, der er valgt, men er slettet eller har fået et nyt id."""
    if not entity_id or hass.states.get(entity_id) is not None:
        return {}
    return {f"{kind}:{entity_id}": (DAY, {"name": name, "entity": entity_id})}
