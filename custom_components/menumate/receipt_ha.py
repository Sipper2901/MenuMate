"""Kvitteringer fra billeder: læs dem, sæt varerne på lageret, og husk, hvad der er købt.

``MenuMateManager`` arver fra klassen her. Motoren ligger i ``engine/receipt.py`` og
``engine/purchases.py``."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util

from .engine.budget import KEEP_DAYS, SAME_TRIP_DAYS, Purchase, Receipt
from .engine.ingredients import is_staple
from .engine.ownprice import read
from .engine.pantry import Use, consume
from .engine.purchases import CHUNK, Bought, overview, sort_lines, sort_prompt
from .engine.receipt import ReceiptLine, match_lines, parse_receipt, receipt_prompt
from .engine.service import PlanError
from .engine.stores import same_store

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

_LOGGER = logging.getLogger(__name__)
LINK_DAYS = 7  # så længe efter krydset kan et køb høre til en kvittering


class ReceiptMixin(_Base):
    def setup_receipts(self) -> None:
        self._receipt_lock = asyncio.Lock()
        self._known_lines: set[int] = set()  # linjer, hvis pris listen kender
        self.receipt_job: dict[str, Any] | None = None

    def _receipt_step(self, state: str, text: str) -> None:
        """Vis på kortet, hvor langt den er. Svaret kan også ses, hvis appen har været lukket."""
        self.receipt_job = {"state": state, "text": text, "at": dt_util.now().isoformat()}
        self._push()

    def receipt_status(self) -> dict[str, Any] | None:
        """Et færdigt svar vises resten af dagen, så det ikke står der for altid."""
        job = self.receipt_job
        if job and job["state"] in ("done", "failed"):
            return job if job["at"][:10] == dt_util.now().date().isoformat() else None
        return job

    async def async_read_receipt(
        self, images: str | list[str], *, store: str | None = None, remove_image: bool = True
    ) -> dict[str, Any]:
        """Læs en kvittering fra et billede med AI-opgaven (kræver en model, der kan se billeder).

        Flere billeder er dele af den samme kvittering, fx skærmbilleder fra butikkens app.

        Totalen bliver en kvittering, linjerne bliver varer med mængde og kategori, og maden
        lægges på lageret. Linjer, der sikkert passer til en vare på listen, bliver varens
        betalte pris, og varen krydses af. Svarer med det, der blev læst."""
        images = [images] if isinstance(images, str) else list(images)
        async with self._receipt_lock:
            try:
                return await self._read_receipt(images, store, remove_image)
            except HomeAssistantError as err:
                self._receipt_step("failed", str(err))
                raise
            except BaseException:
                self._receipt_step("failed", self.tr("receipt_stopped"))
                raise

    async def _read_receipt(
        self, images: list[str], store: str | None, remove_image: bool
    ) -> dict[str, Any]:
        self._receipt_step("reading", self.tr("receipt_step_read"))
        try:
            text = await self.ask_ai(
                receipt_prompt(self.language, len(images)),
                [
                    {
                        "media_content_id": image,
                        "media_content_type": "image/png"
                        if image.lower().endswith(".png")
                        else "image/jpeg",
                    }
                    for image in images
                ],
            )
        except PlanError as err:
            raise ServiceValidationError(self.tr("receipt_read_failed", err=err)) from err
        finally:
            for image in images if remove_image else ():
                await self._remove_media(image)
        try:
            seen = parse_receipt(text)
        except ValueError as err:
            raise ServiceValidationError(self.tr("receipt_unreadable")) from err

        name = self.known_store(store or seen.store) if (store or seen.store) else ""
        today = dt_util.now().date()
        oldest = today - timedelta(days=KEEP_DAYS)
        day = seen.day if seen.day and oldest < seen.day <= today else None
        total = seen.total or 0.0
        receipt = self._same_receipt(name, day, total)
        duplicate = receipt is not None
        if receipt is not None and name:
            receipt.store = name  # fx gemt som "discount 365" før
        if receipt is None:
            receipt = self.ledger.add_receipt(
                day or today, total, name, self.tr("receipt_from_photo"), no_date=day is None
            )
            # Gemmes med det samme: beløbet er sikkert, også hvis sorteringen går galt.
            await self.async_save()
            self.notify()
        answer: dict[str, Any] = {
            "receipt_id": receipt.id,
            "total": seen.total,
            "store": name,
            "date": day.isoformat() if day else None,
            "duplicate": duplicate,
            "matched": [],
            "stored": [],
            "other_lines": [],
        }
        if duplicate and any(x.name for x in receipt.lines):
            self._receipt_step("done", self.tr("receipt_duplicate"))
            return answer

        self._receipt_step("sorting", self.tr("receipt_step_sort", n=len(seen.lines)))
        lines = await self._sort_receipt(seen.lines)
        if receipt not in self.ledger.receipts:  # slettet, mens AI'en tænkte
            raise ServiceValidationError(self.tr("receipt_unknown"))
        receipt.lines = lines
        used = await self._match_receipt(receipt, answer)
        answer["learned"] = self._learn_receipt(receipt)
        self._store_receipt(receipt, used, answer)
        await self.async_save()
        self.notify()
        key = "receipt_done" if not lines or any(x.name for x in lines) else "receipt_unsorted"
        text = self.tr(
            key, items=len(lines), stored=len(answer["stored"]), learned=answer["learned"]
        )
        if receipt.no_date:
            text += " " + self.tr("receipt_needs_date")
        self._receipt_step("done", text)
        return answer

    def _same_receipt(self, store: str, day: date | None, amount: float) -> Receipt | None:
        """Er det samme bon igen? Samme butik, dag og beløb skal ikke tælle to gange."""
        for r in self.ledger.receipts:
            if r.amount != round(amount, 2):
                continue
            if r.store and store and not same_store(r.store, store):
                continue
            if r.no_date if day is None else (r.day == day and not r.no_date):
                return r
        return None

    async def _sort_receipt(self, lines: list[ReceiptLine]) -> list[Bought]:
        result: list[Bought] = []
        for start in range(0, len(lines), CHUNK):
            part = [(x.text, x.price) for x in lines[start : start + CHUNK]]
            try:
                answer = await self.ask_ai(sort_prompt([t for t, _ in part], self.language))
            except PlanError as err:
                _LOGGER.debug("Linjerne kunne ikke sorteres: %s", err)
                answer = ""
            result += sort_lines(part, answer)
        return result

    async def _match_receipt(self, receipt: Receipt, answer: dict[str, Any]) -> set[int]:
        """Find varerne på listen. Svarer med de linjer, der allerede er kommet på lageret."""
        rows = {r.key: r for r in self.rows() if r.item is None or not r.item.covered_by_pantry}
        candidates = []
        for key, r in rows.items():
            if r.item is not None:
                candidates.append((key, r.item.label or r.item.name))
            elif want := read(self.shown_text(r)):
                candidates.append((key, want.name))
        combined = [ReceiptLine(f"{x.text} {x.name}", x.price) for x in receipt.lines]
        own = {k for k, r in rows.items() if r.item is None}
        in_pantry: set[int] = set()
        self._known_lines = set()
        matched = match_lines(candidates, combined, whole=own)
        for key, line in matched.items():
            index = next(i for i, x in enumerate(combined) if x is line)
            if key not in self.paid:
                try:
                    await self.async_set_paid(key, line.price)
                except ServiceValidationError:
                    continue
                answer["matched"].append(
                    {
                        "item": self.shown_text(rows[key]),
                        "line": receipt.lines[index].text,
                        "price": line.price,
                    }
                )
                listed = rows[key]
                if listed.item is not None or self.own_price(listed).get("on_offer"):
                    self._known_lines.add(index)
            purchase = self._purchase_for(key)
            if purchase is not None:
                purchase.receipt = receipt.id
            if key in self.bought:
                in_pantry.add(index)
        in_pantry |= self._match_earlier(receipt, combined, {id(x) for x in matched.values()})
        used = {x["line"] for x in answer["matched"]}
        answer["other_lines"] = [
            {"line": x.text, "price": x.price} for x in receipt.lines if x.text not in used
        ]
        return in_pantry

    def _match_earlier(
        self, receipt: Receipt, lines: list[ReceiptLine], taken: set[int]
    ) -> set[int]:
        """Varer, der er krydset af og siden slettet fra listen: de er købt og måske på lageret."""
        earlier = {
            p.id: p
            for p in self.ledger.purchases.values()
            if not p.receipt and abs((p.day - receipt.day).days) <= SAME_TRIP_DAYS
        }
        free = [x for x in lines if id(x) not in taken]
        names = [(p.id, p.product or p.name) for p in earlier.values()]
        found: set[int] = set()
        for key, line in match_lines(names, free, whole=earlier).items():
            earlier[key].receipt = receipt.id
            if earlier[key].stored:
                found.add(next(i for i, x in enumerate(lines) if x is line))
        return found

    def _learn_receipt(self, receipt: Receipt) -> int:
        """Husk de betalte priser, så næste skøn passer bedre."""
        count = 0
        for index, line in enumerate(receipt.lines):
            if index in self._known_lines or not line.name or not line.amount or not line.unit:
                continue
            count += self.prices.learn_receipt(
                line.name, line.amount, line.unit, line.price, receipt.day, sized=line.sized
            )
        return count

    def _purchase_for(self, key: str) -> Purchase | None:
        found = self.ledger.purchases.get(f"{self.menu_id}|{key}")
        today = dt_util.now().date()
        for back in range(LINK_DAYS + 1):
            if found is not None:
                break
            day = today - timedelta(days=back)
            found = self.ledger.purchases.get(self._own_purchase_id(key, day))
        return found

    def _store_receipt(self, receipt: Receipt, used: set[int], answer: dict[str, Any]) -> None:
        """Læg maden på lageret. Basisvarer (salt, mel ...) er der altid og skal ikke tælles."""
        if not self.bought_to_pantry:
            return
        for index, line in enumerate(receipt.lines):
            item = line.pantry_item()
            if index in used or item is None or is_staple(item.name, self.staples):
                continue
            self.pantry.add(item)
            line.stored = True
            answer["stored"].append(item.text(self.language))
        if answer["stored"]:
            self._pantry_changed()

    async def async_remove_receipt(self, receipt_id: str) -> None:
        """Slet kvitteringen, og tag det af lageret igen, som den lagde der."""
        receipt = next((r for r in self.ledger.receipts if r.id == receipt_id), None)
        if receipt is None:
            raise ServiceValidationError(self.tr("receipt_unknown"))
        stored = [
            Use(x.name, x.amount, x.unit) for x in receipt.lines if x.stored and x.amount and x.unit
        ]
        self.ledger.remove_receipt(receipt_id)
        if stored and consume(self.pantry, stored):
            self._pantry_changed()
        await self.async_save()
        self.notify()

    async def async_update_receipt(
        self,
        receipt_id: str,
        *,
        day: date | None = None,
        store: str | None = None,
        amount: float | None = None,
    ) -> None:
        """Ret en kvittering, fx når datoen ikke kunne læses."""
        receipt = next((r for r in self.ledger.receipts if r.id == receipt_id), None)
        if receipt is None:
            raise ServiceValidationError(self.tr("receipt_unknown"))
        if day is not None:
            if day > dt_util.now().date():
                raise ServiceValidationError(self.tr("receipt_future"))
            receipt.day, receipt.no_date = day, False
        if store is not None:
            receipt.store = self.known_store(store) if store.strip() else ""
        if amount is not None:
            receipt.amount = round(amount, 2)
        self.ledger.receipts.sort(key=lambda r: r.day)
        await self.async_save()
        self.notify()

    def purchases_state(self, first: date, last: date) -> dict[str, Any]:
        return overview(self.ledger, first, last, self.language)

    # --- ryd listen ---------------------------------------------------------------------

    async def _clear_external(self, match: Callable[[str], bool]) -> None:
        """Fjern jeres egne varer, også på jeres egen liste, hvis MenuMate må skrive på den."""
        uids = [uid for uid, _ in self.external_items if match(uid)]
        if not uids:
            return
        entity = self.external_entity
        if self.writes_external and entity:
            current = {i.uid for i in await self._read_external(entity) or []}
            there = [uid for uid in uids if uid in current]
            if there and not await self._remove_external(entity, there):
                raise ServiceValidationError(self.tr("clear_failed"))
        else:  # uden lov til at skrive skjules kun det, der er krydset af
            uids = [uid for uid in uids if uid in self.external_done]
        gone = set(uids)
        self.external_items = [x for x in self.external_items if x[0] not in gone]
        self.external_done -= gone
        self.checked -= {f"ext:{uid}" for uid in gone}
        self.prune_placed()

    async def async_clear_checked(self) -> int:
        """Slet kun det, der er krydset af. Købet er stadig talt med, og lageret røres ikke."""
        rows = [r for r in self.rows() if r.key in self.checked]
        if not rows:
            raise ServiceValidationError(self.tr("clear_none"))
        await self._clear_external(lambda uid: f"ext:{uid}" in self.checked)
        for row in rows:
            if row.is_manual:
                self.remove_manual(row.key)
            elif not row.is_external:
                self.removed.add(row.key)
            self.checked.discard(row.key)
            self.paid.pop(row.key, None)
        await self.async_save()
        self.notify()
        return len(rows)
