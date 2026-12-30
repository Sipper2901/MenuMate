"""Frugt og grønt, der er i sæson i Danmark, måned for måned.

Det er danske varer fra friland, drivhus eller vinterlager. Varer fra udlandet kan købes hele
året, så listen er et forslag til kokken og ikke en grænse."""

from __future__ import annotations

from collections.abc import Iterable

from .allergy import allergens_in_name
from .avoid import avoids_name

MOST = 20  # så mange nævnes højst, for i september er næsten alt i sæson
# (dansk, engelsk, første måned, sidste måned). 10-3 går hen over nytår
SEASON = [
    ("ramsløg", "wild garlic", 4, 5), ("rabarber", "rhubarb", 4, 6),
    ("asparges", "asparagus", 5, 6), ("nye kartofler", "new potatoes", 6, 7),
    ("jordbær", "strawberries", 6, 7), ("friske ærter", "garden peas", 6, 7),
    ("radiser", "radishes", 5, 9), ("spinat", "spinach", 5, 10),
    ("forårsløg", "spring onions", 5, 10), ("spidskål", "pointed cabbage", 5, 10),
    ("blomkål", "cauliflower", 6, 10), ("broccoli", "broccoli", 6, 10),
    ("agurker", "cucumbers", 4, 9), ("tomater", "tomatoes", 6, 10),
    ("squash", "courgettes", 7, 9), ("grønne bønner", "green beans", 7, 9),
    ("hindbær", "raspberries", 7, 8), ("kirsebær", "cherries", 7, 8),
    ("fennikel", "fennel", 7, 10), ("bladselleri", "celery", 7, 10),
    ("kantareller", "chanterelles", 7, 10), ("majs", "sweetcorn", 8, 9),
    ("blommer", "plums", 8, 9), ("brombær", "blackberries", 8, 9),
    ("pærer", "pears", 9, 11), ("græskar", "pumpkin", 9, 12),
    ("jordskokker", "Jerusalem artichokes", 10, 4), ("grønkål", "kale", 10, 3),
    ("rosenkål", "Brussels sprouts", 10, 2), ("porrer", "leeks", 8, 4),
    ("pastinakker", "parsnips", 9, 4), ("persillerod", "parsley root", 9, 4),
    ("knoldselleri", "celeriac", 9, 4), ("rødbeder", "beetroot", 7, 4),
    ("hvidkål", "white cabbage", 7, 3), ("rødkål", "red cabbage", 8, 3),
    ("savoykål", "savoy cabbage", 8, 2), ("gulerødder", "carrots", 6, 3),
    ("æbler", "apples", 8, 2),
]  # fmt: skip


def _length(first: int, last: int) -> int:
    return (last - first) % 12


def in_season(
    month: int,
    language: str = "da",
    avoid: Iterable[str] = (),
    allergies: Iterable[str] = (),
) -> tuple[str, ...]:
    """Det, der er i sæson. Det med den korteste sæson først, for det er det, der haster."""
    avoid, allergies = tuple(avoid), tuple(allergies)
    rows = [
        (_length(first, last), da, en)
        for da, en, first, last in SEASON
        if (month - first) % 12 <= _length(first, last)
        and not any(avoids_name(n, avoid) or allergens_in_name(n, allergies) for n in (da, en))
    ]
    rows.sort(key=lambda r: r[0])
    return tuple(da if language == "da" else en for _, da, en in rows[:MOST])
