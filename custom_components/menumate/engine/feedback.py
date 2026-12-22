"""Det, I siger om en ret, når I har spist den, så kokken bliver bedre til den næste menu.

En bedømmelse siger, om retten må komme igen. Feedbacken siger hvorfor: den tog for lang tid,
manglede smag eller var for dyr. Koden samler det til få, klare linjer til AI'en, det nyeste
først, så en lokal model ikke drukner i det.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, timedelta
from typing import Any

from .history import History, HistoryEntry, same_dish
from .i18n import msg

# Rækkefølgen er også rækkefølgen på kortet og i prompten.
TAGS = (
    "too_long",
    "too_hard",
    "bland",
    "too_strong",
    "too_expensive",
    "kids_liked",
    "easy",
)
GOOD = frozenset({"kids_liked", "easy"})
# Det ene udelukker det andet
OPPOSITES = {"bland": "too_strong", "too_strong": "bland", "easy": "too_hard", "too_hard": "easy"}
MAX_COMMENT = 160
KEEP_DAYS = 180
MAX_DISHES = 4  # pr. slags i prompten
MAX_COMMENTS = 5


def clean_tags(tags: Iterable[Any]) -> tuple[str, ...]:
    """Kun kendte ord, og det sidst valgte vinder over sin modsætning."""
    found: list[str] = []
    for tag in tags:
        if tag not in TAGS:
            continue
        found = [f for f in found if f not in (tag, OPPOSITES.get(tag))]
        found.append(tag)
    return tuple(t for t in TAGS if t in found)


def recent(history: History, today: date) -> list[HistoryEntry]:
    """Den nyeste feedback til hver ret, nyeste først."""
    oldest = today - timedelta(days=KEEP_DAYS)
    rows = sorted(
        (e for e in history.entries if e.has_feedback and e.served_on >= oldest),
        key=lambda e: (e.feedback_on or e.served_on, e.served_on),
        reverse=True,
    )
    found: list[HistoryEntry] = []
    for entry in rows:
        if not any(same_dish(entry.dish, f.dish) for f in found):
            found.append(entry)
    return found


def prompt_lines(history: History, today: date, language: str = "da") -> tuple[str, ...]:
    """Linjerne til AI'en. Navne på personer sendes ikke; kommentarer sendes, som de er skrevet."""
    rows = recent(history, today)
    lines = []
    for tag in TAGS:
        dishes = [e.dish for e in rows if tag in e.tags][:MAX_DISHES]
        if dishes:
            lines.append(msg(language, f"feedback_{tag}", dishes=", ".join(dishes)))
    comments = [f"{e.dish}: «{e.comment}»" for e in rows if e.comment][:MAX_COMMENTS]
    if comments:
        lines.append(msg(language, "feedback_comments", comments="; ".join(comments)))
    return (msg(language, "feedback_intro"), *lines) if lines else ()


def state(history: History, today: date) -> list[dict[str, Any]]:
    """Til kortet: hvad kokken har fået at vide."""
    return [
        {"dish": e.dish, "tags": list(e.tags), "comment": e.comment}
        for e in recent(history, today)[:12]
    ]
