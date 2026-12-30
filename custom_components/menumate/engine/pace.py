"""Hvor langt er kokken, og hvor længe tager resten?

En lokal model svarer med alle retterne på én gang, så midt i et svar kan man ikke se, hvor langt
den er. I stedet læres tempoet: hvor mange sekunder pr. ret de seneste svar tog. Ud fra det kan
kortet vise en procent, der bevæger sig jævnt, og en tid, der er tilbage. Begge dele er skøn.

Tempoet måles forfra, hver gang kokken går i gang: det gamle tal er kun et gæt, indtil det første
svar er kommet. Så passer tiden også, når man har fået en hurtigere model eller bedre hardware.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

START = 4.0  # butikker og tilbud
END = 93.0  # resten er priser og indkøbslisten
BLEND = 0.5  # så meget vejer det nyeste svar, når der er flere i samme omgang
TAIL_SECONDS = 15.0


@dataclass(slots=True)
class Tracker:
    pace: float | None = None  # sekunder pr. ret
    source: str | None = None  # den AI og model, tempoet er målt på
    fresh: bool = True  # intet svar endnu i denne omgang, så tempoet er fra sidste gang
    total: int = 0  # retter (eller forslag), der skal laves i alt
    base: int = 0  # fra de runder, der er færdige
    have: int = 0  # i den runde, der er i gang
    pool: int = 0
    asked: int = 0
    call_started: float | None = None
    phase: str = "start"  # "start" | "ai" | "tail"
    planned: bool = False
    percent: float = 0.0  # går aldrig baglæns

    def reset(self) -> None:
        self.total = self.base = self.have = self.pool = self.asked = 0
        self.call_started = None
        self.phase = "start"
        self.planned = False
        self.percent = 0.0
        self.fresh = True

    def use(self, source: str) -> None:
        """Er AI'en eller modellen skiftet, siger det gamle tempo ingenting."""
        if self.source is not None and self.source != source:
            self.pace = None
        self.source = source

    @property
    def done(self) -> int:
        return min(self.base + self.have, self.total) if self.total else self.base + self.have

    def event(self, step: str, values: dict[str, Any], now: float) -> None:
        if step == "plan":
            self.total = int(values.get("total") or 0)
            self.planned = self.total > 0
        elif step == "target":
            self.base += min(self.have, self.pool) if self.pool else self.have
            self.have = 0
            self.pool = int(values.get("pool") or 0)
            if not self.planned:
                self.total = self.base + self.pool
        elif step in ("ask", "adjust"):
            if step == "adjust" and not self.total:
                self.total = 1
            self.phase = "ai"
            self.asked = max(1, int(values.get("asked") or 1))
            self.call_started = now
        elif step == "review":
            self.phase = "other"
        elif step == "got":
            self._learn(int(values.get("new") or 0) + int(values.get("rejected") or 0), now)
            self.have = int(values.get("have") or 0)
        elif step in ("prices", "cheapest", "home", "list"):
            # Priserne slås op efter hver runde. Først når alle retter er der, er vi ved slutningen.
            if self.phase == "ai" and (step == "list" or self.done >= self.total):
                self.phase = "tail"
            self.call_started = None

    def _learn(self, dishes: int, now: float) -> None:
        if self.call_started is None:
            return
        took = (now - self.call_started) / (dishes or self.asked)
        if self.pace is None or self.fresh:
            self.pace = took
        else:
            self.pace = self.pace * (1 - BLEND) + took * BLEND
        self.fresh = False
        self.pace = round(max(0.5, min(self.pace, 3600.0)), 1)
        self.call_started = None

    def _share(self, dishes: float) -> float:
        return START + (END - START) * min(1.0, dishes / self.total) if self.total else START

    def view(self, now: float) -> dict[str, Any] | None:
        """Til kortet, som selv flytter bjælken fra ``start`` til ``end`` i løbet af ``expected``
        sekunder. None, når der ikke er noget at regne på."""
        if self.phase == "other":
            return None
        if self.phase == "tail":
            start, end, expected, left = END, 99.0, TAIL_SECONDS, TAIL_SECONDS
        elif self.phase == "ai" and self.total:
            running = self.call_started is not None
            gain = min(self.asked, max(1, self.total - self.done)) if running else 0
            start, end = self._share(self.done), self._share(self.done + gain)
            expected = self.pace * self.asked if self.pace and running else None
            rest = max(0, self.total - self.done - gain)
            left = (
                (expected or 0.0) + rest * self.pace + TAIL_SECONDS
                if self.pace is not None
                else None
            )
        else:
            start, end, expected, left = 0.0, START, 10.0, None
        self.percent = max(self.percent, start)
        return {
            "start": round(self.percent, 1),
            "end": round(max(end, self.percent), 1),
            "expected": round(expected, 1) if expected else None,
            "left": round(left) if left else None,
            "since": round(now - self.call_started, 1) if self.call_started is not None else 0.0,
            "done": self.done,
            "total": self.total,
        }
