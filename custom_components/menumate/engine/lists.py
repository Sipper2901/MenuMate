"""Rækkerne på indkøbslisterne: én liste pr. butik, sorteret efter gangen i butikken.

Rækkerne kommer fra tre steder: varerne fra menuen, ting man selv har lagt på listen, og ting fra
en anden to-do-liste (fx den almindelige indkøbsliste). Alt samles her, så HA-laget kun skal
vise det.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from .aisles import DEFAULT_ORDER, classify, position
from .ingredients import normalise_name
from .matcher import collapse
from .shopping import ShoppingItem

MANUAL_PREFIX = "manual:"
EXTERNAL_PREFIX = "ext:"


@dataclass(frozen=True, slots=True)
class Row:
    key: str  # stabil nøgle, som afkrydsning og sletning husker
    text: str  # det, der står på listen
    store: str  # butikkens navn, tom hvis listen ikke er delt op på butikker
    aisle: str
    item: ShoppingItem | None = None  # varen fra menuen, hvis det er en
    uid: str | None = None  # id i den anden liste, hvis det er en vare derfra

    @property
    def is_manual(self) -> bool:
        return self.key.startswith(MANUAL_PREFIX)

    @property
    def is_external(self) -> bool:
        return self.key.startswith(EXTERNAL_PREFIX)


def item_key(item: ShoppingItem) -> str:
    return normalise_name(item.name)


def manual_key(text: str) -> str:
    return f"{MANUAL_PREFIX}{normalise_name(text)}"


def external_key(uid: str) -> str:
    return f"{EXTERNAL_PREFIX}{uid}"


_DANISH = str.maketrans({"æ": "ae", "ø": "oe", "å": "aa"})


def slug(store: str) -> str:
    """Et navn, der kan bruges i et entitets-id: "REMA 1000" -> "rema_1000", "føtex" -> "foetex"."""
    text = unicodedata.normalize("NFKD", store.casefold().translate(_DANISH))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_") or "store"


def build_rows(
    items: Iterable[ShoppingItem],
    *,
    removed: Iterable[str] = (),
    manual: Iterable[str] = (),
    manual_stores: Mapping[str, str] | None = None,
    external: Iterable[tuple[str, str]] = (),
    main_store: str | None = None,
    order: tuple[str, ...] = DEFAULT_ORDER,
) -> list[Row]:
    """Alle rækker, sorteret: først hovedbutikken, så de andre butikker, og i hver butik fra
    starten af butikken til kassen."""
    gone = set(removed)
    stores = manual_stores or {}
    default = main_store or ""
    rows: list[Row] = []
    for item in items:
        key = item_key(item)
        if key in gone or item.covered_by_pantry:
            continue
        rows.append(Row(key, item.display, item.store or default, item.aisle or "", item))
    for text in manual:
        key = manual_key(text)
        rows.append(Row(key, text, stores.get(key) or default, classify(text)))
    for uid, text in external:
        rows.append(Row(external_key(uid), text, default, classify(text), uid=uid))

    names = sorted({r.store for r in rows}, key=lambda s: (s != default, s.casefold()))
    rank = {name: i for i, name in enumerate(names)}
    rows.sort(
        key=lambda r: (
            rank[r.store],
            position(r.aisle or classify(r.text), order),
            collapse(r.text),
        )
    )
    return rows


def group_by_store(rows: Iterable[Row]) -> dict[str, list[Row]]:
    groups: dict[str, list[Row]] = {}
    for row in rows:
        groups.setdefault(row.store, []).append(row)
    return groups
