"""Butiksvalg: højst et antal butikker, og 1-2 faste butikker, der altid skal med.

Koden vælger butikkerne før menuen laves. De butikker, der samlet har de billigste varer i
ugens aviser, kommer med; de faste butikker er altid med. Resten af forløbet (tilbud, priser,
indkøbsliste) kigger kun på de valgte butikker.
"""

from __future__ import annotations

import itertools
import math
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from .geo import NearbyChain
from .i18n import msg

MAX_FAVORITES = 2
# En fast butiks tilbud vælges, hvis det højst er så meget dyrere end det billigste.
FAVORITE_MARGIN = 0.2
# Så mange varer skal der mindst være fra hver fast butik, før den tæller som "fundet noget".
MIN_FAVORITE_ITEMS = 2
# En butik, der ikke er fast, kommer kun med, hvis der skal købes mindst så mange varer dér.
MIN_EXTRA_STORE_ITEMS = 3
# Så mange af en fast butiks tilbud nævnes for AI'en ud over dem, der alligevel er billigst.
FAVORITE_HINTS = 5
# Et tilbud, der findes i få butikker, tæller som en besparelse i forhold til dette tillæg.
_REFERENCE_MARKUP = 1.25
_MAX_COMBINATIONS = 5000

# Til valglisten i indstillingerne, før der er hentet butikker fra kilden.
COMMON_CHAINS: tuple[str, ...] = (
    "Netto",
    "REMA 1000",
    "føtex",
    "Bilka",
    "Lidl",
    "365discount",
    "Coop 365",
    "Meny",
    "SuperBrugsen",
    "Kvickly",
    "Dagli'Brugsen",
    "Fakta",
    "Løvbjerg",
    "Spar",
)


def _key(name: str) -> str:
    return re.sub(r"[^0-9a-zæøå]+", "", name.casefold())


def _parts(name: str) -> list[str]:
    return sorted(re.findall(r"[0-9]+|[a-zæøå]+", name.casefold()))


def same_store(wanted: str, actual: str) -> bool:
    """Passer det skrevne butiksnavn til kædens navn? "Rema" passer til "REMA 1000"."""
    a, b = _key(wanted), _key(actual)
    if not a or not b:
        return False
    if a == b or _parts(wanted) == _parts(actual):  # "discount 365" er 365discount
        return True
    return (len(a) >= 3 and a in b) or (len(b) >= 3 and b in a)


def clean_favorites(names: Iterable[str] | None) -> tuple[str, ...]:
    """Fjern tomme og dobbelte navne. Højst ``MAX_FAVORITES`` bevares ikke her: det kontrolleres
    i indstillingerne, så brugeren får en fejl i stedet for at miste et valg stille."""
    seen: dict[str, str] = {}
    for name in names or ():
        text = str(name).strip()
        if text and _key(text) not in seen:
            seen[_key(text)] = text
    return tuple(seen.values())


def store_choices(known: Sequence[str]) -> list[str]:
    """Navne til valglisten: de kendte kæder først, så de almindelige, der ikke allerede er med."""
    names = list(clean_favorites(known))
    for common in COMMON_CHAINS:
        if not any(same_store(common, n) for n in names):
            names.append(common)
    return names


@dataclass(frozen=True, slots=True)
class StorePlan:
    """Hvilke butikker der må handles i, og hvilke der er faste."""

    allowed_ids: tuple[str, ...] = ()
    allowed_names: tuple[str, ...] = ()
    favorite_ids: tuple[str, ...] = ()
    favorite_names: tuple[str, ...] = ()
    restricted: bool = False  # er der færre butikker end dem inden for radius?
    notes: tuple[str, ...] = ()


def _score(selection: Iterable[str], per_query: Sequence[dict[str, float]]) -> float:
    """Samlet relativ besparelse for en butiksgruppe: jo flere og billigere varer, jo højere."""
    chosen = set(selection)
    total = 0.0
    for prices in per_query:
        if not prices:
            continue
        reference = max(prices.values()) * _REFERENCE_MARKUP
        best = min((p for b, p in prices.items() if b in chosen), default=None)
        if best is not None and reference > 0:
            total += (reference - best) / reference
    return total


def _best_group(
    chains: Sequence[NearbyChain],
    forced: Sequence[str],
    slots: int,
    per_query: Sequence[dict[str, float]],
) -> list[str]:
    order = {c.business.id: i for i, c in enumerate(chains)}  # nærmeste først
    free = [c.business.id for c in chains if c.business.id not in forced]
    slots = min(slots, len(free))
    if slots <= 0:
        return list(forced)

    def rank(group: Sequence[str]) -> tuple[float, int]:
        return (-_score([*forced, *group], per_query), sum(order[i] for i in group))

    if math.comb(len(free), slots) <= _MAX_COMBINATIONS:
        best = min(itertools.combinations(free, slots), key=rank)
        return [*forced, *best]
    group: list[str] = []
    for _ in range(slots):
        pick = min((i for i in free if i not in group), key=lambda i: rank([*group, i]))
        group.append(pick)
    return [*forced, *group]


