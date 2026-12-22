"""Passer økonomi, kvitteringer og lager sammen? Finder det, der ikke gør, og hvad man kan gøre.

Her ændres intet. Hver ``Issue`` har et id og de valg, der giver mening; HA-laget viser dem som
tekst og udfører det valg, man trykker på."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import lru_cache
from typing import Any

from .budget import Ledger, Purchase, Receipt
from .ingredients import normalise_name, to_base
from .matcher import name_matches
from .names import same_item
from .pantry import Pantry, PantryItem, Use, consume, in_unit
from .stores import same_store

ESTIMATE_DAYS = 62  # ældre skøn er glemt og ligger i en måned, der er slut
NEAR_DAYS = 10  # så langt fra hinanden kan et kryds og en kvittering stadig være samme tur
PANTRY_DAYS = 14  # købt mad, der er væk efter to uger, er spist
DUPLICATE_DAYS = 3
ENOUGH = 0.9  # så stor en del skal retterne have brugt, før varen er gjort rede for


@dataclass(frozen=True, slots=True)
class Issue:
    id: str
    kind: str
    actions: tuple[str, ...]
    safe: str = ""  # det valg, der kan tages uden at spørge
    data: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class Gone:
    """Mad, der er købt og lagt på lageret, men hverken er der nu eller er brugt i en ret."""

    item: PantryItem  # det, der mangler
    lines: list[Any]
    purchases: list[Purchase]


@lru_cache(maxsize=65536)
def _same(wanted: str, name: str) -> bool:
    """Tjekket kører, hver gang noget ændres, så de samme to navne sammenlignes kun én gang."""
    return name_matches(wanted, name)


def _near(ledger: Ledger, purchase: Purchase) -> Receipt | None:
    """Kvitteringen, et løst skøn nok hører til: varen står på den, eller det er samme butik."""
    best: tuple[int, int, Receipt] | None = None
    name = purchase.product or purchase.name
    for receipt in ledger.receipts:
        apart = abs((receipt.day - purchase.day).days)
        if apart > NEAR_DAYS:
            continue
        listed = any(x.name and _same(name, x.name) for x in receipt.lines)
        shop = bool(receipt.store and purchase.store and same_store(receipt.store, purchase.store))
        if not listed and not (shop and not receipt.lines):
            continue
        rank = (0 if listed else 1, apart, receipt)
        if best is None or rank[:2] < best[:2]:
            best = rank
    return best[2] if best else None


def loose_estimates(ledger: Ledger, today: date) -> list[Purchase]:
    """Afkrydsede varer, der tæller med som skøn, fordi ingen kvittering dækker dem."""
    covered = ledger.covered()
    oldest = today - timedelta(days=ESTIMATE_DAYS)
    return sorted(
        (p for p in ledger.purchases.values() if p.id not in covered and p.day >= oldest),
        key=lambda p: (p.day, p.name),
        reverse=True,
    )


def gone_items(
    ledger: Ledger, pantry: Pantry, cooked: Mapping[str, Iterable[PantryItem]], today: date
) -> dict[str, Gone]:
    oldest = today - timedelta(days=PANTRY_DAYS)
    found: dict[str, Gone] = {}
    first: dict[str, date] = {}

    def add(item: PantryItem, day: date, line: Any = None, purchase: Purchase | None = None):
        base = item.base_amount()
        if base is None or base.value <= 0:
            return
        key = normalise_name(same_item(item.name))
        entry = found.get(key)
        if entry is None:
            start = PantryItem(item.name, base.value, base.unit, frozen=item.frozen)
            entry = found[key] = Gone(start, [], [])
            first[key] = day
        else:
            unit = entry.item.unit or "stk"
            more = in_unit(item.name, base.value, base.unit, unit)
            if more is None:
                return
            entry.item = PantryItem(
                entry.item.name, (entry.item.amount or 0) + more, unit, frozen=entry.item.frozen
            )
            first[key] = min(first[key], day)
        if line is not None:
            entry.lines.append(line)
        if purchase is not None:
            entry.purchases.append(purchase)

    for receipt in ledger.receipts:
        if receipt.day < oldest:
            continue
        for line in receipt.lines:
            item = line.pantry_item()
            if line.stored and not line.used and item is not None:
                add(item, receipt.day, line=line)
    for p in ledger.purchases.values():
        if p.day >= oldest and p.stored and not p.used and p.qty and p.unit:
            add(PantryItem(p.product or p.name, p.qty, p.unit), p.day, purchase=p)

    result = {}
    here = {normalise_name(same_item(i.name)) for i in pantry.items}
    for key, entry in found.items():
        name = entry.item.name
        if key in here or any(_same(name, i.name) for i in pantry.items):
            continue
        used = 0.0
        for day, items in cooked.items():
            if day < first[key].isoformat():
                continue
            for item in items:
                base = item.base_amount()
                if base and normalise_name(same_item(item.name)) == key:
                    used += in_unit(item.name, base.value, base.unit, entry.item.unit or "") or 0.0
        bought = entry.item.amount or 0.0
        if used >= bought * ENOUGH:
            continue
        entry.item = PantryItem(
            entry.item.name, round(bought - used, 4), entry.item.unit, frozen=entry.item.frozen
        )
        result[key] = entry
    return result


def _duplicates(receipts: list[Receipt]) -> list[tuple[Receipt, Receipt]]:
    pairs = []
    taken: set[str] = set()
    for i, a in enumerate(receipts):
        for b in receipts[i + 1 :]:
            if b.id in taken or a.amount != b.amount:
                continue
            if a.store and b.store and not same_store(a.store, b.store):
                continue
            close = abs((a.day - b.day).days) <= DUPLICATE_DAYS
            if not (close or a.no_date or b.no_date):
                continue
            # Den med færrest oplysninger er kopien.
            keep, drop = (
                (a, b)
                if (len(a.lines), not a.no_date)
                >= (
                    len(b.lines),
                    not b.no_date,
                )
                else (b, a)
            )
            if "duplicate" in drop.kept or drop.id in taken:
                continue
            taken.add(drop.id)
            pairs.append((keep, drop))
    return pairs


def find_issues(
    ledger: Ledger,
    pantry: Pantry,
    cooked: Mapping[str, Iterable[PantryItem]],
    today: date,
    *,
    list_stale: bool = False,
    use_pantry: bool = True,
) -> list[Issue]:
    issues: list[Issue] = []
    recent = [r for r in ledger.receipts if r.day >= today - timedelta(days=ESTIMATE_DAYS)]
    for keep, drop in _duplicates(recent):
        issues.append(
            Issue(
                f"duplicate:{drop.id}",
                "duplicate",
                ("remove", "keep"),
                data={"store": drop.store, "amount": drop.amount, "day": keep.day},
            )
        )
    for r in recent:
        if r.no_date:
            issues.append(
                Issue(f"date:{r.id}", "date", (), data={"store": r.store, "amount": r.amount})
            )
        if not r.lines or "sum" in r.kept:
            continue
        total = round(sum(x.price for x in r.lines), 2)
        apart = round(total - r.amount, 2)
        if apart > max(5.0, r.amount * 0.03) or -apart > max(25.0, r.amount * 0.15):
            issues.append(
                Issue(
                    f"sum:{r.id}",
                    "sum_over" if apart > 0 else "sum_under",
                    ("set", "keep"),
                    data={
                        "store": r.store,
                        "amount": r.amount,
                        "day": r.day,
                        "lines": total,
                        "apart": abs(apart),
                    },
                )
            )
    for p in loose_estimates(ledger, today):
        if p.kept:
            continue
        near = _near(ledger, p)
        issues.append(
            Issue(
                f"estimate:{p.id}",
                "link" if near else "estimate",
                ("link", "remove", "keep") if near else ("remove", "keep"),
                safe="link" if near else "",
                data={
                    "name": p.name,
                    "amount": p.amount,
                    "day": p.day,
                    "store": p.store,
                    "receipt": near.id if near else "",
                    "receipt_store": near.store if near else "",
                    "receipt_day": near.day if near else None,
                },
            )
        )
    if use_pantry:
        for key, gone in sorted(gone_items(ledger, pantry, cooked, today).items()):
            issues.append(Issue(f"gone:{key}", "gone", ("used", "back"), data={"item": gone.item}))
    if list_stale:
        issues.append(Issue("list", "list", ("recalc",), safe="recalc"))
    return issues


def take_back(pantry: Pantry, purchase: Purchase) -> bool:
    """Varen blev alligevel ikke købt: tag det, der er tilbage af den, af lageret."""
    if not purchase.stored or purchase.used or not purchase.qty or not purchase.unit:
        return False
    if to_base(purchase.qty, purchase.unit) is None:
        return False
    name = purchase.product or purchase.name
    return bool(consume(pantry, [Use(name, purchase.qty, purchase.unit)]))


def link(purchase: Purchase, receipt: Receipt, pantry: Pantry) -> bool:
    """Skønnet hører til kvitteringen. Lagde begge varen på lageret, tages den ene af igen."""
    purchase.receipt = receipt.id
    name = purchase.product or purchase.name
    line = next(
        (x for x in receipt.lines if x.stored and not x.claimed and name_matches(name, x.name)),
        None,
    )
    if line is None or not purchase.stored:
        return False
    moved = take_back(pantry, purchase)
    purchase.stored = False
    return moved
