"""Hvor langt MenuMate er, mens menuen laves: "finder butikker", "har 3 af 7 retter" osv.

Forløbet melder sine skridt med ``report``. Den, der laver menuen (Home Assistant-laget), sætter
en modtager med ``listening`` og viser skridtet. Uden modtager sker der ingenting, så motoren
kan bruges og testes uden.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

ProgressFn = Callable[[str, dict[str, Any]], None]

_LISTENER: ContextVar[ProgressFn | None] = ContextVar("menumate_progress", default=None)

# Skridtene i den rækkefølge, de kommer, og hvilken slags arbejde kokken laver imens.
PHASES = {
    "stores": "market",
    "offers": "market",
    "ask": "ai",
    "got": "ai",
    "adjust": "ai",
    "prices": "shop",
    "cheapest": "shop",
    "home": "shop",
    "list": "shop",
    "review": "shop",
    "target": "ai",
}


def report(step: str, **values: Any) -> None:
    listener = _LISTENER.get()
    if listener is not None:
        listener(step, values)


@contextmanager
def listening(listener: ProgressFn) -> Iterator[None]:
    token = _LISTENER.set(listener)
    try:
        yield
    finally:
        _LISTENER.reset(token)
