"""Læs en kvittering fra et billede: AI'en læser bonen, og MenuMate finder varerne på listen.

AI'en (en model, der kan se billeder) får billedet og svarer med JSON: butik, dato, total og
linjerne med pris. Resten gøres af almindelig kode: totalen bliver en kvittering i økonomien, og
de linjer, der passer sikkert til en vare på indkøbslisten, bliver varens betalte pris. En linje,
der kunne være flere varer, bruges ikke; hellere for få end forkerte priser.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from .ai_output import extract_json
from .ingredients import clean_name, normalise_name
from .matcher import collapse

MAX_LINES = 80
MAX_TOTAL = 50_000.0
_WORD = re.compile(r"[a-zæøå]+")
# Ord på bonen, der ikke siger noget om varen.
_NOISE = frozenset(
    {
        "stk", "kg", "gram", "pris", "rabat", "tilbud", "pant", "pose", "øko", "økologisk",
        "dansk", "danske", "frost", "fersk", "frisk", "stor", "små", "store", "mix", "the",
    }
)  # fmt: skip


@dataclass(frozen=True, slots=True)
class ReceiptLine:
    text: str
    price: float


@dataclass(slots=True)
class Receipt:
    total: float | None = None
    store: str = ""
    day: date | None = None
    lines: list[ReceiptLine] = field(default_factory=list)


def receipt_prompt(language: str = "da", pictures: int = 1) -> str:
    text = _receipt_prompt(language)
    if pictures <= 1:
        return text
    if language == "en":
        return (
            f"{text} There are {pictures} pictures, all parts of the same receipt in order. "
            "They may overlap: count each line only once."
        )
    return (
        f"{text} Der er {pictures} billeder, som alle er dele af den samme kvittering i "
        "rækkefølge. De kan overlappe: tag kun hver linje med én gang."
    )


def _receipt_prompt(language: str) -> str:
    if language == "en":
        return (
            "This is a photo of a receipt from a shop. Read it and answer ONLY with JSON:\n"
            '{"store": "shop name", "date": "YYYY-MM-DD", "total": 123.45, '
            '"items": [{"text": "line as printed", "price": 12.95}]}\n'
            "Use the price actually paid for each line (after any discount on that line). "
            "Leave out deposit (pant), bags and payment lines. The date is usually day-month-year. "
            "If a value cannot be read, use null. Do not guess, not even the date."
        )
    return (
        "Dette er et billede af en kvittering fra en butik. Læs den, og svar KUN med JSON:\n"
        '{"store": "butikkens navn", "date": "ÅÅÅÅ-MM-DD", "total": 123.45, '
        '"items": [{"text": "linjen som den står", "price": 12.95}]}\n'
        "Brug den pris, der faktisk er betalt for hver linje (efter rabat på linjen). Udelad "
        "pant, poser og betalingslinjer. Datoen står som regel som dag-måned-år. "
        "Kan en værdi ikke læses, så skriv null. Gæt ikke, heller ikke datoen."
    )


def _money(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int | float):
        number = float(value)
    else:
        text = str(value).strip().lower().replace("kr.", "").replace("kr", "").replace(" ", "")
        if "," in text and "." in text:
            text = text.replace(".", "").replace(",", ".")  # 1.234,50
        else:
            text = text.replace(",", ".")
        try:
            number = float(text)
        except ValueError:
            return None
    if number != number or number <= 0 or number > MAX_TOTAL:
        return None
    return round(number, 2)


def _day(value: Any) -> date | None:
    text = str(value or "").strip()
    for pattern in (
        r"(\d{4})[./-](\d{1,2})[./-](\d{1,2})",
        r"(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})",
    ):
        found = re.search(pattern, text)
        if not found:
            continue
        a, b, c = (int(x) for x in found.groups())
        year, month, day = (a, b, c) if a > 31 else (c if c > 99 else 2000 + c, b, a)
        try:
            return date(year, month, day)
        except ValueError:
            return None
    return None


def parse_receipt(text: str) -> Receipt:
    """Læs AI'ens svar. Kaster ValueError, hvis der ikke er noget brugbart i det."""
    data = extract_json(text)
    if not isinstance(data, dict):
        raise ValueError("no JSON object")
    receipt = Receipt(
        total=_money(data.get("total")),
        store=" ".join(str(data.get("store") or "").split())[:60],
        day=_day(data.get("date")),
    )
    rows = data.get("items")
    for raw in rows[:MAX_LINES] if isinstance(rows, list) else ():
        if not isinstance(raw, dict):
            continue
        line = " ".join(str(raw.get("text") or raw.get("name") or "").split())[:80]
        price = _money(raw.get("price"))
        if line and price is not None:
            receipt.lines.append(ReceiptLine(line, price))
    if not receipt.total and receipt.lines:
        receipt.total = round(sum(x.price for x in receipt.lines), 2)
    if not receipt.total:
        raise ValueError("no total")
    return receipt


def _words(text: str) -> set[str]:
    key = collapse(normalise_name(clean_name(text)))
    return {w for w in _WORD.findall(key) if len(w) >= 3 and w not in _NOISE}


def _score(item: set[str], line: set[str]) -> int:
    """Hvor godt en vare og en linje passer: ord, der er ens, eller hvor det ene starter det andet
    (bonen forkorter: "OKSEKØD" og "hakket oksekød", "KARTOF" og "kartofler")."""
    score = 0
    for a in item:
        for b in line:
            if a == b:
                score += 2
            elif (min(len(a), len(b)) >= 4 and (a.startswith(b) or b.startswith(a))) or (
                len(a) >= 6 and len(b) >= 6 and (a in b or b in a)
            ):
                score += 1
    return score


def match_lines(
    items: Iterable[tuple[str, str]],
    lines: Iterable[ReceiptLine],
    *,
    whole: Collection[str] = (),
) -> dict[str, ReceiptLine]:
    """Par varer på listen (nøgle, navn) med linjer på bonen. Kun sikre par: hver linje bruges
    højst én gang, og en vare, der passer lige godt med to linjer (eller omvendt), får ingen.

    For nøglerne i ``whole`` skal alle varens ord findes på linjen: "stødt kanel" er ikke
    "stødt nellike"."""
    items = [(key, _words(name)) for key, name in items]
    lines = list(lines)
    words = [_words(x.text) for x in lines]
    pairs: list[tuple[int, str, int]] = []
    for key, item_words in items:
        if not item_words:
            continue
        scores = [
            (_score(item_words, w), i)
            for i, w in enumerate(words)
            if key not in whole or all(_score({word}, w) for word in item_words)
        ]
        scores = [(s, i) for s, i in scores if s > 0]
        if not scores:
            continue
        scores.sort(reverse=True)
        if len(scores) > 1 and scores[0][0] == scores[1][0]:
            continue  # to linjer passer lige godt
        pairs.append((scores[0][0], key, scores[0][1]))
    pairs.sort(reverse=True)
    used_lines: set[int] = set()
    best_for_line: dict[int, int] = {}
    for score, _key, index in pairs:
        best_for_line[index] = max(best_for_line.get(index, 0), score)
    ties = {
        index
        for index, best in best_for_line.items()
        if sum(1 for s, _k, i in pairs if i == index and s == best) > 1
    }
    result: dict[str, ReceiptLine] = {}
    for _score_value, key, index in pairs:
        if index in used_lines or index in ties or key in result:
            continue
        used_lines.add(index)
        result[key] = lines[index]
    return result
