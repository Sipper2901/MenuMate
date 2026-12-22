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
from .stores import same_store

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
    auto: bool = False  # egen vare uden valgt butik: MenuMate vælger

    @property
    def pending(self) -> bool:
        """Venter på at få en butik."""
        return self.auto and not self.store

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


_STORE_SUFFIX = re.compile(r"^(?P<text>.*\S)\s*\((?P<store>[^()]+)\)\s*$")


def split_store(text: str, stores: Iterable[str]) -> tuple[str | None, str]:
    """En vare fra den anden liste, der slutter på "(butik)": hvilken af ``stores`` er det?

    Returnerer (butik eller None, teksten uden butik)."""
    match = _STORE_SUFFIX.match(text.strip())
    if not match:
        return None, text
    wanted = match.group("store")
    for store in stores:
        if same_store(wanted, store):
            return store, match.group("text")
    return None, text


_MENUMATE_LINE = re.compile(
    r"^(?:\d+\s*×\s*)?\d+(?:[.,]\d+)?\s*(?:g|kg|ml|dl|l|stk|pcs)\s+\S.*\([^()]+\)$|^[¼½¾]\s*(?:stk|pcs)\s",
    re.IGNORECASE,
)


def looks_like_ours(text: str, chains: Iterable[str]) -> bool:
    """Ligner en vare på den anden liste en, MenuMate selv har skrevet ("520 g broccoli (Lidl)")?

    Bruges til at rydde op i varer, MenuMate har mistet styr på (fx fra en tidligere menu)."""
    text = text.strip()
    if not _MENUMATE_LINE.match(text):
        return False
    match = _STORE_SUFFIX.match(text)
    return bool(match) and any(same_store(match.group("store"), c) for c in chains)


def build_rows(
    items: Iterable[ShoppingItem],
    *,
    removed: Iterable[str] = (),
    manual: Iterable[str] = (),
    manual_stores: Mapping[str, str] | None = None,
    external: Iterable[tuple[str, str]] = (),
    main_store: str | None = None,
    order: tuple[str, ...] = DEFAULT_ORDER,
    stores: Iterable[str] = (),
    placed: Mapping[str, str] | None = None,
) -> list[Row]:
    """Alle rækker, sorteret: først hovedbutikken, så de andre butikker, og i hver butik fra
    starten af butikken til kassen."""
    gone = set(removed)
    by_manual = manual_stores or {}
    default = main_store or ""
    rows: list[Row] = []
    used: set[str] = set()

    def unique(key: str, unit: str | None) -> str:
        # Samme vare to gange (fx i to enheder) må aldrig dele nøgle: så forveksles de, når de
        # krydses af eller skrives over på den anden liste.
        base = key if key not in used else f"{key}|{unit or ''}"
        candidate, n = base, 2
        while candidate in used:
            candidate, n = f"{base}#{n}", n + 1
        used.add(candidate)
        return candidate

    for item in items:
        if item.covered_by_pantry:
            continue
        key = unique(item_key(item), item.unit)
        if key in gone:
            continue
        rows.append(Row(key, item.display, item.store or default, item.aisle or "", item))
    # Egne varer uden butik venter, til I siger, at listen er færdig: så er butikken i ``placed``.
    done = placed or {}
    for text in manual:
        key = manual_key(text)
        own = by_manual.get(key)
        store = own or done.get(normalise_name(text), "")
        rows.append(Row(unique(key, None), text, store, classify(text), auto=not own))
    # Butikker, som en vare fra den anden liste må sorteres ind under: dem på menuen og de faste.
    known = sorted({r.store for r in rows if r.store} | ({default} if default else set()))
    known += [s for s in stores if s and not any(same_store(s, k) for k in known)]
    for uid, text in external:
        own, plain = split_store(text, known)
        store = own or done.get(normalise_name(text), "")
        rows.append(Row(external_key(uid), text, store, classify(plain), uid=uid, auto=not own))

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
