"""Besked i butikken: følg de valgte personer, og send listen til den, der står i en butik.

``MenuMateManager`` arver fra klassen her. Motoren ligger i ``engine/instore.py``. Personernes
positioner bliver i Home Assistant og gemmes ikke."""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Callable
from dataclasses import replace
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.core import Event, EventStateChangedData, State, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from .const import (
    CONF_STORE_KM,
    CONF_STORE_MINUTES,
    CONF_STORE_NOTICE,
    CONF_STORE_PEOPLE,
    CONF_STORE_SKIP_ZONES,
    DEFAULT_STORE_KM,
    DEFAULT_STORE_MINUTES,
)
from .engine.geo import haversine_km
from .engine.instore import Place, is_shop, message, nearest, places, shops_here
from .engine.providers.base import ProviderError
from .engine.service import PlanError
from .targets import notify_targets

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

_LOGGER = logging.getLogger(__name__)
HOME = "zone.home"
SAME_STORE_HOURS = 3  # ingen ny besked fra den samme butik før
PLACES_DAYS = 7
PLACES_RETRY = 3600
# iPhone melder kun sin position ved større flytninger. Er man tæt på en butik, bedes telefonen
# om en ny position, men kun én gang pr. sted, så batteriet skånes.
ASK_WITHIN_M = 1500
ASK_MOVED_KM = 0.3
ASK_PAUSE = 600
ASK_DELAY = 120


