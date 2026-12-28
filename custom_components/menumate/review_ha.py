"""Home Assistant-delen af «Gennemgå med AI». ``MenuMateManager`` arver fra klassen her."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .engine.ingredients import normalise_name
from .engine.ownprice import read
from .engine.review import (
    OwnItem,
    Suggestion,
    review_list,
    swap_item,
    swap_text,
    undo_swap,
)
from .engine.shopping import ShoppingItem

if TYPE_CHECKING:
    from .engine.lists import Row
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
        own = self._own_items()
        if not own and not self.shopping.to_buy:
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
                own=own,
            )

        self.suggestions = await self._locked(work)
        self.reviewed_at = dt_util.now().isoformat()
        await self.async_save()
        self.notify()
        return self.suggestions

    def _own_items(self) -> list[OwnItem]:
        """Jeres egne varer, der ikke er krydset af, med det, der er fundet i butikken."""
        found = []
        for row in self.rows():
            if row.item is not None or row.key in self.checked:
                continue
            _, plain = self._own_key(row)
            own = self.own_price(row)
            want = read(plain)
            if want is None:
                continue
            item = ShoppingItem(
                name=own.get("spelled") or want.name,
                amount=want.amount,
                unit=want.unit,
                display=own.get("text") or plain,
                aisle=row.aisle,
                store=row.store or None,
                price=own.get("price"),
                guess=own.get("guess"),
                offer_id=own.get("offer_id") or None,
                offer_name=own.get("product") or None,
                price_unit=own.get("per"),
            )
            found.append(OwnItem(row.key, plain, item, own.get("each")))
        return found

    async def _answer_own(self, found: Suggestion) -> None:
        """Ja til et forslag om en af jeres egne varer."""
        row = next((r for r in self.rows() if r.key == found.key), None)
        if row is None:
            raise ServiceValidationError(self.tr("review_gone"))
        if found.kind == "same":
            await self.async_remove_rows([row.key])
            return
        key, plain = self._own_key(row)
        want = read(plain)
        name = self.own_price(row).get("spelled") or (want.name if want else plain)
        if found.kind == "cheaper":
            await self._swap_own(row, swap_text(plain, name, found.to))
            return
        before = self.own_prices.get(key)
        blocked = dict(self.blocked)
        if found.kind == "wrong":
            word = normalise_name(name)
            self.blocked[word] = [*self.blocked.get(word, []), found.offer_id][-MAX_BLOCKED:]
            self.own_prices[key] = {**(before or {}), "day": ""}
        else:  # søg på det rigtige navn næste gang også
            self.own_prices[key] = {**(before or {}), "spelled": found.to, "day": ""}
        if not await self.async_find_own_prices():
            self.blocked = blocked
            if before is not None:
                self.own_prices[key] = before
            raise ServiceValidationError(self.tr("own_failed"))

    async def _swap_own(self, row: Row, text: str) -> None:
        if row.uid:  # varen står på jeres egen liste, så den rettes dér
            entity = self.external_entity
            shown = f"{text} ({row.store})" if row.store and not row.auto else text
            data = {"entity_id": entity, "item": row.uid, "rename": shown}
            if entity is None or not await self._call_external("update_item", data):
                raise ServiceValidationError(self.tr("review_gone"))
            self.renamed.pop(row.uid, None)
            self.external_items = [
                (uid, shown if uid == row.uid else old) for uid, old in self.external_items
            ]
        else:
            await self.async_rename_own(row.key, text, False)
        if row.auto and row.store:  # den bliver i den butik, den var fordelt til
            self.placed[normalise_name(text)] = row.store
        self.schedule_own_prices()

    async def async_answer_suggestion(self, suggestion_id: str, accept: bool) -> None:
        found = next((s for s in self.suggestions if s.id == suggestion_id), None)
        if found is None:
            raise ServiceValidationError(self.tr("review_gone"))
        if not accept:
            self.suggestions = [s for s in self.suggestions if s.id != suggestion_id]
            await self.async_save()
            self.notify()
            return
        if found.key:
            await self._answer_own(found)
            await self._drop_answered(suggestion_id)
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
        await self._drop_answered(suggestion_id)

    async def _drop_answered(self, suggestion_id: str) -> None:
        """Forslag om en vare, der ikke er på listen mere, giver ikke mening."""
        names = {normalise_name(i.name) for i in self.shopping.to_buy}
        keys = {r.key for r in self.rows()}
        self.suggestions = [
            s
            for s in self.suggestions
            if s.id != suggestion_id
            and (s.key in keys if s.key else normalise_name(s.item) in names)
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
