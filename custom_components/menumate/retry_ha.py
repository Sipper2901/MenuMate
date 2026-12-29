"""Den automatiske menu prøver igen, til den lykkes, og giver besked, når den fejler.

En lokal AI kan gå ned midt i et svar, og så kom der før ingen menu, før tidsplanen kørte igen en
uge senere. Nu prøves der igen efter et kvarter, en halv time og derefter hver time. Det huskes
også hen over en genstart af Home Assistant.

``MenuMateManager`` arver fra klassen her."""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from .const import CONF_AI_REVIEW, CONF_AUTO, CONF_FAIL_TARGET, CONF_NOTIFY_TARGET
from .engine.service import PlanError
from .targets import notify_targets

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

_LOGGER = logging.getLogger(__name__)
WAITS = (15, 30, 60)  # minutter før hvert nyt forsøg; den sidste gentages
AFTER_START = 3  # minutter efter en genstart, så AI'en også er klar


class RetryMixin(_Base):
    def setup_retry(self) -> None:
        # Den automatiske menu, der mangler: "start", "before", "tries", "told" og "at".
        self.retry: dict[str, Any] | None = None
        self._retry_unsub: CALLBACK_TYPE | None = None

    def load_retry(self, data: Any) -> None:
        try:
            date.fromisoformat(data["start"])
            self.retry = {**data, "tries": int(data["tries"])}
        except (KeyError, TypeError, ValueError):
            self.retry = None

    @callback
    def async_stop_retry(self) -> None:
        """Stop uret. Det, der mangler, er stadig gemt."""
        if self._retry_unsub is not None:
            self._retry_unsub()
            self._retry_unsub = None

    async def async_drop_retry(self) -> None:
        self.async_stop_retry()
        if self.retry is not None:
            self.retry = None
            await self.async_save()

    async def async_resume_retry(self) -> None:
        """Home Assistant er startet igen: fortsæt, hvor den automatiske menu slap."""
        if self.retry is None:
            return
        if not self.options.get(CONF_AUTO, True):
            await self.async_drop_retry()
            return
        soon = dt_util.now() + timedelta(minutes=AFTER_START)
        at = dt_util.parse_datetime(str(self.retry.get("at") or ""))
        self._retry_at(max(soon, at) if at else soon)

    def fail_targets(self) -> list[str]:
        """Dem, der får besked om fejl. Er ingen valgt, er det dem, der får de andre beskeder."""
        return notify_targets(self.options.get(CONF_FAIL_TARGET))

    def ready_targets(self) -> list[str] | None:
        """Har nogen fået besked om en fejl, skal de også vide, at menuen er kommet."""
        if self.retry is None or not self.retry.get("told") or not self.fail_targets():
            return None
        usual = notify_targets(self.options.get(CONF_NOTIFY_TARGET))
        return list(dict.fromkeys([*usual, *self.fail_targets()]))

    async def async_auto_menu(self, start: date) -> bool:
        """Tidsplanens menu fra ``start``. True, når den er lavet."""
        if self.away_all_week(start):
            return False  # I er på rejse hele ugen, så der er ingen at lave mad til
        self.async_stop_retry()
        before = self.generated_at.isoformat() if self.generated_at else None
        self.retry = {"start": start.isoformat(), "before": before, "tries": 0, "told": None}
        await self.async_save()  # så den også laves, hvis Home Assistant genstarter imens
        return await self._auto_try()

    def _made_since(self, start: date) -> bool:
        """Har I selv lavet menuen imens?"""
        now = self.generated_at.isoformat() if self.generated_at else None
        return (
            self.retry is not None
            and now != self.retry.get("before")
            and any(d.day >= start for d in self.dinners)
        )

    async def _auto_try(self) -> bool:
        state = self.retry
        if state is None:
            return False
        start, today = date.fromisoformat(state["start"]), dt_util.now().date()
        if self._made_since(start) or today >= start + timedelta(days=7):
            await self.async_drop_retry()
            return False
        when: dict[str, Any] = {"start": max(start, today)}
        if today > start and start.weekday() == 0:
            # Ugen er begyndt imens: lav resten af den, så næste uge ikke bliver ødelagt.
            when = {"period": "rest_of_week"}
        try:
            await self.async_generate(automatic=True, **when)
        except (ServiceValidationError, PlanError) as err:
            if self._closed or self.retry is not state:
                return False  # Home Assistant lukker (fortsætter bagefter), eller I har stoppet
            busy = self.generating  # kokken var optaget af noget andet
            if not busy:
                _LOGGER.warning("Den automatiske menu kunne ikke laves: %s", err)
            await self._auto_failed(state, str(err), busy=busy)
            return False
        except Exception as err:
            _LOGGER.exception("Uventet fejl, da den automatiske menu skulle laves")
            await self._auto_failed(state, str(err) or type(err).__name__, busy=False)
            return False
        if self.retry is state:
            await self.async_drop_retry()
        return True

    async def _auto_failed(self, state: dict[str, Any], error: str, *, busy: bool) -> None:
        now = dt_util.now()
        at = now + timedelta(minutes=WAITS[min(state["tries"], len(WAITS) - 1)])
        state["at"] = at.isoformat()
        self._retry_at(at)
        if busy:  # en anden menu var i gang: det er ikke en fejl
            await self.async_save()
            return
        state["tries"] += 1
        again = self.tr("retry_at", time=f"{at:%H:%M}")
        self.last_error = f"{error.rstrip('.')}. {again}"
        self.notify()
        # Én besked om dagen er nok, selv om der prøves hver time.
        tell = state.get("told") != now.date().isoformat()
        if tell:
            state["told"] = now.date().isoformat()
        await self.async_save()
        if tell:
            await self.async_send_notification(
                self.tr("notify_failed_title"),
                f"{self.tr('notify_failed', err=error.rstrip('.'))}. {again}",
                targets=self.fail_targets(),
            )

    async def async_auto_review(self) -> None:
        """Menuen er færdig. Gennemgangen er et tillæg og må ikke give en fejl for menuen."""
        if not self.options.get(CONF_AI_REVIEW, False):
            return
        try:
            await self.async_review_list()
        except (ServiceValidationError, PlanError) as err:
            _LOGGER.warning("Listen kunne ikke gennemgås med AI: %s", err)
        except Exception:
            _LOGGER.exception("Uventet fejl, da listen skulle gennemgås med AI")

    @callback
    def _retry_at(self, at: datetime) -> None:
        self.async_stop_retry()

        async def again(_now: datetime) -> None:
            self._retry_unsub = None
            if await self._auto_try():
                await self.async_auto_review()

        wait = max(1.0, (at - dt_util.now()).total_seconds())
        self._retry_unsub = async_call_later(self.hass, wait, again)
