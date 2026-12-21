"""Kokken: navnet og de små tekster, der står, mens menuen laves.

Teksterne følger det, MenuMate faktisk laver: først butikker og tilbud, så AI'en, der finder på
retter. Navnet kan ændres i indstillingerne, fx til "Bent". Så står der "Bent bladrer i
tilbudsaviserne".
"""

from __future__ import annotations

import random

MAX_NAME = 30

DEFAULT_NAME = {"da": "Kokken", "en": "The chef"}

PHRASES: dict[str, dict[str, tuple[str, ...]]] = {
    "da": {
        "market": (
            "{chef} bladrer i tilbudsaviserne",
            "{chef} tjekker, hvad der er på tilbud",
            "{chef} finder butikkerne frem",
            "{chef} jagter de billigste varer",
        ),
        "ai": (
            "{chef} smager på saucen",
            "{chef} rører i gryderne",
            "{chef} hakker løg og tænker",
            "{chef} bladrer i kogebøgerne",
            "{chef} varmer panden op",
            "{chef} prøver en ny idé af",
            "{chef} smager til med salt og peber",
            "{chef} skriver opskrifterne ned",
        ),
        "shop": (
            "{chef} skriver indkøbssedlen",
            "{chef} regner på priserne",
            "{chef} tæller kartofler",
        ),
    },
    "en": {
        "market": (
            "{chef} is browsing the weekly offers",
            "{chef} is checking what is on offer",
            "{chef} is finding the stores",
            "{chef} is hunting for bargains",
        ),
        "ai": (
            "{chef} is tasting the sauce",
            "{chef} is stirring the pots",
            "{chef} is chopping onions and thinking",
            "{chef} is leafing through cookbooks",
            "{chef} is heating the pan",
            "{chef} is trying out a new idea",
            "{chef} is seasoning to taste",
            "{chef} is writing down the recipes",
        ),
        "shop": (
            "{chef} is writing the shopping list",
            "{chef} is doing the sums",
            "{chef} is counting potatoes",
        ),
    },
}


def chef_name(name: str | None, language: str) -> str:
    """Det navn, kokken har: det, man har valgt, ellers "Kokken"."""
    clean = " ".join(str(name or "").split())[:MAX_NAME]
    return clean or DEFAULT_NAME.get(language, DEFAULT_NAME["en"])


def phrase(phase: str, chef: str, language: str, n: int | None = None) -> str:
    """En tekst til det, kokken laver nu. ``n`` vælger den n'te (ellers en tilfældig)."""
    options = PHRASES.get(language, PHRASES["en"]).get(phase) or ("{chef}",)
    text = options[(n - 1) % len(options)] if n else random.choice(options)
    return text.format(chef=chef)
