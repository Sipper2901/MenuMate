"""Sted og afstand: hvilke butikker ligger inden for radius?"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .models import Business, Store

# Netbutikker har ingen fysisk butik i nærheden. De er kun med, hvis man beder om det.
ONLINE_BUSINESS_NAMES = frozenset({"nemlig", "nemlig.com", "motatos", "motatos.dk"})


@dataclass(frozen=True, slots=True)
class Location:
    """Hvor man bor: enten en by/postnummer eller koordinater (eller begge)."""

    near: str | None = None
    latitude: float | None = None
    longitude: float | None = None

    def __post_init__(self) -> None:
        has_text = bool(self.near and self.near.strip())
        has_coords = self.latitude is not None and self.longitude is not None
        if not has_text and not has_coords:
            raise ValueError("Angiv en by, et postnummer eller koordinater")

    @property
    def has_coordinates(self) -> bool:
        return self.latitude is not None and self.longitude is not None

    @property
    def label(self) -> str:
        if self.near and self.near.strip():
            return self.near.strip()
        return f"{self.latitude:.4f}, {self.longitude:.4f}"


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Afstand i luftlinje mellem to punkter i kilometer."""
    radius = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = phi2 - phi1
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def distance_km(location: Location, store: Store) -> float | None:
    """Afstand fra boligen til en butik, hvis begge har koordinater."""
    if not location.has_coordinates or store.latitude is None or store.longitude is None:
        return None
    assert location.latitude is not None
    assert location.longitude is not None
    return haversine_km(location.latitude, location.longitude, store.latitude, store.longitude)


@dataclass(frozen=True, slots=True)
class NearbyChain:
    """En butikskæde, som har en butik inden for radius."""

    business: Business
    nearest_store: Store | None
    distance_km: float | None
    is_online: bool = False


def is_online(business: Business) -> bool:
    return business.name.strip().lower() in ONLINE_BUSINESS_NAMES


def nearby_chains(
    location: Location,
    groceries: list[Business],
    stores: list[Store],
    radius_km: float,
    *,
    include_online: bool = False,
) -> list[NearbyChain]:
    """Find de dagligvarekæder, der har en butik inden for radius.

    ``stores`` er allerede hentet nærmest først. Når vi har koordinater, kontrollerer
    vi selv afstanden, så resultatet ikke afhænger af kildens radius-regler.
    """
    grocery_ids = {b.id: b for b in groceries}
    best: dict[str, tuple[Store, float | None]] = {}
    for store in stores:
        if store.business_id not in grocery_ids:
            continue
        dist = distance_km(location, store)
        if dist is not None and dist > radius_km:
            continue
        current = best.get(store.business_id)
        if current is None or (dist is not None and (current[1] is None or dist < current[1])):
            best[store.business_id] = (store, dist)

    chains: list[NearbyChain] = []
    for business_id, (store, dist) in best.items():
        chains.append(NearbyChain(grocery_ids[business_id], store, dist))
    if include_online:
        for business in groceries:
            if is_online(business) and business.id not in best:
                chains.append(NearbyChain(business, None, None, is_online=True))

    chains.sort(key=lambda c: (c.distance_km is None, c.distance_km or 0.0, c.business.name))
    return chains
