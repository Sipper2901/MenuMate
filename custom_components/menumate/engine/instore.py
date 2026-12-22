"""Besked i butikken: hvilken butik står man i, og hvad mangler på listen?

Ren kode uden netværk. Positionen sammenlignes her med en liste over butikker, der er hentet på
forhånd, så ingen andre får at vide, hvor I er.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from .geo import haversine_km
from .i18n import msg
from .lists import Row
from .models import Store
from .stores import same_store

NEAR_M = 100  # så tæt på butikkens punkt ...
MAX_ACCURACY_M = 100  # ... plus telefonens unøjagtighed, men højst så meget
MAX_ZONE_M = 400  # en zone, der er større (fx en hel by), siger ikke, at man er i en butik
MAX_ROWS = 25
# Har aviser med dagligvarer, men man handler ikke ugens mad dér
NOT_SHOPS = frozenset({"ok", "ok plus", "circle k", "7-eleven", "shell", "q8", "uno-x", "ingo"})


@dataclass(frozen=True, slots=True)
class Place:
    id: str
    chain: str
    label: str
    latitude: float
    longitude: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "chain": self.chain,
            "label": self.label,
            "latitude": self.latitude,
            "longitude": self.longitude,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Place:
        return cls(
            str(data["id"]),
            str(data["chain"]),
            str(data["label"]),
            float(data["latitude"]),
            float(data["longitude"]),
        )


def is_shop(chain: str) -> bool:
    return chain.strip().casefold() not in NOT_SHOPS


def places(stores: Iterable[Store]) -> list[Place]:
    found: dict[str, Place] = {}
    for s in stores:
        if s.latitude is None or s.longitude is None or not is_shop(s.business_name):
            continue
        found[s.id] = Place(s.id, s.business_name, s.label, s.latitude, s.longitude)
    return list(found.values())


def meters(place: Place, latitude: float, longitude: float) -> float:
    return haversine_km(latitude, longitude, place.latitude, place.longitude) * 1000


def nearest(
    shops: Iterable[Place], latitude: float, longitude: float
) -> tuple[Place, float] | None:
    ranked = [(p, meters(p, latitude, longitude)) for p in shops]
    return min(ranked, key=lambda x: x[1], default=None)


def shops_here(
    shops: Iterable[Place],
    latitude: float,
    longitude: float,
    accuracy: float = 0,
    zones: Iterable[tuple[float, float, float]] = (),
) -> list[Place]:
    """Butikkerne, man står ved, den nærmeste først.

    ``zones`` er de zoner, man er i: (bredde, længde, radius). En lille zone om en eller flere
    butikker tæller, også når telefonens punkt ligger lidt ved siden af."""
    shops = list(shops)
    limit = NEAR_M + min(max(accuracy or 0, 0), MAX_ACCURACY_M)
    found = {p.id: p for p in shops if meters(p, latitude, longitude) <= limit}
    for lat, lon, radius in zones:
        if radius <= MAX_ZONE_M:
            found.update({p.id: p for p in shops if meters(p, lat, lon) <= radius + 50})
    return sorted(found.values(), key=lambda p: meters(p, latitude, longitude))


def _bullets(rows: list[Row], language: str) -> list[str]:
    lines = [f"• {r.text}" for r in rows[:MAX_ROWS]]
    if len(rows) > MAX_ROWS:
        lines.append(msg(language, "change_more", n=len(rows) - MAX_ROWS))
    return lines


def message(
    here: list[Place], rows: list[Row], *, budget_left: float | None = None, language: str = "da"
) -> str | None:
    """Teksten til telefonen. ``rows`` er det, der ikke er købt. None, når intet mangler."""
    if not rows or not here:
        return None
    chains = list(dict.fromkeys(p.chain for p in here))
    mine = [r for r in rows if not r.store or any(same_store(r.store, c) for c in chains)]
    lines: list[str] = []
    if mine:
        lines += _bullets(mine, language)
        others: dict[str, int] = {}
        for row in rows:
            if row not in mine:
                others[row.store] = others.get(row.store, 0) + 1
        if others:
            text = ", ".join(f"{store} ({n})" for store, n in others.items())
            lines.append(msg(language, "store_others", stores=text))
    else:
        planned = ", ".join(dict.fromkeys(r.store for r in rows))
        lines.append(msg(language, "store_not_here", store=" / ".join(chains), planned=planned))
        lines += _bullets(rows, language)
    if budget_left is not None:
        lines.append(msg(language, "store_budget", amount=f"{budget_left:.0f}"))
    return "\n".join(lines)