class StoreNoticeMixin(_Base):
    def setup_store_notice(self) -> None:
        self.shops: list[Place] = []
        self.shops_day: date | None = None
        self.shops_key = ""
        self.store_told: dict[str, str] = {}  # «person|butik» -> hvornår (ISO)
        self._store_unsub: Callable[[], None] | None = None
        self._store_watched: frozenset[str] = frozenset()
        self._visits: dict[str, tuple[str, asyncio.Task[None]]] = {}
        self._asked: dict[str, tuple[float, float, float]] = {}  # person -> (sted, tid)
        self._ask_tasks: dict[str, asyncio.Task[None]] = {}
        self._shops_task: asyncio.Task[None] | None = None
        self._shops_retry = 0.0

    # --- indstillinger ---------------------------------------------------------------

    @property
    def store_notice_on(self) -> bool:
        return bool(self.options.get(CONF_STORE_NOTICE, False))

    @property
    def store_people(self) -> dict[str, list[str]]:
        """person.xxx -> de mobiler, der får beskeden. Før 0.26 kunne der kun vælges én."""
        found = {}
        for person, target in dict(self.options.get(CONF_STORE_PEOPLE) or {}).items():
            targets = notify_targets(target)
            if str(person).startswith("person.") and targets:
                found[str(person)] = targets
        return found

    def _store_number(self, key: str, default: int, low: int, high: int) -> int:
        try:
            return max(low, min(int(self.options.get(key, default)), high))
        except (TypeError, ValueError):
            return default

    async def async_set_store_notice(
        self, *, enabled: bool | None = None, person: str | None = None, phone: str | None = None
    ) -> None:
        """Slå til eller fra, eller vælg en persons mobiler (flere med komma, tom = ingen)."""
        changes: dict[str, Any] = {}
        if enabled is not None:
            changes[CONF_STORE_NOTICE] = enabled
        if person:
            if not person.startswith("person.") or self.hass.states.get(person) is None:
                raise ServiceValidationError(self.tr("store_person", name=person))
            people: dict[str, list[str]] = dict(self.store_people)
            target = notify_targets(phone)
            if target:
                people[person] = target
            else:
                people.pop(person, None)
            changes[CONF_STORE_PEOPLE] = people
        self._set_options(**changes)
        self.notify()

    def store_notice_state(self) -> dict[str, Any]:
        """Til kortet."""
        people = self.store_people
        return {
            "on": self.store_notice_on,
            "people": [
                {"id": s.entity_id, "name": str(s.name), "phones": people.get(s.entity_id, [])}
                for s in sorted(self.hass.states.async_all("person"), key=lambda s: str(s.name))
            ],
            "shops": len(self.shops),
        }

    # --- følg personerne ----------------------------------------------------------------

    @callback
    def watch_stores(self) -> None:
        """Lyt efter de valgte personer. Kaldes igen, når valget ændres."""
        wanted = frozenset(self.store_people) if self.store_notice_on else frozenset()
        if wanted != self._store_watched:
            self.async_stop_stores()
            self._store_watched = wanted
            if wanted:
                self._store_unsub = async_track_state_change_event(
                    self.hass, sorted(wanted), self._person_moved
                )
        if wanted:
            self._refresh_shops()

    @callback
    def async_stop_stores(self) -> None:
        if self._store_unsub is not None:
            self._store_unsub()
            self._store_unsub = None
        self._store_watched = frozenset()
        tasks = [t for _, t in self._visits.values()] + list(self._ask_tasks.values())
        for task in (*tasks, self._shops_task):
            if task is not None and not task.done():
                task.cancel()
        # Blev butikkerne ved at blive hentet, må der prøves igen med det samme.
        if self._shops_task is not None and not self._shops_task.done():
            self._shops_task, self._shops_retry = None, 0.0
        self._visits.clear()
        self._ask_tasks.clear()

    @callback
    def _person_moved(self, event: Event[EventStateChangedData]) -> None:
        person, state = event.data["entity_id"], event.data["new_state"]
        self._refresh_shops()
        here = self._here(state)
        visit = self._visits.get(person)
        if visit is not None and (not here or visit[0] not in {p.id for p in here}):
            visit[1].cancel()
            self._visits.pop(person)
            visit = None
        if here:
            asking = self._ask_tasks.pop(person, None)
            if asking is not None:
                asking.cancel()
            if visit is None:
                self._visits[person] = (
                    here[0].id,
                    self.hass.async_create_background_task(
                        self._visit(person, here[0].id), name="menumate store visit"
                    ),
                )
        else:
            self._maybe_ask(person, state)

    def _position(self, state: State | None) -> tuple[float, float] | None:
        """Hvor er personen? None hjemme, på et sted, der er valgt fra, eller uden position."""
        if state is None or state.state in ("home", "unavailable", "unknown"):
            return None
        lat, lon = state.attributes.get("latitude"), state.attributes.get("longitude")
        if not isinstance(lat, int | float) or not isinstance(lon, int | float):
            return None
        skip = {HOME, *(self.options.get(CONF_STORE_SKIP_ZONES) or [])}
        for zone in self._zones(state, float(lat), float(lon)):
            if zone.entity_id in skip:
                return None
        return float(lat), float(lon)

    def _zones(self, state: State, lat: float, lon: float) -> list[State]:
        inside = set(state.attributes.get("in_zones") or [])
        found = []
        for zone in self.hass.states.async_all("zone"):
            z = zone.attributes
            try:
                away = haversine_km(lat, lon, z["latitude"], z["longitude"]) * 1000
                near = away <= float(z["radius"])
            except (KeyError, TypeError, ValueError):
                continue
            if near or zone.entity_id in inside or zone.name == state.state:
                found.append(zone)
        return found

    def _here(self, state: State | None) -> list[Place]:
        at = self._position(state)
        if at is None or state is None:
            return []
        zones = [
            (z.attributes["latitude"], z.attributes["longitude"], float(z.attributes["radius"]))
            for z in self._zones(state, *at)
        ]
        accuracy = state.attributes.get("gps_accuracy")
        return shops_here(
            self.shops, *at, accuracy if isinstance(accuracy, int | float) else 0, zones
        )

    async def _visit(self, person: str, shop_id: str) -> None:
        """Vent lidt, så man ikke får besked ved bare at køre forbi, og send så listen."""
        minutes = self._store_number(CONF_STORE_MINUTES, DEFAULT_STORE_MINUTES, 1, 15)
        await asyncio.sleep(minutes * 60)
        try:
            await self.async_store_visit(person, shop_id)
        except Exception:
            _LOGGER.exception("Beskeden i butikken kunne ikke sendes")

    async def async_store_visit(self, person: str, shop_id: str) -> bool:
        """Personen har stået der længe nok. Send, hvis der mangler noget, og højst én gang."""
        here = self._here(self.hass.states.get(person))
        targets = self.store_people.get(person)
        if not targets or shop_id not in {p.id for p in here}:
            return False
        now = dt_util.utcnow()
        oldest = (now - timedelta(hours=SAME_STORE_HOURS)).isoformat()
        self.store_told = {k: v for k, v in self.store_told.items() if v >= oldest}
        if any(f"{person}|{p.id}" in self.store_told for p in here):
            return False
        text = self.store_message(here)
        if text is None:
            return False
        title = self._store_title(here)
        # Én mobil, der ikke svarer, må ikke stoppe beskeden til de andre.
        if not any([await self._push_to(target, title, text) for target in targets]):
            return False
        for place in here:
            self.store_told[f"{person}|{place.id}"] = now.isoformat()
        await self.async_save()
        return True

    def _store_title(self, here: list[Place]) -> str:
        return f"🛒 {' / '.join(dict.fromkeys(p.chain for p in here))}"

    def store_message(self, here: list[Place]) -> str | None:
        rows = [
            replace(r, text=self.shown_text(r)) for r in self.rows() if r.key not in self.checked
        ]
        left = self.economy().get("remaining") if self.budget > 0 else None
        return message(here, rows, budget_left=left, language=self.language)

    async def async_test_store_notice(self) -> str:
        """Knappen «Prøv»: send beskeden nu, som om man stod i den nærmeste butik på listen."""
        targets = list(dict.fromkeys(t for row in self.store_people.values() for t in row))
        if not targets:
            raise ServiceValidationError(self.tr("tell_none"))
        if not self.shops:
            await self._load_shops()
        if not self.shops:
            raise ServiceValidationError(self.tr("store_no_shops"))
        wanted = next((r.store for r in self.rows() if r.store and r.key not in self.checked), "")
        shop = next((p for p in self.shops if p.chain == wanted), self.shops[0])
        text = self.store_message([shop])
        if text is None:
            raise ServiceValidationError(self.tr("store_nothing"))
        failed = [t for t in targets if not await self._push_to(t, self._store_title([shop]), text)]
        if failed:
            names = ", ".join(t.removeprefix("notify.") for t in failed)
            raise ServiceValidationError(self.tr("tell_failed", name=names))
        return text

    # --- bed telefonen om en frisk position -----------------------------------------------

    def _own_phone(self, person: str, state: State | None) -> str:
        apps = [t for t in self.store_people.get(person, []) if t.startswith("notify.mobile_app_")]
        if len(apps) < 2:
            return apps[0] if apps else ""
        source = str(state.attributes.get("source") or "") if state else ""
        name = source.removeprefix("device_tracker.")
        return next((t for t in apps if t == f"notify.mobile_app_{name}"), apps[0])

    @callback
    def _maybe_ask(self, person: str, state: State | None) -> None:
        at = self._position(state)
        # Det er personens egen telefon, der skal melde sin position: spørg kun den.
        target = self._own_phone(person, state)
        if at is None or not target:
            return
        close = nearest(self.shops, *at)
        if close is None or close[1] > ASK_WITHIN_M:
            return
        last = self._asked.get(person)
        if last is not None and (
            haversine_km(*at, last[0], last[1]) < ASK_MOVED_KM
            or time.monotonic() - last[2] < ASK_PAUSE
        ):
            return
        self._asked[person] = (*at, time.monotonic())
        old = self._ask_tasks.get(person)
        if old is not None:
            old.cancel()
        self._ask_tasks[person] = self.hass.async_create_background_task(
            self._ask(target), name="menumate ask position"
        )

    async def _ask(self, target: str) -> None:
        await asyncio.sleep(ASK_DELAY)
        name = target.removeprefix("notify.")
        if self.hass.services.has_service("notify", name):
            await self.hass.services.async_call(
                "notify", name, {"message": "request_location_update"}, blocking=False
            )

    # --- butikkerne -------------------------------------------------------------------------

    @callback
    def _refresh_shops(self) -> None:
        """Hent butikkerne omkring hjemmet, højst én gang om ugen."""
        today = dt_util.now().date()
        fresh = self.shops_day is not None and (today - self.shops_day).days < PLACES_DAYS
        if fresh and self.shops and self.shops_key == self._shops_id():
            return
        if self._shops_task is not None and not self._shops_task.done():
            return
        if time.monotonic() < self._shops_retry:
            return
        self._shops_retry = time.monotonic() + PLACES_RETRY
        self._shops_task = self.hass.async_create_background_task(
            self._load_shops(), name="menumate shops"
        )

    def _shops_id(self) -> str:
        km = self._store_number(CONF_STORE_KM, DEFAULT_STORE_KM, 2, 50)
        try:
            return f"{self.location.label}|{km}"
        except PlanError:
            return ""

    async def _load_shops(self) -> None:
        km = self._store_number(CONF_STORE_KM, DEFAULT_STORE_KM, 2, 50)
        try:
            location = self.location
            provider = self.provider()
            stores = []
            # Kilden giver højst 100 butikker ad gangen, så kæderne hentes hver for sig.
            for business in await provider.list_groceries(location):
                if is_shop(business.name):
                    stores += await provider.find_stores(location, km, [business.id])
        except (ProviderError, PlanError) as err:
            _LOGGER.warning("Butikkerne til besked i butikken kunne ikke hentes: %s", err)
            return
        found = places(stores)
        if found:
            self.shops, self.shops_day = found, dt_util.now().date()
            self.shops_key = self._shops_id()
            self._shops_retry = 0.0
            await self.async_save()
            self._push()

    def load_store_notice(self, data: dict[str, Any]) -> None:
        self.store_told = {str(k): str(v) for k, v in (data.get("told") or {}).items()}
        self.shops_key = str(data.get("key") or "")
        try:
            self.shops = [Place.from_dict(p) for p in data.get("shops") or []]
            self.shops_day = date.fromisoformat(data["day"]) if data.get("day") else None
        except (KeyError, TypeError, ValueError):
            self.shops, self.shops_day = [], None

    def save_store_notice(self) -> dict[str, Any]:
        return {
            "told": self.store_told,
            "key": self.shops_key,
            "day": self.shops_day.isoformat() if self.shops_day else None,
            "shops": [p.to_dict() for p in self.shops],
        }
