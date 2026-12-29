"""Fortryd en sletning. Filen er ens i de apps, der har den.

Appen tager et billede af sine data før og efter. Forskellen er det, der kan lægges tilbage, også
det, der fulgte med, fx opgaverne på en ting. Det, en anden har rettet imens, bliver, som det er.
"""

from __future__ import annotations

import asyncio
import secrets
import time
from collections.abc import Awaitable, Callable, Iterable
from copy import deepcopy
from typing import Any

KEEP = 600  # sekunder, der kan fortrydes i
MOST = 10  # så mange sletninger bliver husket
GONE = object()
type Step = tuple[tuple[Any, ...], Any, Any, Any, int]  # (vejen, nøglen, før, efter, pladsen)


def _ids(rows: Any) -> list[Any] | None:
    """Rækkernes id'er, hvis det er en liste af rækker med hver sit."""
    if not isinstance(rows, list) or not all(isinstance(r, dict) and "id" in r for r in rows):
        return None
    ids = [r["id"] for r in rows]
    try:
        return ids if len(set(ids)) == len(ids) else None
    except TypeError:
        return None


def _compare(
    path: tuple[Any, ...], key: Any, old: Any, new: Any, out: list[Step], at: int = 0
) -> None:
    if old is GONE or new is GONE or type(old) is not type(new):
        out.append((path, key, old, deepcopy(new) if new is not GONE else GONE, at))
    elif isinstance(old, dict):
        for i, name in enumerate([*old, *(n for n in new if n not in old)]):
            _compare((*path, key), name, old.get(name, GONE), new.get(name, GONE), out, i)
    elif (before := _ids(old)) is not None and (after := _ids(new)) is not None:
        rows = {r["id"]: r for r in new}
        for i, row in enumerate(old):
            _compare((*path, key), row["id"], row, rows.get(row["id"], GONE), out, i)
        for name in after:
            if name not in before:
                _compare((*path, key), name, GONE, rows[name], out)
    elif old != new:
        out.append((path, key, old, deepcopy(new), at))


def _find(box: Any, key: Any) -> Any:
    if isinstance(box, dict):
        return box.get(key, GONE)
    return next((r for r in box if r["id"] == key), GONE) if _ids(box) is not None else GONE


def _put(box: Any, key: Any, value: Any, at: int) -> None:
    """Skift ud, eller læg tilbage på den gamle plads."""
    if isinstance(box, dict):
        if value is not GONE and key not in box:
            rows = [*box.items()]
            rows.insert(at, (key, value))
            box.clear()
            box.update(rows)
        elif value is not GONE:
            box[key] = value
        else:
            del box[key]
        return
    there = next((i for i, r in enumerate(box) if r["id"] == key), None)
    if value is GONE:
        del box[there]
    elif there is None:
        box.insert(at, value)
    else:
        box[there] = value


class Undo:
    def __init__(self, owner: Callable[[], Any], names: Iterable[str]) -> None:
        """owner giver den, der har dataene lige nu. names er de data, der kan slettes i."""
        self.owner, self.names = owner, tuple(names)
        self.rows: dict[str, tuple[float, list[Step], bool]] = {}
        self._before: dict[str, Any] | None = None
        self._key = ""
        self._how = (KEEP, False)
        self._lock = asyncio.Lock()  # én sletning ad gangen, så ingen får en andens nøgle

    def _live(self) -> dict[str, Any]:
        owner = self.owner()
        return {name: getattr(owner, name) for name in self.names}

    def seal(self) -> None:
        """Appens changed() kalder den først, så intet af det, andre gør bagefter, kommer med."""
        before, self._before = self._before, None
        if before is None:
            return
        steps: list[Step] = []
        for name, new in self._live().items():
            _compare((), name, before[name], new, steps)
        if steps:
            self._key = secrets.token_hex(8)
            keep, whole = self._how
            self.rows[self._key] = (time.monotonic() + keep, steps, whole)
            for old in list(self.rows)[:-MOST]:
                del self.rows[old]

    def forget(self) -> None:
        """Det, der sker nu, kan alligevel ikke fortrydes."""
        self._before = None

    async def run(self, work: Awaitable[Any], keep: float = KEEP, whole: bool = False) -> Any:
        """Gør det, og læg nøglen til at fortryde ved svaret. Med whole bliver alt lagt tilbage
        eller intet. Det er til point og andet, hvor det halve ville være forkert."""
        async with self._lock:
            self._how = (keep, whole)
            self._before, self._key = deepcopy(self._live()), ""
            try:
                result = await work
                self.seal()
            finally:
                self._before = None
            if not (key := self._key):
                return result
            self._key = ""
            return {**(result if isinstance(result, dict) else {}), "undo": key}

    def use(self, key: Any) -> bool:
        """Læg det tilbage. Det, der er rettet siden, bliver ikke rørt."""
        nothing: tuple[float, list[Step], bool] = (0.0, [], False)
        until, steps, whole = self.rows.pop(key, nothing) if isinstance(key, str) else nothing
        if time.monotonic() > until:
            return False
        live, ready = self._live(), []
        for path, name, old, new, at in steps:
            box: Any = live
            for part in path:
                box = _find(box, part) if isinstance(box, dict | list) else GONE
            if not isinstance(box, dict | list):
                continue
            here = _find(box, name)
            if (here is GONE) != (new is GONE) or (new is not GONE and here != new):
                continue
            ready.append((box, name, old, at))
        if whole and len(ready) < len(steps):
            return False
        for box, name, old, at in ready:
            _put(box, name, deepcopy(old) if old is not GONE else GONE, at)
            if box is live:
                setattr(self.owner(), name, box[name])
        return bool(ready)
