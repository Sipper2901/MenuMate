"""Home Assistant-delen af «Gennemgå med AI». ``MenuMateManager`` arver fra klassen her."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .engine.ingredients import normalise_name
from .engine.review import Suggestion, review_list, swap_item, undo_swap

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

MAX_BLOCKED = 20  # varer pr. ingrediens, der er sagt nej til
MAX_NAMES = 200


class ReviewMixin(_Base):
    def setup_review(self) -> None:
        self.suggestions: list[Suggestion] = []
        self.reviewed_at: str | None = None
        self.blocked: dict[str, list[str]] = {}  # ingrediens -> varer, der ikke er den rigtige
        self.search_as: dict[str, str] = {}  # ingrediens -> det navn, den findes under

    def load_review(self, data: dict[str, Any]) -> None:
        self.suggestions = []
        for raw in data.get("suggestions") or []:
            try:
                self.suggestions.append(Suggestion.from_dict(raw))
            except (AttributeError, KeyError, TypeError):
                continue
        self.reviewed_at = data.get("reviewed_at")
        self.blocked = {str(k): [str(x) for x in v] for k, v in (data.get("blocked") or {}).items()}
        self.search_as = {str(k): str(v) for k, v in (data.get("search_as") or {}).items()}

    def save_review(self) -> dict[str, Any]:
        return {
            "suggestions": [s.to_dict() for s in self.suggestions],
            "reviewed_at": self.reviewed_at,
            "blocked": self.blocked,
            "search_as": self.search_as,
        }

    async def async_review_list(self) -> list[Suggestion]:
        """Lad AI'en læse listen igennem. Den foreslår kun; intet på listen ændres."""
        if not self.dinners or not self.shopping.to_buy:
            raise ServiceValidationError(self.tr("review_empty"))
        today = dt_util.now().date()

        async def work() -> list[Suggestion]:
            return await review_list(
                ask=self.ask_ai,
                provider=self.provider(),
                location=self.location,
                settings=self.settings_on(d.day for d in self.dinners),
                today=today,
                dinners=self.dinners,
                shopping=self.shopping,
                prices=self._price_book(today),
                shelves=self.shelves,
            )

        self.suggestions = await self._locked(work)
        self.reviewed_at = dt_util.now().isoformat()
        await self.async_save()
        self.notify()
        return self.suggestions

    async def async_answer_suggestion(self, suggestion_id: str, accept: bool) -> None:
        found = next((s for s in self.suggestions if s.id == suggestion_id), None)
        if found is None:
            raise ServiceValidationError(self.tr("review_gone"))
        if not accept:
            self.suggestions = [s for s in self.suggestions if s.id != suggestion_id]
            await self.async_save()
            self.notify()
            return
        key = normalise_name(found.item)
        blocked, search = dict(self.blocked), dict(self.search_as)
        dinners = self.dinners
        if found.kind == "wrong":
            self.blocked[key] = [*self.blocked.get(key, []), found.offer_id][-MAX_BLOCKED:]
        elif found.kind == "search":
            self.search_as[key] = found.to
            self.search_as = dict(list(self.search_as.items())[-MAX_NAMES:])
        else:
            dinners = [
                replace(d, dish=swap_item(d.dish, found.item, found.to)) for d in self.dinners
            ]
        try:
            await self._refresh(dinners)
        except Exception:
            self.blocked, self.search_as = blocked, search
            raise
        # Forslag om en vare, der ikke er på listen mere, giver ikke mening.
        names = {normalise_name(i.name) for i in self.shopping.to_buy}
        self.suggestions = [
            s for s in self.suggestions if s.id != suggestion_id and normalise_name(s.item) in names
        ]
        await self.async_save()
        self.notify()

    async def async_undo_swap(self, item: str) -> None:
        """Tilbage til den vare, kokken først tænkte på."""
        if normalise_name(item) not in self.first_thoughts():
            raise ServiceValidationError(self.tr("review_no_swap", item=item))
        await self._refresh([replace(d, dish=undo_swap(d.dish, item)) for d in self.dinners])

    def first_thoughts(self) -> dict[str, str]:
        """Vare på listen -> det, kokken først tænkte på."""
        found: dict[str, list[str]] = {}
        for dinner in self.dinners:
            for i in dinner.dish.ingredients:
                if i.was and not dinner.is_leftovers:
                    names = found.setdefault(normalise_name(i.match_name), [])
                    if i.was not in names:
                        names.append(i.was)
        return {k: ", ".join(v) for k, v in found.items()}

    def review_state(self) -> dict[str, Any]:
        return {
            "suggestions": [s.to_dict() for s in self.suggestions],
            "reviewed_at": self.reviewed_at,
        }
