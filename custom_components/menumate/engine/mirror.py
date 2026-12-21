"""Spejling af MenuMates varer over på en anden to-do-liste (fx din almindelige indkøbsliste).

Ren Python uden Home Assistant. MenuMate husker for hver vare, den har skrevet, hvilket id
varen fik på den anden liste, og hvilken tekst og status den havde, da MenuMate sidst så den.
Ud fra det kan man se, hvem der har ændret hvad:

- Har varen en anden status på listen end sidst, er den krydset af (eller fra) dér, og det
  føres over til MenuMate.
- Ellers er det MenuMates status, der gælder, og den skrives over på listen.
- Er varen væk fra listen, er den slettet dér, og så fjernes den også i MenuMate.
- Varer, MenuMate ikke længere har (fx efter en ny menu), slettes fra listen.

Varer på listen, som MenuMate ikke selv har skrevet, rører spejlingen ikke.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ListItem:
    """En vare på den anden liste, som Home Assistant returnerer den."""

    uid: str
    summary: str
    done: bool


@dataclass
class Mirrored:
    """Det, MenuMate sidst skrev eller så for en vare på den anden liste."""

    uid: str
    text: str
    done: bool

    def to_dict(self) -> dict[str, Any]:
        return {"uid": self.uid, "text": self.text, "done": self.done}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Mirrored:
        return cls(str(data["uid"]), str(data.get("text", "")), bool(data.get("done", False)))


@dataclass
class Wanted:
    """En vare, MenuMate gerne vil have på den anden liste."""

    key: str
    text: str
    done: bool


@dataclass
class MirrorPlan:
    """Hvad der skal ske, for at de to lister passer sammen."""

    checked: set[str] = field(default_factory=set)  # krydset af på listen -> kryds af i MenuMate
    unchecked: set[str] = field(default_factory=set)  # krydset fra på listen
    deleted: set[str] = field(default_factory=set)  # slettet på listen -> fjern i MenuMate
    add: list[Wanted] = field(default_factory=list)
    update: list[tuple[str, str, Wanted]] = field(default_factory=list)  # (nøgle, uid, ønsket)
    remove: list[tuple[str, str]] = field(default_factory=list)  # (nøgle, uid)

    @property
    def inbound(self) -> bool:
        """Er der ændringer fra listen, som MenuMate skal føre over?"""
        return bool(self.checked or self.unchecked or self.deleted)

    @property
    def outbound(self) -> bool:
        return bool(self.add or self.update or self.remove)


def mirror_text(text: str, store: str, offer: str = "") -> str:
    """Teksten på den anden liste: varen og, i parentes, butikken og hvornår tilbuddet slutter,
    fx "500 g hakket oksekød (REMA 1000, tilbud t.o.m. tor. 24.12)"."""
    text = text.strip()
    extra = ", ".join(p for p in (store, offer) if p)
    return f"{text} ({extra})" if extra else text


def foreign_items(items: Iterable[ListItem], mirror: Mapping[str, Mirrored]) -> list[ListItem]:
    """Varerne på listen, som MenuMate ikke selv har skrevet."""
    own = {m.uid for m in mirror.values()}
    return [i for i in items if i.uid not in own]


def inbound_changes(
    items: Iterable[ListItem], mirror: Mapping[str, Mirrored]
) -> tuple[set[str], set[str], set[str]]:
    """Hvad der er ændret på listen siden sidst: (krydset af, krydset fra, slettet)."""
    current = {i.uid: i for i in items}
    checked: set[str] = set()
    unchecked: set[str] = set()
    deleted: set[str] = set()
    for key, seen in mirror.items():
        item = current.get(seen.uid)
        if item is None:
            deleted.add(key)
        elif item.done != seen.done:
            (checked if item.done else unchecked).add(key)
    return checked, unchecked, deleted


def plan_mirror(
    wanted: Iterable[Wanted], mirror: Mapping[str, Mirrored], items: Iterable[ListItem]
) -> MirrorPlan:
    """Sammenlign det, MenuMate vil have på listen, med det, der står der nu.

    ``wanted`` skal allerede have taget højde for ændringerne fra listen (se
    ``inbound_changes``), så en vare, der lige er krydset af på listen, også er krydset af her.
    """
    current = {i.uid: i for i in items}
    plan = MirrorPlan()
    plan.checked, plan.unchecked, plan.deleted = inbound_changes(current.values(), mirror)
    wanted_keys: set[str] = set()
    for want in wanted:
        if want.key in plan.deleted:
            continue  # slettet på listen: skal ikke skrives igen
        wanted_keys.add(want.key)
        seen = mirror.get(want.key)
        item = current.get(seen.uid) if seen else None
        if seen is None or item is None:
            plan.add.append(want)
        elif item.summary != want.text or item.done != want.done:
            plan.update.append((want.key, seen.uid, want))
    for key, seen in mirror.items():
        if key not in wanted_keys and key not in plan.deleted and seen.uid in current:
            plan.remove.append((key, seen.uid))
    return plan


def claim_new_items(
    added: Iterable[Wanted], items: Iterable[ListItem], taken: Iterable[str]
) -> dict[str, Mirrored]:
    """Find de varer, MenuMate lige har lagt på listen, så deres id kan huskes.

    Home Assistant fortæller ikke, hvilket id en ny vare får, så den findes på teksten blandt
    de varer, der ikke allerede er kendt. Står den samme tekst der flere gange, tages den nyeste
    (den sidste på listen) først.
    """
    used = set(taken)
    pool = [i for i in items if i.uid not in used]
    found: dict[str, Mirrored] = {}
    for want in added:
        for item in reversed(pool):
            if item.uid not in used and item.summary == want.text:
                used.add(item.uid)
                found[want.key] = Mirrored(item.uid, want.text, item.done)
                break
    return found
