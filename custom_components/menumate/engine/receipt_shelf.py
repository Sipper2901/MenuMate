"""Genkend linjerne på en kvittering ud fra butikkens eget sortiment.

En bon er forkortet, og en AI læser den tit lidt forkert ("KUKOSHELM"). Prisen er derimod næsten
altid rigtig. Kun få varer koster præcis det samme, så prisen sammen med en tekst, der ligner,
peger på den rigtige vare med navn og vægt. Er to varer lige gode bud, vælges ingen af dem.
"""

from __future__ import annotations

import re
from dataclasses import replace
from datetime import date
from difflib import SequenceMatcher

from .matcher import collapse
from .purchases import Bought, categorise, leading_count, line_amount
from .rema import Catalog, ShelfItem, _rewrite

SURE = 0.62  # så meget skal teksten ligne, når prisen passer præcis
AHEAD = 0.07  # og så meget bedre end den næstbedste vare
_LETTERS = re.compile(r"[a-z]{2,}")


def _words(text: str) -> list[str]:
    return [w for w in _LETTERS.findall(collapse(_rewrite(text))) if len(w) > 2]


def _alike(a: str, b: str) -> float:
    short, long = sorted((a, b), key=len)
    if len(short) >= 3 and long.startswith(short):
        return 1.0  # bonen forkorter: "NELL." er nelliker
    return SequenceMatcher(None, a, b).ratio()


def _cover(words: list[str], others: list[str]) -> float:
    """Hvor meget af ``words`` findes i ``others``. Lange ord tæller mest."""
    total = sum(len(w) for w in words)
    return sum(len(w) * max(_alike(w, o) for o in others) for w in words) / total


def likeness(text: str, name: str) -> float:
    """0-1: ligner linjen på bonen varens navn, uanset rækkefølge og småfejl?"""
    a, b = _words(text), _words(name)
    if not a or not b:
        return 0.0
    together = SequenceMatcher(None, "".join(a), "".join(b)).ratio()
    return max((_cover(a, b) + _cover(b, a)) / 2, together)


def _costs(item: ShelfItem, price: float, day: date) -> bool:
    return any(p.valid_on(day) and abs(p.price - price) < 0.006 for p in item.prices)


def identify(line: Bought, day: date, catalog: Catalog) -> Bought | None:
    """Varen fra sortimentet, som linjen er, med rigtigt navn og rigtig vægt. ``None`` i tvivl."""
    best: list[tuple[float, int, ShelfItem]] = []
    for count in dict.fromkeys((leading_count(line.text), 1)):
        each = round(line.price / count, 2)
        for item in catalog.items:
            if item.loose or not _costs(item, each, day):
                continue
            score = likeness(line.text, item.name)
            if line.name:  # AI'ens bud hjælper, men teksten på bonen vejer tungest
                score = max(score, 0.9 * likeness(line.name, item.name))
            best.append((score, count, item))
    best.sort(key=lambda x: -x[0])
    if not best or best[0][0] < SURE:
        return None
    score, count, item = best[0]
    rival = next((s for s, _, i in best[1:] if _words(i.name) != _words(item.name)), 0.0)
    if score - rival < AHEAD:
        return None
    sizes = {i.size.casefold() for s, _, i in best if score - s < AHEAD}
    name = " ".join(_rewrite(item.name).split())
    if name.endswith(" stødt"):  # "ingefær stødt" på hylden, stødt ingefær i køkkenet
        name = f"stødt {name.removesuffix(' stødt')}"
    if len(sizes) > 1:  # samme vare i to størrelser til samme pris: vægten er uvis
        amount, unit = line_amount(line.text, name)
    else:
        amount, unit = line_amount(f"{count} x {item.size}" if item.size else line.text, name)
    return replace(
        line,
        name=name,
        amount=amount,
        unit=unit,
        category=categorise(name, line.category),
        sized=unit != "stk" and len(sizes) == 1,
    )
