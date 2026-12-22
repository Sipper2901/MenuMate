"""Feedback til kokken, og køb af egne varer i økonomien.

``MenuMateManager`` arver fra klasserne her. Motoren ligger i ``engine/feedback.py``."""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .engine.budget import Purchase
from .engine.feedback import MAX_COMMENT, clean_tags, prompt_lines, state
from .engine.history import same_dish
from .engine.lists import Row
from .engine.ownprice import read

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

UNDO_DAYS = 7  # så længe kan et kryds ved en egen vare fjernes, så købet også glemmes


class FeedbackMixin(_Base):
    def feedback_lines(self) -> tuple[str, ...]:
        return prompt_lines(self.history, dt_util.now().date(), self.language)

    async def async_dish_feedback(
        self, dish: str | None, tags: list[str], comment: str | None = None
    ) -> str:
        """Fortæl kokken, hvordan retten var. Tomme felter sletter det, der stod."""
        today = dt_util.now().date()
        if not dish:
            current = self.current_dinner(today)
            if current is None:
                raise ServiceValidationError(self.tr("no_dish_to_rate"))
            dish = current.dish.name
        planned = next((d for d in self.dinners if same_dish(d.dish.name, dish)), None)
        name = planned.dish.name if planned else dish
        known = self.history.feedback_for(name)
        if planned is None and known is None and self.history.latest_for(name) is None:
            raise ServiceValidationError(self.tr("feedback_unknown", dish=name))
        text = known.comment if known and comment is None else " ".join((comment or "").split())
        self.history.give_feedback(
            name,
            clean_tags(tags),
            text[:MAX_COMMENT],
            today,
            served_on=planned.day if planned else None,
        )
        await self.async_save()
        self.notify()
        return name

    def feedback_state(self) -> list[dict[str, Any]]:
        return state(self.history, dt_util.now().date())

    def dish_feedback(self, dish: str) -> dict[str, Any]:
        entry = self.history.feedback_for(dish)
        return {
            "tags": list(entry.tags) if entry else [],
            "comment": entry.comment if entry else "",
        }


class OwnPurchaseMixin(_Base):
    """Varer, I selv har skrevet på, tæller med i økonomien, når de krydses af."""

    @staticmethod
    def _own_purchase_id(key: str, day: date) -> str:
        # Dagen er med, så den samme vare kan købes igen i næste uge.
        return f"own|{key}|{day.isoformat()}"

    def record_own_purchase(self, row: Row, day: date | None = None) -> None:
        paid = self.paid.get(row.key)
        found = self.own_price(row)
        amount = paid if paid is not None else found.get("price") or found.get("guess")
        if not amount:
            return
        day = day or dt_util.now().date()
        want = read(self.shown_text(row))
        receipt = self.claim_line(want.name, row.key) if want else ""
        self.ledger.record_purchase(
            Purchase(
                id=self._own_purchase_id(row.key, day),
                day=day,
                name=row.text,
                amount=float(amount),
                store=row.store,
                estimated=paid is None and not found.get("price"),
                product=want.name if want else "",
                qty=want.amount or (want.packs if want.packs > 1 else None) if want else None,
                unit=want.unit or "stk" if want else None,
                receipt=receipt,
            )
        )

    def forget_own_purchase(self, key: str, days: int = UNDO_DAYS) -> date | None:
        """Krydset er fjernet. Returnerer dagen, købet stod på."""
        self.release_line(key)
        today = dt_util.now().date()
        for back in range(days + 1):
            day = today - timedelta(days=back)
            if self.ledger.forget_purchase(self._own_purchase_id(key, day)):
                return day
        return None

    def external_ticked(self, before: list[Row], done: set[str], opened: set[str]) -> bool:
        """Varer, der er krydset af eller åbnet igen på jeres egen liste uden for MenuMate."""
        count = len(self.ledger.purchases)
        for row in before:
            if row.uid in done and row.key not in self.checked:
                self.record_own_purchase(row)
        changed = len(self.ledger.purchases) != count
        for uid in opened:
            # Kun i dag: åbnes varen igen i næste uge, skal den købes på ny.
            changed |= self.forget_own_purchase(f"ext:{uid}", 0) is not None
        return changed
