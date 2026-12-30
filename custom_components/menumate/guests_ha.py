"""Gæstekort: hvad gæsterne ikke tåler, ikke kan lide, og hvad de fik sidst.

Et kort er én person eller en hel familie. Vælges det, når der planlægges gæster, holder kokken
sig fra det, de ikke tåler, og fra det, de fik de seneste gange. Selv skriver MenuMate på kortet,
hvad der kom på bordet.

``MenuMateManager`` arver fra klassen her."""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from datetime import date
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .engine.allergy import allergen_name, clean_allergies
from .engine.pantry import split_commas
from .engine.portions import MAX_GUESTS

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

MAX_CARDS = 40
MAX_NAME = 40
MAX_NOTE = 200
MAX_AVOID = 12
MAX_VISITS = 10  # så mange besøg står på kortet
LATEST = 3  # retterne fra så mange besøg bliver ikke foreslået igen


def _card(raw: dict[str, Any]) -> dict[str, Any]:
    """Et kort, som det skal se ud. Rejser en fejl, hvis der ikke er noget at læse."""
    visits = [
        {
            "date": date.fromisoformat(v["date"]).isoformat(),
            "dishes": [str(d) for d in v["dishes"]],
        }
        for v in raw.get("visits") or []
    ]
    return {
        "id": str(raw["id"]),
        "name": str(raw["name"]),
        "adults": max(0, min(MAX_GUESTS, int(raw.get("adults") or 0))),
        "children": max(0, min(MAX_GUESTS, int(raw.get("children") or 0))),
        "allergies": [str(a) for a in raw.get("allergies") or []],
        "avoid": [str(a) for a in raw.get("avoid") or []],
        "note": str(raw.get("note") or ""),
        "visits": sorted(visits, key=lambda v: v["date"], reverse=True)[:MAX_VISITS],
    }


def latest(card: dict[str, Any], day: str) -> list[dict[str, Any]]:
    """De seneste besøg, uden det på dagen selv."""
    return [v for v in card["visits"] if v["date"] != day][:LATEST]


class GuestsMixin(_Base):
    def setup_guests(self) -> None:
        self.guest_cards: list[dict[str, Any]] = []

    def load_guests(self, data: dict[str, Any]) -> None:
        self.guest_cards = []
        for raw in data.get("guest_cards") or []:
            try:
                self.guest_cards.append(_card(raw))
            except (AttributeError, KeyError, TypeError, ValueError):
                continue

    def save_guests(self) -> dict[str, Any]:
        """Skriv det, der kommer på bordet, på kortene. Kaldes, før gamle aftener bliver glemt.

        De aftener, der ikke er kommet endnu, er med. Så er de der også, hvis menuen er skiftet
        ud, næste gang der bliver gemt."""
        today = dt_util.now().date().isoformat()
        for day, row in self.parties.items():
            self._write_visit(day, row, again=day >= today)
        return {"guest_cards": self.guest_cards}

    def _write_visit(self, day: str, row: dict[str, Any], *, again: bool) -> None:
        cards = [c for c in self.guest_cards if c["id"] in (row.get("cards") or ())]
        if not cards:
            return
        main = [d.dish.name for d in self.dinners if d.day.isoformat() == day]
        sides = [e.dish.name for e in self.extras if e.id in (row.get("extras") or ())]
        if not main or day in self.skipped:
            if again:
                self.forget_visit(day, row["cards"])
            return
        visit = {"date": day, "dishes": [*main, *sides]}
        for card in cards:
            # Er dagen gået, kan forretten være ryddet væk, så da bliver det, der står, stående.
            if any(v["date"] == day for v in card["visits"]) and not again:
                continue
            others = [v for v in card["visits"] if v["date"] != day]
            card["visits"] = sorted(
                [{**visit, "dishes": list(visit["dishes"])}, *others],
                key=lambda v: v["date"],
                reverse=True,
            )[:MAX_VISITS]

    def forget_visit(self, day: str, cards: Iterable[str]) -> None:
        """Gæsterne kom ikke alligevel."""
        for card in self.guest_cards:
            if card["id"] in cards:
                card["visits"] = [v for v in card["visits"] if v["date"] != day]

    def cards(self, ids: Iterable[str]) -> list[dict[str, Any]]:
        """Kortene med de id'er eller navne."""
        found = []
        for wanted in dict.fromkeys(ids):
            key = wanted.casefold()
            card = next(
                (c for c in self.guest_cards if c["id"] == wanted or c["name"].casefold() == key),
                None,
            )
            if card is None:
                raise ServiceValidationError(self.tr("guest_unknown", name=wanted))
            if card not in found:
                found.append(card)
        return found

    async def async_save_guest(self, data: dict[str, Any]) -> dict[str, Any]:
        """Lav et kort, eller ret et. Kun det, der er sendt med, bliver ændret."""
        card_id = data.get("id")
        old = next((c for c in self.guest_cards if c["id"] == card_id), None)
        if card_id and old is None:
            raise ServiceValidationError(self.tr("guest_unknown", name=card_id))
        new = dict(old or {"adults": 1, "children": 0, "allergies": [], "avoid": [], "note": ""})
        if "name" in data or old is None:
            new["name"] = " ".join(str(data.get("name") or "").split())[:MAX_NAME].strip()
        if not new["name"]:
            raise ServiceValidationError(self.tr("guest_name"))
        same = new["name"].casefold()
        if any(c is not old and c["name"].casefold() == same for c in self.guest_cards):
            raise ServiceValidationError(self.tr("guest_exists", name=new["name"]))
        if old is None and len(self.guest_cards) >= MAX_CARDS:
            raise ServiceValidationError(self.tr("guests_full", n=MAX_CARDS))
        for key in ("adults", "children"):
            if key in data:
                new[key] = int(data[key])
        if not new["adults"] + new["children"]:
            raise ServiceValidationError(self.tr("party_guests", n=MAX_GUESTS))
        if "allergies" in data:
            found = clean_allergies({"guest": list(data["allergies"])})
            new["allergies"] = list(found.get("guest", ()))
        if "avoid" in data:
            words = [" ".join(w.split()) for t in data["avoid"] for w in split_commas(t)]
            new["avoid"] = list(dict.fromkeys(w for w in words if w))[:MAX_AVOID]
        if "note" in data:
            new["note"] = " ".join(str(data["note"]).split())[:MAX_NOTE]
        if old is None:
            new = {"id": uuid.uuid4().hex[:8], **new, "visits": []}
            self.guest_cards.append(new)
        else:
            old.update(new)
        self.guest_cards.sort(key=lambda c: c["name"].casefold())
        await self.async_save()
        self.notify()
        return {"id": new["id"]}

    async def async_remove_guest(self, card_id: str) -> None:
        self.guest_cards.remove(self.cards([card_id])[0])
        await self.async_save()
        self.notify()

    def guests_state(self) -> list[dict[str, Any]]:
        """Til kortet i Home Assistant."""
        today = dt_util.now().date().isoformat()
        return [
            {
                **{k: c[k] for k in ("id", "name", "adults", "children", "avoid", "note")},
                "allergies": [allergen_name(a, self.language) for a in c["allergies"]],
                "visits": [v for v in c["visits"] if v["date"] <= today][:LATEST],
            }
            for c in self.guest_cards
        ]
