"""Priser på egne varer, og besked om ændringer i madplanen og indkøbslisten.

``MenuMateManager`` arver fra klasserne her. Motoren ligger i ``engine/ownprice.py`` og
``engine/changes.py``."""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import date
from typing import TYPE_CHECKING, Any

from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util

from . import post
from .const import CONF_CHANGE_NOTICE, DOMAIN
from .engine.changes import changes, overview
from .engine.ingredients import normalise_name
from .engine.lists import Row, split_store
from .engine.mirror import ListItem, mirror_text
from .engine.ownprice import price_own, read, read_spelling, spell_prompt
from .engine.progress import listening
from .engine.service import PlanError
from .engine.stores import same_store
from .targets import notify_options, notify_targets

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

_LOGGER = logging.getLogger(__name__)
PRICE_DELAY = 2  # sekunder: flere varer lige efter hinanden slås op på én gang
PRICE_RETRY = 1800
MAX_RENAMED = 300
SPELL_WAIT = 45  # sekunder, «Det er alt» venter på, at stavningen er tjekket
MAX_SPELL = 20  # varer pr. spørgsmål, så en lille lokal model kan følge med
NOTICE_DELAY = 60  # så flere ændringer i træk bliver til én besked
NOTICE_ID = f"{DOMAIN}_changes"
TAG = "menumate_changes"


