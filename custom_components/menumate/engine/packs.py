"""Hvor meget man faktisk køber: varer sælges i pakker, ikke i det gram, opskriften skal bruge.

Kød købes typisk i bakker på 450, 700 eller 800 g. Skal menuen bruge 500 g hakket oksekød, købes
der en bakke på 700 g, og de 200 g, der er tilovers, kommer på lageret, når varen krydses af.
Andre varer (mælk, fløde, pasta ...) bruger den almindelige pakke fra ``ingredients``.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from itertools import combinations_with_replacement

from .ingredients import normalise_name, package_size
from .similarity import protein_group

# Almindelige bakker med kød i kg.
MEAT_PACKS_KG: tuple[float, ...] = (0.45, 0.7, 0.8)
MEAT_GROUPS = frozenset({"kylling", "kalkun", "svin", "lam", "okse", "hakket kød"})
# Kød, der ikke sælges i de bakker (pålæg, pølser, hele fugle ...).
_NOT_TRAYS = (
    "bacon",
    "skinke",
    "pølse",
    "spegepølse",
    "pålæg",
    "hel kylling",
    "helt",
    "hel ",
    "steg ",
    *("culotte", "roastbeef", "entrecot", "entrecôt", "ribeye", "steak", "spareribs", "pancetta"),
    *("kassler", "suppehøne", "hamburgerryg"),
)
MAX_PACKS = 4
# Mindre end det tilovers regnes ikke som en rest (afrunding).
MIN_REST = {"kg": 0.02, "l": 0.02, "stk": 0.5}


@dataclass(frozen=True, slots=True)
class PackPlan:
    """Det, der købes: ``packs`` er pakkernes størrelser, ``total`` summen i varens enhed."""

    packs: tuple[float, ...]
    unit: str

    @property
    def total(self) -> float:
        return round(sum(self.packs), 4)

    def rest(self, need: float) -> float:
        """Hvad der er tilovers, når ``need`` er brugt."""
        left = round(self.total - need, 4)
        return left if left >= MIN_REST.get(self.unit, 0.0) else 0.0


def is_meat_tray(name: str) -> bool:
    """Kød, der sælges i bakker (hakket kød, kyllingebryst, mørbrad ...)."""
    key = normalise_name(name)
    if any(word in f"{key} " for word in _NOT_TRAYS):
        return False
    return protein_group(key) in MEAT_GROUPS


def _best_trays(amount: float, sizes: tuple[float, ...]) -> tuple[float, ...]:
    """Den kombination af bakker, der giver mindst spild. Ved samme spild: færrest bakker."""
    best: tuple[float, int, tuple[float, ...]] | None = None
    for n in range(1, MAX_PACKS + 1):
        for combo in combinations_with_replacement(sorted(sizes, reverse=True), n):
            total = sum(combo)
            if total + 1e-9 < amount:
                continue
            key = (round(total - amount, 4), n, combo)
            if best is None or key[:2] < best[:2]:
                best = key
    if best is not None:
        return best[2]
    # Meget store mængder: fyld op med den største bakke.
    largest = max(sizes)
    return (largest,) * math.ceil(amount / largest - 1e-9)


def parse_packs(text: object) -> tuple[float, ...]:
    """ "450, 700, 800" (gram) -> (0.45, 0.7, 0.8). Ugyldigt eller tomt giver standarden."""
    sizes = []
    for part in re.split(r"[,;/\s]+", str(text or "")):
        part = part.strip().lower().removesuffix("g").replace(",", ".")
        try:
            grams = float(part)
        except ValueError:
            continue
        if 50 <= grams <= 5000:
            sizes.append(round(grams / 1000, 3))
    return tuple(sorted(set(sizes))[:6]) or MEAT_PACKS_KG


def format_packs(sizes: tuple[float, ...]) -> str:
    return ", ".join(f"{round(s * 1000):g}" for s in sizes)


def pack_plan(
    name: str,
    amount: float | None,
    unit: str | None,
    meat_packs: tuple[float, ...] = MEAT_PACKS_KG,
) -> PackPlan | None:
    """Hvad man køber for at have ``amount`` af varen. None, hvis varen ikke har en fast pakke."""
    if amount is None or unit is None or amount <= 0:
        return None
    if unit == "kg" and is_meat_tray(name):
        return PackPlan(_best_trays(amount, meat_packs or MEAT_PACKS_KG), "kg")
    size = package_size(name)
    if size is None or size[1] != unit:
        return None
    per, _ = size
    count = max(1, math.ceil(amount / per - 1e-6))
    return PackPlan((per,) * count, unit)
