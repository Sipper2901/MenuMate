"""Brug det op: en menu af det, I har hjemme, hvor der skal købes så lidt som muligt.

Kokken laver flere forslag, end der er brug for, og her vælges dem, der bruger mest hjemmefra og
kræver færrest indkøb. Det, én ret bruger, er der ikke til den næste."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace

from .ai_output import Dish
from .packs import MEAT_PACKS_KG
from .pantry import Pantry
from .shopping import build_shopping_list


def all_first(pantry: Pantry) -> Pantry:
    """Lageret, hvor alt skal bruges, også det i fryseren. Det rigtige lager røres ikke."""
    return Pantry([replace(i, use_first=True) for i in pantry.items])


def used_from(dishes: Iterable[Dish], pantry: Pantry) -> set[str]:
    """Navnene på det hjemme, retterne bruger."""
    found = (pantry.find(i.match_name) for d in dishes for i in d.ingredients)
    return {item.name for item in found if item is not None}


def choose_home(
    dishes: list[Dish],
    count: int,
    pantry: Pantry,
    units: float,
    *,
    staples: tuple[str, ...] = (),
    language: str = "da",
    packs: tuple[float, ...] = MEAT_PACKS_KG,
) -> list[Dish]:
    """De ``count`` retter, der tilsammen bruger mest op og kræver færrest indkøb.

    Noget med en dato tæller dobbelt. Rækkefølgen fra kokken afgør det, når to står lige."""
    dated = {i.name for i in pantry.items if i.expires}
    chosen: list[int] = []

    def score(picked: list[int]) -> int:
        rows = [dishes[i] for i in picked]
        used = used_from(rows, pantry)
        # Med et tomt opslag efter tilbud er det kun antallet af varer, der bliver regnet ud
        buy = build_shopping_list(
            rows, units, pantry, {}, staples=staples, language=language, packs=packs
        ).to_buy
        return len(buy) - len(used) - len(used & dated)

    while len(chosen) < min(count, len(dishes)):
        left = [i for i in range(len(dishes)) if i not in chosen]
        chosen.append(min(left, key=lambda i: (score([*chosen, i]), i)))
    return [dishes[i] for i in sorted(chosen)]
