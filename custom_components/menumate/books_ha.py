"""Fjern en ret helt, og hold liste, lager, kvitteringer og økonomi ens.

``MenuMateManager`` arver fra klassen her. Reglerne for, hvad der ikke passer, ligger i
``engine/reconcile.py``."""

from __future__ import annotations

import uuid
from dataclasses import replace
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util

from .const import WEEKDAYS
from .engine.budget import Purchase
from .engine.history import same_dish
from .engine.planner import PlannedDinner
from .engine.reconcile import Issue, find_issues, gone_items, link, loose_estimates, take_back
from .engine.shopping import ShoppingList

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

UNDO_MINUTES = 60  # så længe tilbyder kortet at fortryde, at en ret er fjernet
OWN = ("manual:", "ext:")


class BooksMixin(_Base):
    def setup_books(self) -> None:
        # Den ret, der sidst blev fjernet: {"at", "day", "rows", "cooked"}
        self.dropped: dict[str, Any] = {}

    def load_books(self, data: Any) -> None:
        self.dropped = {}
        if not isinstance(data, dict) or not data.get("rows"):
            return
        try:
            self.dropped = {
                "at": str(data["at"]),
                "day": str(data["day"]),
                "rows": [PlannedDinner.from_dict(r) for r in data["rows"]],
            }
        except (KeyError, TypeError, ValueError):
            self.dropped = {}

    def save_books(self) -> dict[str, Any]:
        if not self.dropped:
            return {}
        return {**self.dropped, "rows": [d.to_dict() for d in self.dropped["rows"]]}

    # --- det købte er gjort op ----------------------------------------------------------

    def _close_purchase(self, purchase_id: str) -> None:
        """Købet er talt med og hører ikke til en række mere, så varen kan købes igen."""
        purchase = self.ledger.purchases.pop(purchase_id, None)
        if purchase is not None:
            purchase.id = f"{purchase_id}#{uuid.uuid4().hex[:8]}"
            self.ledger.purchases[purchase.id] = purchase

    def close_rows(self, keys: set[str]) -> None:
        """Rækkerne er væk fra listen. Købet bliver, men et nyt kryds er et nyt køb."""
        tails = {f"|{k}" for k in keys}
        for purchase_id in list(self.ledger.purchases):
            if "#" in purchase_id:
                continue
            head = purchase_id.rsplit("|", 1)[0] if purchase_id.startswith("own|") else purchase_id
            if any(head.endswith(t) for t in tails):
                self._close_purchase(purchase_id)
        for receipt in self.ledger.receipts:
            for line in receipt.lines:
                if line.claimed in keys:
                    line.claimed = f"#{line.claimed}"

    def settle_bought(self) -> None:
        """Listen er regnet om. Det købte ligger på lageret og er trukket fra, så står varen der
        stadig, mangler der mere af den: krydset hører til det gamle køb."""
        if not self.bought_to_pantry:
            return
        claimed = {x.claimed for r in self.ledger.receipts for x in r.lines if x.claimed}
        keys = {
            k
            for k in {*self.bought, *(claimed & (self.checked | self.removed))}
            if not k.startswith((*OWN, "#"))
        }
        if not keys:
            return
        self.close_rows(keys)
        self.checked -= keys
        self.removed -= keys
        for key in keys:
            self.bought.pop(key, None)
            self.paid.pop(key, None)

    # --- listen efter en ændring i menuen -------------------------------------------------

    async def _recount(self, dinners: list[PlannedDinner], *, quiet: bool = False) -> bool:
        """Sæt menuen, og regn indkøbslisten om, så kun det, der stadig skal bruges, står der.

        Har I selv slettet listen, laves den ikke igen. Med ``quiet`` bliver menuen ændret, også
        når priserne ikke kan hentes; så viser kortet, at listen skal regnes om."""
        if self._lock.locked():
            raise ServiceValidationError(self.tr("busy"))
        self.check_new_dishes(dinners)
        if self.has_plan and not self.shopping.items and self.list_stale:
            self.dinners = sorted(dinners, key=lambda d: d.day)
            self.list_stale = bool(dinners or self.open_extras())
        elif not self.open_extras() and not (set(d.day for d in dinners) - self.done_days(dinners)):
            # Der er intet at købe ind til mere.
            self.settle_bought()
            gone = {k for k in self.checked if not k.startswith(OWN)}
            self.close_rows(gone)
            self.checked -= gone
            self.dinners = sorted(dinners, key=lambda d: d.day)
            self.shopping = ShoppingList()
            self.removed, self.list_stale = set(), False
        else:
            try:
                await self._refresh(dinners)
            except HomeAssistantError:
                if not quiet:
                    raise
                self.dinners = sorted(dinners, key=lambda d: d.day)
                self.list_stale = True
                await self.async_save()
                self.notify()
                return False
            return True
        await self.async_save()
        self.notify()
        return True

    def _without(self, day: date) -> tuple[list[PlannedDinner], list[PlannedDinner]]:
        """Menuen uden dagen, og de dage, det ændrer. Rester derfra laves dagen efter i stedet."""
        affected, dinners = [], []
        for d in self.dinners:
            if d.day == day:
                affected.insert(0, d)
            elif d.eats_from(day):
                affected.append(d)
                dinners.append(replace(d, leftovers_from=None))
            else:
                dinners.append(d)
        return dinners, affected

    def _unserve(self, dinner: PlannedDinner) -> None:
        """Retten blev ikke spist, så den må gerne komme igen snart. Bedømmelser bliver."""
        self.history.entries = [
            e
            for e in self.history.entries
            if not (
                e.verdict is None
                and e.served_on == dinner.day
                and same_dish(e.dish, dinner.dish.name)
            )
        ]

    async def async_remove_dish(self, day: date, remove: bool = True) -> dict[str, Any]:
        """Fjern en ret helt. Kun den del af indkøbet, retten skulle bruge, forsvinder: det, andre
        retter også bruger, bliver stående med deres mængde, og det købte bliver på lageret."""
        if self._lock.locked():
            raise ServiceValidationError(self.tr("busy"))
        if not remove:
            return await self._undo_remove()
        key = day.isoformat()
        dinner = next((d for d in self.dinners if d.day == day), None)
        if dinner is None:
            known = ", ".join(d.day.isoformat() for d in self.dinners) or "-"
            raise ServiceValidationError(self.tr("no_such_day", day=key, known=known))
        self.check_unstash(day)
        self.unstash(day)
        self.note_eaten(dinner, False)
        returned = self.cooked.pop(key, [])
        for item in returned:
            self.pantry.add(item)
        self.ledger.forget_meal(day)
        self.archive.days.pop(key, None)
        if not dinner.is_leftovers:
            self._unserve(dinner)
        self.milk_ok.pop(key, None)
        self.skipped.discard(key)
        self.shifted.discard(key)
        self.carried.discard(key)
        dinners, affected = self._without(day)
        self.dropped = {"at": dt_util.utcnow().isoformat(), "day": key, "rows": affected}
        done = await self._recount(dinners, quiet=True)
        return {"dish": dinner.dish.name, "list_updated": done, "returned": len(returned)}

    async def _undo_remove(self) -> dict[str, Any]:
        rows = self.dropped.get("rows") or []
        if not rows:
            raise ServiceValidationError(self.tr("nothing_to_undo"))
        restored = {r.day: r for r in rows}
        first = rows[0]
        if any(d.day == first.day for d in self.dinners):
            raise ServiceValidationError(self.tr("day_taken"))
        dinners = []
        for d in self.dinners:
            back = restored.get(d.day)
            # Er dagen efter ændret siden, beholdes den, som den er nu.
            same = back is not None and back.dish == d.dish and d.day.isoformat() not in self.cooked
            dinners.append(back if same else d)
        dinners.append(first)
        self.check_frozen(rows)
        self.check_new_dishes(dinners)
        self.dropped = {}
        self.eating_out.pop(first.day.isoformat(), None)
        if not first.is_leftovers:
            self.history.record_served(first.dish.name, first.day)
        done = await self._recount(dinners, quiet=True)
        return {"dish": first.dish.name, "list_updated": done}

    def dropped_state(self) -> dict[str, Any] | None:
        """Den ret, der lige er fjernet, så kortet kan tilbyde at fortryde."""
        if not self.dropped or not self.dropped["rows"]:
            return None
        at = dt_util.parse_datetime(self.dropped["at"])
        if at is None or dt_util.utcnow() - at > timedelta(minutes=UNDO_MINUTES):
            return None
        first = self.dropped["rows"][0]
        if any(d.day == first.day for d in self.dinners):
            return None
        until: datetime = at + timedelta(minutes=UNDO_MINUTES)
        return {
            "date": first.day.isoformat(),
            "weekday": WEEKDAYS[self.language][first.day.weekday()],
            "dish": first.dish.name,
            "until": until.isoformat(),
        }

    def _shift_leftovers(self, day: date, skipped: bool) -> list[PlannedDinner]:
        """Springes en ret over, er der ingen rester dagen efter: så laves den dér i stedet."""
        following = day + timedelta(days=1)
        key = following.isoformat()
        result = []
        for d in self.dinners:
            if d.day == following and key not in self.cooked and key not in self.skipped:
                if skipped and d.eats_from(day):
                    d = replace(d, leftovers_from=None)
                    self.shifted.add(key)
                elif not skipped and key in self.shifted:
                    self.shifted.discard(key)
                    source = next((x for x in self.dinners if x.day == day), None)
                    if source is not None and source.dish == d.dish:
                        d = replace(d, leftovers_from=day)
            result.append(d)
        return result

    # --- passer det hele sammen? -------------------------------------------------------------

    def _issues(self) -> list[Issue]:
        return find_issues(
            self.ledger,
            self.pantry,
            self.all_used(),
            dt_util.now().date(),
            list_stale=self.list_stale and self.has_plan,
            use_pantry=self.bought_to_pantry,
        )

    def estimates_count(self) -> int:
        return len(loose_estimates(self.ledger, dt_util.now().date()))

    def check_state(self) -> dict[str, Any]:
        """Det, der ikke passer sammen, som tekst til kortet, og hvad man kan gøre ved det."""
        rows = []
        for issue in self._issues():
            data = dict(issue.data)
            values = {
                "name": data.get("name", ""),
                "store": data.get("store") or self.tr("check_no_store"),
                "amount": self._kr(data.get("amount")),
                "lines": self._kr(data.get("lines")),
                "apart": self._kr(data.get("apart")),
                "day": self._day_text(data.get("day")),
                "receipt_store": data.get("receipt_store") or self.tr("check_no_store"),
                "receipt_day": self._day_text(data.get("receipt_day")),
                "item": data["item"].text(self.language) if "item" in data else "",
            }
            rows.append(
                {
                    "id": issue.id,
                    "kind": issue.kind,
                    "text": self.tr(f"check_{issue.kind}", **values),
                    "actions": [
                        {"key": a, "label": self.tr(f"check_do_{a}")} for a in issue.actions
                    ],
                    "safe": issue.safe,
                }
            )
        return {"ok": not rows, "issues": rows}

    def _kr(self, amount: Any) -> str:
        text = f"{float(amount or 0):.2f}"
        return f"{text.replace('.', ',')} kr." if self.language == "da" else f"DKK {text}"

    def _day_text(self, day: date | None) -> str:
        if day is None:
            return ""
        return f"{day.day}.{day.month}." if self.language == "da" else f"{day.day}/{day.month}"

    async def async_fix(self, issue_id: str, action: str) -> dict[str, Any]:
        """Udfør et valg. ``issue_id`` kan også være en hel slags, fx ``estimate``, og ``safe``
        tager alt det, der kan rettes uden at spørge. Svarer med det, der er tilbage."""
        found = self._issues()
        if issue_id == "safe":
            chosen = [(i, i.safe) for i in found if i.safe]
        else:
            chosen = [(i, action) for i in found if issue_id in (i.id, i.id.partition(":")[0])]
        if any(a not in i.actions for i, a in chosen):
            raise ServiceValidationError(self.tr("check_unknown"))
        recalc = False
        for issue, do in chosen:
            recalc |= await self._fix_one(issue, do)
        if recalc:
            await self.async_refresh_list()
        if chosen:
            await self.async_save()
            self.notify()
        return {"fixed": len(chosen), **self.check_state()}

    async def _fix_one(self, issue: Issue, do: str) -> bool:
        _, _, target = issue.id.partition(":")
        if do == "recalc":
            return True
        if issue.kind in ("estimate", "link"):
            purchase = self.ledger.purchases.get(target)
            if purchase is None:
                return False
            if do == "link":
                receipt = next(
                    (r for r in self.ledger.receipts if r.id == issue.data["receipt"]), None
                )
                if receipt is not None and link(purchase, receipt, self.pantry):
                    self._pantry_changed()
            elif do == "keep":
                purchase.kept = True
            else:
                await self._drop_estimate(purchase)
        elif issue.kind == "gone":
            gone = gone_items(self.ledger, self.pantry, self.all_used(), dt_util.now().date())
            entry = gone.get(target)
            if entry is None:
                return False
            if do == "back":
                self.pantry.add(entry.item)
                self._pantry_changed()
            else:
                for thing in (*entry.lines, *entry.purchases):
                    thing.used = True
        else:
            receipt = next((r for r in self.ledger.receipts if r.id == target), None)
            if receipt is None:
                return False
            if do == "remove":
                await self.async_remove_receipt(receipt.id)
            elif do == "set":
                receipt.amount = round(sum(x.price for x in receipt.lines), 2)
            else:
                receipt.kept.append("duplicate" if issue.kind == "duplicate" else "sum")
        return False

    async def _drop_estimate(self, purchase: Purchase) -> None:
        """Varen blev ikke købt: fjern beløbet, krydset og det, den lagde på lageret."""
        key = purchase.id.removeprefix(f"{self.menu_id}|")
        if purchase.id.startswith("own|"):
            key = purchase.id.removeprefix("own|").rsplit("|", 1)[0]
        if "#" not in purchase.id and key in self.checked:
            await self.async_set_done([key], False)
        if self.ledger.forget_purchase(purchase.id) and take_back(self.pantry, purchase):
            self._pantry_changed()
