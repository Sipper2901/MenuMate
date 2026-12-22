"""Hvad skal over på indkøbslisten i REMA 1000-appen?

Ren kode uden netværk: hvilke linjer, i hvilket antal, og hvad der allerede står på listen.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from .lists import Row
from .rema import ID_PREFIX, is_rema

MAX_AMOUNT = 99


@dataclass(frozen=True, slots=True)
class Line:
    name: str
    amount: int = 1
    product_id: int | None = None  # REMA's varenummer; None = fritekst

    @property
    def key(self) -> str:
        return str(self.product_id) if self.product_id else self.name.casefold()


def _line(row: Row) -> Line:
    item = row.item
    offer = item.offer_id if item is not None and is_rema(item.store or "") else None
    if item is not None and offer and offer.startswith(ID_PREFIX):
        number = offer.removeprefix(ID_PREFIX)
        pieces = item.packages
        if pieces is None and item.unit == "stk":
            pieces = math.ceil(item.bought_amount or item.amount or 1)
        # Løsvægt i kg har intet antal: så er teksten "800 g kartofler" mere hjælp end 1 stk.
        if number.isdigit() and pieces:
            name = item.offer_name or item.name
            return Line(name, max(1, min(int(pieces), MAX_AMOUNT)), int(number))
    return Line(item.display if item is not None else row.text)


def wanted(rows: Iterable[Row], done: Iterable[str], *, everything: bool = False) -> list[Line]:
    """Det, der ikke er krydset af. Uden ``everything`` kun REMA's varer og dem uden butik."""
    skip = set(done)
    found: dict[str, Line] = {}
    for row in rows:
        if row.key in skip or (row.item is not None and row.item.covered_by_pantry):
            continue
        if not everything and row.store and not is_rema(row.store):
            continue
        line = _line(row)
        old = found.get(line.key)
        if old is not None and line.product_id:
            line = Line(line.name, min(old.amount + line.amount, MAX_AMOUNT), line.product_id)
        found[line.key] = line
    return list(found.values())


@dataclass(frozen=True, slots=True)
class Change:
    line: Line
    item_id: int | None = None  # linjen, der skal rettes; None = en ny linje


def _count(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def changes(
    lines: Iterable[Line], present: Iterable[Mapping[str, Any]], sent: Iterable[str] = ()
) -> list[Change]:
    """Hvad skal ændres på REMA's liste? Der slettes aldrig noget, og intet bliver dobbelt.

    ``sent`` er det, der allerede er sendt fra denne menu. Er det krydset af i REMA-appen, er det
    købt, og så skal det ikke tilbage på listen."""
    there: dict[str, Mapping[str, Any]] = {}
    for item in present:
        key = str(item.get("store_item_id") or str(item.get("name") or "").casefold())
        if key not in there or there[key].get("bought"):
            there[key] = item
    already = set(sent)
    found = []
    for line in lines:
        item = there.get(line.key)
        if item is None or not item.get("id"):
            found.append(Change(line))
        elif item.get("bought"):
            if line.key not in already:
                found.append(Change(line, int(item["id"])))
        elif _count(item.get("amount")) < line.amount:
            found.append(Change(line, int(item["id"])))
    return found