class OwnPriceMixin(_Base):
    def setup_own_prices(self) -> None:
        self.own_prices: dict[str, dict[str, Any]] = {}  # «vare|butik» -> pris og dagen
        self._own_task: asyncio.Task[None] | None = None
        self._own_retry = 0.0
        self._spell_task: asyncio.Task[None] | None = None
        self._spell_retry = 0.0
        self.placed: dict[str, str] = {}  # egen vare -> butikken, den er fordelt til
        self.renamed: dict[str, dict[str, str]] = {}  # id på den anden liste -> skrevet og vist

    def _own_key(self, row: Row) -> tuple[str, str]:
        """(nøgle, teksten uden butik). Butikken er ikke med, når MenuMate selv vælger den."""
        if row.auto:
            return f"{normalise_name(row.text)}|*", row.text
        _, plain = split_store(row.text, [row.store] if row.store else [])
        return f"{normalise_name(plain)}|{row.store}", plain

    def own_price(self, row: Row) -> dict[str, Any]:
        if row.item is not None:
            return {}
        found = self.own_prices.get(self._own_key(row)[0], {})
        if row.pending:  # butikken er ikke valgt endnu, så prisen er kun et skøn
            guess = found.get("price") or found.get("guess")
            return {"guess": guess} if guess else {}
        return found

    def shown_text(self, row: Row) -> str:
        """Teksten på listerne. En egen vare, der er fundet, står som menuens: "1 × 200 g smør"."""
        return self.own_price(row).get("text") or row.text

    def raw_text(self, item: ListItem) -> str:
        """Det, der er skrevet på den anden liste, før MenuMate rettede teksten til."""
        known = self.renamed.get(item.uid)
        return known["raw"] if known and item.summary == known["shown"] else item.summary

    async def async_rename_external(self, entity: str, items: list[ListItem]) -> None:
        """Skriv jeres egne varer på den anden liste som menuens: mængde, navn og (butik)."""
        current = {i.uid: i for i in items}
        for row in self.rows():
            item = current.get(row.uid or "")
            found = self.own_price(row)
            if item is None or not found or row.key in self.checked:
                continue
            before = self.renamed.get(item.uid)
            if found.get("text"):
                shown = mirror_text(found["text"], row.store, found.get("until", ""))
            elif before:
                shown = row.text  # varen findes ikke mere: tilbage til det, I skrev
            else:
                continue
            if shown == item.summary:
                continue
            # Gemmes først: ellers kunne varen ligne en, MenuMate selv har skrevet og må slette.
            self.renamed[item.uid] = {"raw": row.text, "shown": shown}
            self.renamed = dict(list(self.renamed.items())[-MAX_RENAMED:])
            await self.async_save()
            data = {"entity_id": entity, "item": item.uid, "rename": shown}
            if not await self._call_external("update_item", data):
                self.renamed.pop(item.uid, None)
                if before:
                    self.renamed[item.uid] = before

    def own_total(self, store: str | None = None) -> float:
        """Egne varer med pris eller skøn, i alt eller i én butik."""
        total = 0.0
        for row in self.rows():
            if store is None or row.store == store:
                found = self.own_price(row)
                total += found.get("price") or found.get("guess") or 0.0
        return round(total, 2)

    @callback
    def prune_placed(self) -> None:
        """Glem butikken for varer, der ikke er på listen mere: skrives de igen, venter de igen."""
        names = {normalise_name(r.text) for r in self.rows() if r.auto}
        self.placed = {k: v for k, v in self.placed.items() if k in names}

    async def async_place_items(self) -> dict[str, int]:
        """«Det er alt»: fordel jeres egne varer på butikkerne. Svarer med antal pr. butik."""
        if not any(r.auto and r.key not in self.checked for r in self.rows()):
            raise ServiceValidationError(self.tr("place_none"))
        # Stavningen skal helst være tjekket først, men en langsom model må ikke spærre.
        await self.async_find_own_prices()
        self.schedule_spelling()
        if self._spell_task is not None and not self._spell_task.done():
            await asyncio.wait({self._spell_task}, timeout=SPELL_WAIT)
        return await self._place_all()

    async def _place_all(self) -> dict[str, int]:
        if not await self.async_find_own_prices(place="all"):
            raise ServiceValidationError(self.tr("own_failed"))
        counts: dict[str, int] = {}
        for row in self.rows():
            if row.auto and row.store and row.key not in self.checked:
                counts[row.store] = counts.get(row.store, 0) + 1
        return counts

    def auto_candidates(self) -> list[str]:
        """Butikkerne, I handler i alligevel: hovedbutikken, menuens og de faste."""
        menu = sorted({r.store for r in self.rows() if r.item is not None and r.store})
        found: list[str] = []
        for store in [self.main_store, *menu, *self.favorite_stores]:
            if store and not any(same_store(store, k) for k in found):
                found.append(store)
        return found

    def _own_missing(self, *, force: bool = False) -> list[tuple[str, str, str]]:
        today = dt_util.now().date().isoformat()
        wanted: dict[str, tuple[str, str, str]] = {}
        for row in self.rows():
            if row.item is not None or row.key in self.checked:
                continue
            key, plain = self._own_key(row)
            known = self.own_prices.get(key, {})
            # Prisen passer ikke mere, når varen er fordelt til en anden butik.
            moved = row.auto and known.get("at", row.store) != row.store
            if force or moved or known.get("day") != today:
                wanted[key] = (key, plain, row.store)
        return list(wanted.values())

    @callback
    def schedule_own_prices(self) -> None:
        """Find priser på nye egne varer lidt efter. Hver vare slås højst op én gang om dagen."""
        self.schedule_spelling()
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

    async def async_find_own_prices(self, *, force: bool = False, place: str = "") -> bool:
        """Slå priserne op nu. False, når tilbuddene ikke kunne hentes (så er der kun skøn).

        Med ``place="all"`` fordeles varerne uden valgt butik også på butikkerne, og med
        ``"again"`` kun dem, I allerede har bekræftet."""
        items = self._own_missing(force=force or bool(place))
        if not items:
            return True
        now = dt_util.now().date()
        try:
            location = self.location
        except PlanError:
            self._own_retry = time.monotonic() + PRICE_RETRY
            return False
        spelled = {
            want.name: value["spelled"]
            for key, text, *_ in items
            if (want := read(text)) is not None
            and (value := self.own_prices.get(key, {})).get("spelled")
        }
        ok = await self._price_own(items, location, now, spelled, place=place)
        self.schedule_spelling()
        return ok

    def _unspelled(self) -> dict[str, str]:
        """Varer, der ikke findes nogen steder, og ikke er stavetjekket: nøgle -> navn."""
        return {
            key: value["unknown"]
            for key, value in self.own_prices.items()
            if value.get("unknown") and not value.get("spelled")
        }

    @callback
    def schedule_spelling(self) -> None:
        """Lad AI'en rette stavefejl for sig selv: en langsom model må ikke holde priserne op."""
        if self._spell_task is not None and not self._spell_task.done():
            return
        if self.generating or time.monotonic() < self._spell_retry or not self._unspelled():
            return
        self._spell_task = self.hass.async_create_background_task(
            self._spell_later(), name="menumate spelling"
        )

    async def _spell_later(self) -> None:
        try:
            while (unknown := self._unspelled()) and not self.generating:
                names = list(dict.fromkeys(unknown.values()))[:MAX_SPELL]
                try:
                    answer = await self.ask_ai(spell_prompt(names, self.language))
                except PlanError as err:
                    self._spell_retry = time.monotonic() + PRICE_RETRY
                    _LOGGER.debug("Stavningen kunne ikke tjekkes: %s", err)
                    return
                fixed = read_spelling(answer, names)
                late = False  # er varen allerede fordelt, skal den findes en butik igen
                for key, name in unknown.items():
                    if name in fixed and key in self.own_prices:
                        self.own_prices[key]["spelled"] = fixed[name]
                        if fixed[name] != name:
                            self.own_prices[key]["day"] = ""  # søg igen med den rettede stavning
                            late = late or key.removesuffix("|*") in self.placed
                await self.async_save()
                if late:
                    await self.async_find_own_prices(place="again")
                else:
                    self.schedule_own_prices()
        except Exception:
            self._spell_retry = time.monotonic() + PRICE_RETRY
            _LOGGER.exception("Uventet fejl, da stavningen skulle tjekkes")

    async def _price_own(
        self,
        items: list[tuple[str, str, str]],
        location: Any,
        now: date,
        spelled: dict[str, str],
        *,
        place: str,
    ) -> bool:
        autos = {
            self._own_key(r)[0]
            for r in self.rows()
            if r.auto and (place == "all" or (place and not r.pending))
        }
        with listening(lambda step, values: None):  # kokkens status hører til menuen
            found, ok = await price_own(
                items,
                provider=self.provider(),
                location=location,
                settings=self.settings,
                today=now,
                prices=self._price_book(now),
                shelves=self.shelves,
                place=[i[0] for i in items if i[0] in autos],
                stores=self.auto_candidates(),
                spelled=spelled,
            )
        if not ok:
            self._own_retry = time.monotonic() + PRICE_RETRY
        day = now.isoformat() if ok else ""
        for key, value in found.items():
            if ok or key not in self.own_prices:
                asked = read(next(i[1] for i in items if i[0] == key))
                if asked is not None and asked.name in spelled:
                    value["spelled"] = spelled[asked.name]
                self.own_prices[key] = {**value, "day": day}
        if ok and place:
            for key in autos & found.keys():
                self.placed[key.removesuffix("|*")] = found[key]["at"]
        known = {self._own_key(r)[0] for r in self.rows() if r.item is None}
        self.own_prices = {k: v for k, v in self.own_prices.items() if k in known}
        await self.async_save()
        self._push()
        self.schedule_sync()  # den anden liste skal vise navnet og butikken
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
        for task in (self._own_task, self._spell_task, self._notice_task):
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
                await post.send(self.hass, name, data, "now")
            else:
                await self.hass.services.async_call(
                    "notify",
                    "send_message",
                    {"entity_id": target, "title": title, "message": message},
                    blocking=True,
                )
        except Exception as err:  # en andens integration må ikke stoppe os
            _LOGGER.warning("Beskeden kunne ikke sendes til %s: %s", target, err)
            return False
        return True
