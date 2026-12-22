"""Følg kokken: hvor langt han er, og samtalen med AI'en.

Samtalen gemmes kun, når I selv har slået det til, kun i hukommelsen og kun de seneste. Den ligger
ikke i sensorer eller i databasen, men hentes af kortet «MenuMate: Kokkens samtale».

``MenuMateManager`` arver fra klassen her."""

from __future__ import annotations

import time
from collections import deque
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.core import callback
from homeassistant.util import dt as dt_util

from .const import CONF_AI_LOG
from .engine.pace import Tracker

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

MAX_CALLS = 20
MAX_EVENTS = 80
MAX_TEXT = 60_000


class AiLogMixin(_Base):
    def setup_ai_log(self) -> None:
        self.tracker = Tracker()
        self._calls: deque[dict[str, Any]] = deque(maxlen=MAX_CALLS)
        self._events: deque[dict[str, Any]] = deque(maxlen=MAX_EVENTS)
        self._log_rev = 0
        self._log_id = 0
        self._log_kind = "menu"

    @property
    def ai_log_on(self) -> bool:
        return bool(self.options.get(CONF_AI_LOG, False))

    async def async_set_ai_log(self, enabled: bool) -> None:
        """Slå samtalen til eller fra. Slås den fra, slettes det, der er gemt."""
        self._set_options(**{CONF_AI_LOG: enabled})
        if not enabled:
            self._calls.clear()
            self._events.clear()
        self._log_rev += 1
        self.notify()

    def progress_view(self) -> dict[str, Any] | None:
        """Hvor langt kokken er, med et fast starttidspunkt, så kortet selv kan tælle."""
        if not self.generating:
            return None
        now = time.monotonic()
        view = self.tracker.view(now)
        if view is None:
            return None
        since = view.pop("since")
        if self._view_from is None or self._view_key != (view["start"], view["end"], view["done"]):
            self._view_key = (view["start"], view["end"], view["done"])
            self._view_from = (dt_util.utcnow() - timedelta(seconds=since)).isoformat()
        view["from"] = self._view_from
        return view

    _view_from: str | None = None
    _view_key: tuple[Any, ...] = ()

    @callback
    def track(self, step: str, values: dict[str, Any]) -> None:
        """Et skridt fra motoren: opdatér tempoet, og skriv det i samtalen."""
        self.tracker.event(step, values, time.monotonic())
        if step in ("ask", "adjust", "review"):
            self._log_kind = {"ask": "menu"}.get(step, step)
        if step == "got":
            for name, why in values.get("why") or ():
                self.log_event(self.tr("log_rejected", dish=name, why=why))

    @callback
    def log_event(self, text: str) -> None:
        if self.ai_log_on and text:
            self._events.append({"at": dt_util.now().isoformat(), "text": text})
            self._log_rev += 1

    @callback
    def log_ask(self, prompt: str, pictures: int = 0) -> dict[str, Any] | None:
        if not self.ai_log_on:
            return None
        self._log_id += 1
        call = {
            "id": self._log_id,
            "at": dt_util.now().isoformat(),
            "kind": "receipt" if pictures else self._log_kind,
            "prompt": prompt[:MAX_TEXT],
            "pictures": pictures,
            "answer": None,
            "error": None,
            "seconds": None,
        }
        self._calls.append(call)
        self._log_rev += 1
        return call

    @callback
    def log_answer(
        self, call: dict[str, Any] | None, began: float, answer: str = "", error: str = ""
    ) -> None:
        if call is None:
            return
        call["seconds"] = round(time.monotonic() - began, 1)
        call["answer"] = answer[:MAX_TEXT] or None
        call["error"] = error or None
        self._log_rev += 1

    def ai_log(self, rev: int | None = None) -> dict[str, Any]:
        """Til kortet. Er intet nyt siden ``rev``, sendes kun det."""
        base = {"on": self.ai_log_on, "rev": self._log_rev, "generating": self.generating}
        if rev == self._log_rev:
            return {**base, "same": True}
        return {**base, "calls": list(self._calls), "events": list(self._events)}
