"""Det, en tilbudskilde skal kunne. Nye kilder (fx en anden avis-tjeneste) skal kun
følge denne grænseflade; resten af MenuMate kender ikke til eTilbudsavis."""

from __future__ import annotations

from typing import Protocol

from ..geo import Location
from ..models import Business, Offer, Store


class ProviderError(Exception):
    """Kilden svarede ikke, eller svaret var ikke til at forstå."""


class OfferProvider(Protocol):
    async def list_groceries(self, location: Location) -> list[Business]:
        """Dagligvarekæder, der har aviser til området."""

    async def find_stores(
        self, location: Location, radius_km: float, business_ids: list[str]
    ) -> list[Store]:
        """Butikker inden for radius, nærmest først."""

    async def search_offers(
        self,
        location: Location,
        business_ids: list[str],
        queries: list[str],
        department: str | None,
        limit: int = 24,
        *,
        sort: str | None = None,
    ) -> dict[str, list[Offer]]:
        """Avisvarer og butikkens faste varer pr. søgeord. ``sort="unit_price_asc"`` giver de
        billigste enhedspriser først; uden ``sort`` kommer de, der passer bedst, først."""