def plan_stores(
    chains: Sequence[NearbyChain],
    prices: Sequence[dict[str, float]],
    favorites: Iterable[str] | None,
    max_stores: int,
    language: str = "da",
) -> StorePlan:
    """Vælg butikkerne.

    ``prices`` har ét led pr. søgeord: kædens id → billigste enhedspris for det søgeord. Faste
    butikker, der ikke ligger inden for radius, springes over med en note.
    """
    if not chains:
        return StorePlan()
    notes: list[str] = []

    fav_chains: list[NearbyChain] = []
    for wanted in clean_favorites(favorites)[:MAX_FAVORITES]:
        exact = [c for c in chains if _key(c.business.name) == _key(wanted)]
        fuzzy = [c for c in chains if same_store(wanted, c.business.name)]
        match = (exact or fuzzy or [None])[0]
        if match is None:
            notes.append(msg(language, "store_missing", name=wanted))
        elif match not in fav_chains:
            fav_chains.append(match)
    favorite_ids = [c.business.id for c in fav_chains]

    limit = int(max_stores) if max_stores else 0
    if 0 < limit < len(favorite_ids):
        notes.append(msg(language, "limit_raised", limit=limit, count=len(favorite_ids)))
        limit = len(favorite_ids)

    if limit and limit < len(chains):
        allowed = _best_group(chains, favorite_ids, limit - len(favorite_ids), prices)
        restricted = True
    else:
        allowed = [c.business.id for c in chains]
        restricted = False

    by_id = {c.business.id: c.business.name for c in chains}
    ordered = [c.business.id for c in chains if c.business.id in allowed]
    names = tuple(by_id[i] for i in ordered)
    if restricted:
        label = ", ".join(
            msg(language, "favorite_mark", name=by_id[i]) if i in favorite_ids else by_id[i]
            for i in ordered
        )
        count = len(ordered)
        notes.insert(
            0,
            msg(language, "stores_one" if count == 1 else "stores_many", count=count, label=label),
        )
    elif favorite_ids:
        notes.insert(
            0, msg(language, "favorites_line", names=", ".join(by_id[i] for i in favorite_ids))
        )
    return StorePlan(
        allowed_ids=tuple(ordered),
        allowed_names=names,
        favorite_ids=tuple(favorite_ids),
        favorite_names=tuple(by_id[i] for i in favorite_ids),
        restricted=restricted,
        notes=tuple(notes),
    )


def main_store(
    plan: StorePlan, chains: Sequence[NearbyChain], offer_stores: Iterable[str | None]
) -> tuple[str, str] | None:
    """Butikken, hvor varer uden tilbud købes, så hver vare hører til én butik.

    Den første faste butik vinder. Ellers den butik, der alligevel har flest varer på listen
    (``offer_stores`` er id'erne på butikkerne for varer med tilbud), og ved lighed den nærmeste.
    Returnerer (id, navn), eller ``None`` hvis der ikke er nogen butikker.
    """
    allowed = [c for c in chains if not plan.allowed_ids or c.business.id in plan.allowed_ids]
    if not allowed:
        return None
    by_id = {c.business.id: c.business.name for c in allowed}
    for business_id in plan.favorite_ids:
        if business_id in by_id:
            return business_id, by_id[business_id]
    counts: dict[str, int] = {}
    for business_id in offer_stores:
        if business_id in by_id:
            counts[business_id] = counts.get(business_id, 0) + 1
    # ``allowed`` er sorteret nærmest først, og ``max`` tager den første ved lighed.
    best = max(allowed, key=lambda c: counts.get(c.business.id, 0))
    return best.business.id, best.business.name


def stores_line(
    plan: StorePlan, used_ids: Iterable[str | None], language: str = "da"
) -> tuple[str, str] | None:
    """(den gamle linje, den nye) om butikkerne, når indkøbslisten bruger færre end planlagt.

    Butikkerne vælges, før menuen laves. Bliver en butik ikke brugt alligevel (fx fordi der kun
    var én vare dér), skal noten ikke sige, at der handles i den. Faste butikker står altid med.
    """
    if not plan.restricted or not plan.allowed_ids:
        return None
    used = set(used_ids)
    names = dict(zip(plan.allowed_ids, plan.allowed_names, strict=False))

    def line(ids: list[str]) -> str:
        label = ", ".join(
            msg(language, "favorite_mark", name=names[i]) if i in plan.favorite_ids else names[i]
            for i in ids
        )
        key = "stores_one" if len(ids) == 1 else "stores_many"
        return msg(language, key, count=len(ids), label=label)

    keep = [i for i in plan.allowed_ids if i in plan.favorite_ids or i in used]
    if not keep or len(keep) == len(plan.allowed_ids):
        return None
    return line(list(plan.allowed_ids)), line(keep)
