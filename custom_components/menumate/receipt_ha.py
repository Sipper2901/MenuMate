"""Kvitteringer fra billeder: læs dem, sæt varerne på lageret, og husk, hvad der er købt.

``MenuMateManager`` arver fra klassen her. Motoren ligger i ``engine/receipt.py`` og
``engine/purchases.py``."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from dataclasses import replace
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util

from .const import CONF_REMA_PRICES
from .engine.budget import KEEP_DAYS, SAME_TRIP_DAYS, Purchase, Receipt
from .engine.ingredients import format_amount, is_staple
from .engine.lists import Row
from .engine.matcher import collapse, name_matches
from .engine.ownprice import read
from .engine.pantry import PantryItem, Use, consume, scale_item
from .engine.pricebook import convert_amount
from .engine.purchases import (
    CATEGORIES,
    CHUNK,
    Bought,
    categorise,
    category_label,
    leading_count,
    line_amount,
    overview,
    parse_amount,
    sort_lines,
    sort_prompt,
    valid_category,
)
from .engine.receipt import ReceiptLine, match_lines, parse_receipt, receipt_prompt
from .engine.receipt_shelf import identify
from .engine.rema import is_rema
from .engine.service import PlanError
from .engine.stores import same_store

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

_LOGGER = logging.getLogger(__name__)
MAX_NAMES = 500
LINK_DAYS = 7  # så længe efter krydset kan et køb høre til en kvittering


class ReceiptMixin(_Base):
    def setup_receipts(self) -> None:
        self._receipt_lock = asyncio.Lock()
        self._known_lines: set[int] = set()  # linjer, hvis pris listen kender
        self.receipt_names: dict[str, dict[str, Any]] = {}  # «butik|linje» -> jeres rettelse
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
        picture = await self.read_picture(images[0]) if images else None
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
            await self.keep_picture(receipt.id, picture)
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
        lines = await self._recognise(lines, name, day or today)
        # Slettet, mens AI'en tænkte? Efter et "Fortryd" er det en ny kopi, linjerne skal på.
        receipt = self._receipt_by_id(receipt.id)
        receipt.lines = lines
        used = await self._match_receipt(receipt, answer)
        answer["learned"] = self._learn_receipt(receipt)
        self._store_receipt(receipt, used, answer)
        await self.async_save()
        self.notify()
        key = "receipt_done" if not lines or any(x.name for x in lines) else "receipt_unsorted"
        unknown = sum(1 for x in lines if not x.name)
        text = self.tr(
            key, items=len(lines), stored=len(answer["stored"]), learned=answer["learned"]
        )
        if unknown and unknown < len(lines):
            text += " " + self.tr("receipt_unknown_lines", n=unknown)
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

    @staticmethod
    def _name_key(store: str, text: str) -> str:
        return f"{collapse(store)}|{collapse(text)}"

    async def _recognise(self, lines: list[Bought], store: str, day: date) -> list[Bought]:
        """Først det, I selv har rettet før, så butikkens eget sortiment, og ellers AI'ens bud."""
        catalog = None
        if is_rema(store) and self.options.get(CONF_REMA_PRICES, True):
            catalog = await self.rema.get(dt_util.now().date())
        # Sortimentet har dagens priser. En gammel bon passer kun, hvis prisen stadig gælder.
        result = []
        for line in lines:
            known = self.receipt_names.get(self._name_key(store, line.text))
            if known:
                line = replace(line, **known)
                line.category = valid_category(line.category, line.name)
            elif catalog is not None:
                found = await self.hass.async_add_executor_job(identify, line, day, catalog)
                line = found or line
            result.append(line)
        return result

    def _receipt_by_id(self, receipt_id: str) -> Receipt:
        receipt = next((r for r in self.ledger.receipts if r.id == receipt_id), None)
        if receipt is None:
            raise ServiceValidationError(self.tr("receipt_unknown"))
        return receipt

    def receipt_lines(self, receipt_id: str) -> dict[str, Any]:
        """Linjerne på en kvittering til kortet: det, der stod, og det, MenuMate tror, det er."""
        receipt = self._receipt_by_id(receipt_id)
        return {
            "id": receipt.id,
            "store": receipt.store,
            "can_recheck": is_rema(receipt.store),
            "categories": {k: category_label(k, self.language) for k in CATEGORIES},
            "lines": [
                {
                    "text": x.text,
                    "price": x.price,
                    "name": x.name,
                    "amount": format_amount(x.amount, x.unit, self.language)
                    if x.amount and x.unit
                    else "",
                    "category": x.category,
                    "stored": x.stored,
                    "fixed": x.fixed,
                    "food": self._stockable(x) is not None,
                    "here": have.amount_text(self.language) or self.tr("have_some")
                    if (item := self._stockable(x)) and (have := self.pantry.find(item.name))
                    else "",
                }
                for x in receipt.lines
            ],
        }

    def _stockable(self, line: Bought) -> PantryItem | None:
        """Varen, som den kan ligge på lageret. Ikke husholdning, ukendte linjer og basisvarer."""
        item = line.pantry_item()
        return None if item is None or is_staple(item.name, self.staples) else item

    async def async_store_line(
        self, receipt_id: str, index: int, *, text: str | None = None
    ) -> dict[str, Any]:
        """Læg en vare fra kvitteringen på lageret igen, fx når den er fjernet ved en fejl.

        Kom linjen på lageret, da den blev læst, fyldes der kun op til det, der blev købt, så
        det, der stadig er der, ikke tæller to gange."""
        line = self._line_at(self._receipt_by_id(receipt_id), index, text)
        item = self._stockable(line)
        if item is None:
            raise ServiceValidationError(self.tr("line_not_food"))
        have = self.pantry.find(item.name)
        base = have.in_part(item.unit).base_amount() if have else None
        there = convert_amount(item.name, base.value, base.unit, item.unit or "") if base else None
        if there and item.amount and (line.stored or line.used or line.claimed):
            if there >= item.amount * 0.999:
                raise ServiceValidationError(
                    self.tr("line_already_there", item=have.text(self.language) if have else "")
                )
            item = replace(item, amount=round(item.amount - there, 4))
        self.pantry.add(replace(item, name=have.name) if have else item)
        # Lagde krydset på listen varen på lageret, er det stadig det køb, der ejer den.
        owner = any(
            p.stored and p.receipt == receipt_id and name_matches(p.product or p.name, line.name)
            for p in self.ledger.purchases.values()
        )
        line.stored, line.used = line.stored or not owner, False
        self._pantry_changed()
        await self.async_save()
        self.notify()
        now = self.pantry.find(item.name)
        return {"pantry": True, "item": now.text(self.language) if now else ""}

    def _take_line(self, line: Bought) -> bool:
        """Tag en linje af lageret igen. False, hvis der er brugt af varen, eller den er rettet."""
        item = line.pantry_item()
        have = self.pantry.get(item.name) if line.stored and item else None
        base = have.in_part(item.unit).base_amount() if have and item else None
        if item is None or have is None or base is None or not item.amount or not item.unit:
            return False
        left = convert_amount(item.name, base.value, base.unit, item.unit)
        if left is None or left < item.amount * 0.999:
            return False
        rest = base.value * (1 - item.amount / left)
        if rest < 0.001 * base.value:
            rest = 0.0
        parts = have.parts()
        index = have.part_for(base.unit) or 0
        kept = scale_item(parts[index], rest)
        parts[index : index + 1] = [kept] if kept is not None else []
        self.pantry.set_item(have.name, have.with_parts(parts))
        return True

    def _take_rest(self, line: Bought) -> bool:
        """Kvitteringen slettes helt: tag også det, der er tilbage af en vare, I har brugt af."""
        if not line.stored or not line.amount or not line.unit:
            return False
        return bool(consume(self.pantry, [Use(line.name, line.amount, line.unit)]))

    def claim_line(self, name: str, key: str) -> str:
        """En vare krydses af, efter at kvitteringen er læst: så er den allerede på lageret.

        Svarer med kvitteringens id, eller tomt. Hver linje kan kun bruges til én vare."""
        today = dt_util.now().date()
        for receipt in reversed(self.ledger.receipts):
            if not 0 <= (today - receipt.day).days <= 1:
                continue
            free = [x for x in receipt.lines if x.stored and not x.claimed]
            lines = [ReceiptLine(f"{x.text} {x.name}", x.price) for x in free]
            found = match_lines([(key, name)], lines, whole=[key]).get(key)
            if found is not None:
                next(x for x, y in zip(free, lines, strict=True) if y is found).claimed = key
                return receipt.id
        return ""

    def release_line(self, key: str) -> None:
        for receipt in self.ledger.receipts:
            for line in receipt.lines:
                if line.claimed == key:
                    line.claimed = ""

    def _swap_line(self, receipt: Receipt, index: int, new: Bought) -> bool:
        """Skift en linje ud, også på lageret. False, når lageret ikke blev rørt.

        Er der allerede brugt af varen, eller er lageret rettet i hånden, lades det være."""
        old = receipt.lines[index]
        before, after = old.pantry_item(), new.pantry_item()
        if after is not None and (not self.bought_to_pantry or is_staple(after.name, self.staples)):
            after = None
        new.stored = False
        new.claimed = old.claimed
        moved = False
        if old.stored:
            moved = self._take_line(old)
        elif before is None or is_staple(before.name, self.staples):
            # Var ukendt, ikke mad eller en basisvare og kom derfor aldrig på lageret.
            moved = after is not None
        if moved and after is not None:
            self.pantry.add(after)
            new.stored = True
        receipt.lines[index] = new
        self.prices.forget_paid(old.name, old.amount, old.price)
        if new.name and new.amount and new.unit:
            self.prices.learn_receipt(
                new.name, new.amount, new.unit, new.price, receipt.day, sized=new.sized
            )
        if moved:
            self._pantry_changed()
        return moved

    def _line_at(self, receipt: Receipt, index: int, text: str | None) -> Bought:
        """Linjen, og kun hvis det stadig er den, kortet viste (``text``)."""
        if not 0 <= index < len(receipt.lines):
            raise ServiceValidationError(self.tr("receipt_line_unknown"))
        line = receipt.lines[index]
        if text is not None and text != line.text:
            raise ServiceValidationError(self.tr("receipt_line_unknown"))
        return line

    def _line_fields(
        self, name: str, amount: str | None, category: str | None, text: str
    ) -> dict[str, Any]:
        clean = " ".join(name.split())[:60]
        if not clean:
            raise ServiceValidationError(self.tr("item_needs_name"))
        given = parse_amount(amount) if amount and amount.strip() else None
        if amount and amount.strip() and given is None:
            raise ServiceValidationError(self.tr("receipt_line_amount"))
        qty, unit = given or line_amount(text, clean)
        return {
            "name": clean,
            "amount": qty,
            "unit": unit,
            "category": valid_category(category, clean) if category else categorise(clean),
            "sized": given is not None and unit != "stk",
            "fixed": True,
        }

    async def async_add_line(
        self,
        receipt_id: str,
        *,
        name: str,
        price: float = 0.0,
        amount: str | None = None,
        category: str | None = None,
    ) -> dict[str, Any]:
        """Skriv en vare på kvitteringen, som mangler. Beløbet i alt ændres ikke."""
        receipt = self._receipt_by_id(receipt_id)
        line = Bought(
            " ".join(name.split())[:60],
            round(price, 2),
            **self._line_fields(name, amount, category, name),
        )
        receipt.lines.append(line)
        item = line.pantry_item()
        if self.bought_to_pantry and item and not is_staple(item.name, self.staples):
            self.pantry.add(item)
            line.stored = True
            self._pantry_changed()
        if line.price and line.amount and line.unit:
            self.prices.learn_receipt(
                line.name, line.amount, line.unit, line.price, receipt.day, sized=line.sized
            )
        await self.async_save()
        self.notify()
        return {"pantry": line.stored}

    async def async_remove_line(
        self, receipt_id: str, index: int, *, text: str | None = None
    ) -> dict[str, Any]:
        """Slet en linje, der ikke er en vare. Varen tages af lageret, hvis den stadig er der."""
        receipt = self._receipt_by_id(receipt_id)
        line = self._line_at(receipt, index, text)
        moved = self._take_line(line)
        del receipt.lines[index]
        self.prices.forget_paid(line.name, line.amount, line.price)
        if moved:
            self._pantry_changed()
        await self.async_save()
        self.notify()
        return {"pantry": moved}

    async def async_update_line(
        self,
        receipt_id: str,
        index: int,
        *,
        name: str,
        amount: str | None = None,
        category: str | None = None,
        price: float | None = None,
        text: str | None = None,
    ) -> dict[str, Any]:
        """Ret en linje. Rettelsen huskes til næste gang, den samme tekst står på en bon."""
        receipt = self._receipt_by_id(receipt_id)
        old = self._line_at(receipt, index, text)
        fix = self._line_fields(name, amount, category, old.text)
        key = self._name_key(receipt.store, old.text)
        self.receipt_names.pop(key, None)
        self.receipt_names[key] = fix
        self.receipt_names = dict(list(self.receipt_names.items())[-MAX_NAMES:])
        new = replace(old, **fix)
        if price is not None:
            new.price = round(price, 2)
        moved = self._swap_line(receipt, index, new)
        await self.async_save()
        self.notify()
        return {"pantry": moved}

    async def async_recheck_receipt(self, receipt_id: str) -> dict[str, Any]:
        """Slå en gemt kvittering op igen i butikkens sortiment. Jeres egne rettelser bliver."""
        receipt = self._receipt_by_id(receipt_id)
        before = list(receipt.lines)
        fresh = await self._recognise(before, receipt.store, receipt.day)
        changed = []
        for old, new in zip(before, fresh, strict=True):
            if old.fixed or (old.name, old.amount, old.unit) == (new.name, new.amount, new.unit):
                continue
            # Linjen kan være rettet eller slettet fra en anden telefon, mens der blev slået op.
            index = next((i for i, x in enumerate(receipt.lines) if x is old), None)
            if index is None:
                continue
            moved = self._swap_line(receipt, index, replace(new))
            changed.append({"line": old.text, "from": old.name, "to": new.name, "pantry": moved})
        if changed:
            await self.async_save()
            self.notify()
        return {"changed": changed}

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
            self._amount_from_list(receipt.lines[index], rows[key])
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

    def _amount_from_list(self, line: Bought, row: Row) -> None:
        """Bonen siger bare "APPELSINER", men listen siger 1 kg: så er det nettet, der er købt."""
        if line.sized or line.fixed or leading_count(line.text) > 1 or row.item is not None:
            return
        want = read(self.shown_text(row))
        if want is not None and want.amount and want.unit in ("kg", "l"):
            line.amount, line.unit = round(want.amount, 4), want.unit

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
        moved = [self._take_line(line) or self._take_rest(line) for line in receipt.lines]
        self.ledger.remove_receipt(receipt_id)
        if any(moved):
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
        found = overview(self.ledger, first, last, self.language)
        return {**found, **self.spend_state(first, last)}

    # --- ryd listen ---------------------------------------------------------------------

    async def _clear_external(self, match: Callable[[str], bool]) -> None:
        """Fjern jeres egne varer, også på jeres egen liste, hvis MenuMate må skrive på den."""
        uids = [uid for uid, _ in self.external_items if match(uid)]
        if not uids:
            return
        entity = self.external_entity
        if self.writes_external and entity:
            listed = await self._read_external(entity)
            if listed is None:  # ellers så det ud, som om varerne allerede var væk
                raise ServiceValidationError(self.tr("clear_failed"))
            current = {i.uid for i in listed}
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
        self.close_rows({r.key for r in rows if r.key not in self.bought})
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
