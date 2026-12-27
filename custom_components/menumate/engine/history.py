"""Hvad har vi spist, og hvad synes vi om det? Styrer, hvornår en ret må komme igen."""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from functools import lru_cache
from typing import Any

from .models import Verdict

_STOPWORDS = frozenset(
    {
        "med",
        "og",
        "i",
        "på",
        "af",
        "til",
        "à",
        "a",
        "la",
        "en",
        "et",
        "den",
        "det",
        "de",
        "fra",
        "som",
    }
)
SIMILARITY_THRESHOLD = 0.75


@lru_cache(maxsize=4096)
def dish_tokens(name: str) -> frozenset[str]:
    """Ordene i et retnavn uden fyldord, så "Bolognese med spaghetti" og
    "Spaghetti bolognese" regnes for den samme ret."""
    words = re.findall(r"[\wæøå]+", name.casefold())
    return frozenset(w for w in words if w not in _STOPWORDS and len(w) > 1)


def same_dish(a: str, b: str) -> bool:
    if a == b:
        return True
    ta, tb = dish_tokens(a), dish_tokens(b)
    if not ta or not tb:
        return a.strip().casefold() == b.strip().casefold()
    overlap = len(ta & tb) / len(ta | tb)
    if overlap >= SIMILARITY_THRESHOLD:
        return True
    # Sammensatte ord: "ristede tomater" og "ristede stilktomater" er den samme ret.
    from .similarity import names_overlap

    return names_overlap(a, b, 0.85)


@dataclass(frozen=True, slots=True)
class HistoryEntry:
    """En ret, der er (eller har været) på menuen, og hvad man synes om den."""

    dish: str
    served_on: date
    verdict: Verdict | None = None
    disliked_by: tuple[str, ...] = ()  # person-id'er. Tom + dislike = hele husstanden
    rated_on: date | None = None
    tags: tuple[str, ...] = ()  # hvorfor, fx "too_long"; se ``feedback``
    comment: str = ""
    feedback_on: date | None = None

    @property
    def has_feedback(self) -> bool:
        return bool(self.tags or self.comment)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "dish": self.dish,
            "served_on": self.served_on.isoformat(),
            "verdict": self.verdict.value if self.verdict else None,
            "disliked_by": list(self.disliked_by),
            "rated_on": self.rated_on.isoformat() if self.rated_on else None,
        }
        if self.has_feedback:
            data["tags"] = list(self.tags)
            data["comment"] = self.comment
            data["feedback_on"] = self.feedback_on.isoformat() if self.feedback_on else None
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> HistoryEntry:
        verdict = data.get("verdict")
        rated = data.get("rated_on")
        told = data.get("feedback_on")
        return cls(
            dish=str(data["dish"]),
            served_on=date.fromisoformat(data["served_on"]),
            verdict=Verdict(verdict) if verdict else None,
            disliked_by=tuple(str(x) for x in data.get("disliked_by", [])),
            rated_on=date.fromisoformat(rated) if rated else None,
            tags=tuple(str(t) for t in data.get("tags") or ()),
            comment=str(data.get("comment") or ""),
            feedback_on=date.fromisoformat(told) if told else None,
        )


@dataclass(frozen=True, slots=True)
class RepeatRules:
    """Hvor længe skal der gå, før en ret kommer igen?"""

    repeat_weeks: int = 3  # almindelig ret
    hit_repeat_weeks: int | None = None  # standard: halvdelen af repeat_weeks
    dislike_block_weeks: int | None = 12  # None = aldrig igen
    partial_dislike_factor: float = 0.5  # hvis kun nogle ikke kan lide den

    def __post_init__(self) -> None:
        if self.repeat_weeks < 0:
            raise ValueError("repeat_weeks må ikke være negativ")
        if self.dislike_block_weeks is not None and self.dislike_block_weeks < 0:
            raise ValueError("dislike_block_weeks må ikke være negativ")
        if not 0 < self.partial_dislike_factor <= 1:
            raise ValueError("partial_dislike_factor skal være mellem 0 og 1")

    @property
    def hit_weeks(self) -> int:
        if self.hit_repeat_weeks is not None:
            return self.hit_repeat_weeks
        return max(0, self.repeat_weeks // 2)


@dataclass(frozen=True, slots=True)
class BlockInfo:
    blocked: bool
    reason: str = ""
    until: date | None = None  # None og blocked=True: blokeret for altid
    disliked: bool = False  # spærret, fordi nogen ikke kan lide den, ikke kun for nylig spist


@dataclass(slots=True)
class History:
    """Alle retter, der har været på menuen."""

    entries: list[HistoryEntry] = field(default_factory=list)

    # --- læsning ---------------------------------------------------------

    def latest_for(self, dish: str) -> HistoryEntry | None:
        matches = [e for e in self.entries if same_dish(e.dish, dish)]
        if not matches:
            return None
        return max(matches, key=lambda e: (e.served_on, e.rated_on or date.min))

    def check(self, dish: str, today: date, rules: RepeatRules) -> BlockInfo:
        """Må retten være på menuen i dag?"""
        entry = self.latest_for(dish)
        if entry is None:
            return BlockInfo(False)

        if entry.verdict is Verdict.DISLIKE:
            if rules.dislike_block_weeks is None:
                if entry.disliked_by:
                    # Kun nogle kan ikke lide den: blokér ikke for altid.
                    weeks = max(1, round(52 * rules.partial_dislike_factor))
                else:
                    return BlockInfo(
                        True, "Ingen kan lide den, og den må ikke komme igen", disliked=True
                    )
            else:
                weeks = rules.dislike_block_weeks
                if entry.disliked_by:
                    weeks = round(weeks * rules.partial_dislike_factor)
            reason = (
                "Ikke populær i husstanden" if not entry.disliked_by else "Nogle kan ikke lide den"
            )
        elif entry.verdict is Verdict.HIT:
            weeks = rules.hit_weeks
            reason = "Hit, men spist for nylig"
        else:
            weeks = rules.repeat_weeks
            reason = "Spist for nylig"

        until = entry.served_on + timedelta(weeks=weeks)
        if today < until:
            return BlockInfo(True, reason, until, entry.verdict is Verdict.DISLIKE)
        return BlockInfo(False)

    def blocked_dishes(self, today: date, rules: RepeatRules) -> list[tuple[str, BlockInfo]]:
        """Retter, der lige nu er spærret, en gang pr. ret."""
        result: list[tuple[str, BlockInfo]] = []
        seen: list[str] = []
        for entry in sorted(self.entries, key=lambda e: e.served_on, reverse=True):
            if any(same_dish(entry.dish, s) for s in seen):
                continue
            seen.append(entry.dish)
            info = self.check(entry.dish, today, rules)
            if info.blocked:
                result.append((entry.dish, info))
        return result

    def liked_dishes(self) -> list[str]:
        """Retter, som senest blev bedømt som hit. De nyeste først."""
        result: list[str] = []
        for entry in self.entries:
            if entry.verdict is Verdict.HIT and self.latest_for(entry.dish) is entry:
                result.append(entry.dish)
        return result[::-1]

    def dislikes_of(self, person_id: str, household_ids: set[str]) -> list[str]:
        """Retter, som en bestemt person ikke kan lide (mest til visning)."""
        result: list[str] = []
        for entry in self.entries:
            if entry.verdict is not Verdict.DISLIKE or self.latest_for(entry.dish) is not entry:
                continue
            who = set(entry.disliked_by) if entry.disliked_by else household_ids
            if person_id in who:
                result.append(entry.dish)
        return result

    # --- skrivning -------------------------------------------------------

    def record_served(self, dish: str, served_on: date) -> HistoryEntry:
        """Notér, at en ret er sat på menuen. Findes den allerede samme dag, sker intet."""
        for entry in self.entries:
            if entry.served_on == served_on and same_dish(entry.dish, dish):
                return entry
        entry = HistoryEntry(dish=dish, served_on=served_on)
        self.entries.append(entry)
        return entry

    def rate(
        self,
        dish: str,
        verdict: Verdict,
        today: date,
        *,
        disliked_by: tuple[str, ...] = (),
        served_on: date | None = None,
    ) -> HistoryEntry:
        """Bedøm en ret. Gælder den seneste gang, retten var på menuen."""
        if verdict is not Verdict.DISLIKE and disliked_by:
            raise ValueError("Kun 'kan ikke lide' kan have personer knyttet")

        index = None
        for i, entry in enumerate(self.entries):
            if not same_dish(entry.dish, dish):
                continue
            if served_on is not None and entry.served_on != served_on:
                continue
            if index is None or entry.served_on >= self.entries[index].served_on:
                index = i

        if index is None:
            new = HistoryEntry(
                dish=dish,
                served_on=served_on or today,
                verdict=verdict,
                disliked_by=tuple(dict.fromkeys(disliked_by)),
                rated_on=today,
            )
            self.entries.append(new)
            return new

        updated = replace(
            self.entries[index],
            verdict=verdict,
            disliked_by=tuple(dict.fromkeys(disliked_by)),
            rated_on=today,
        )
        self.entries[index] = updated
        return updated

    def feedback_for(self, dish: str) -> HistoryEntry | None:
        """Den nyeste feedback til retten."""
        found = [e for e in self.entries if e.has_feedback and same_dish(e.dish, dish)]
        return max(found, key=lambda e: (e.feedback_on or e.served_on, e.served_on), default=None)

    def give_feedback(
        self,
        dish: str,
        tags: tuple[str, ...],
        comment: str,
        today: date,
        *,
        served_on: date | None = None,
    ) -> None:
        """Sæt feedback på den seneste gang, retten var på menuen. Gammel feedback erstattes, så
        kokken kun hører det, I mener nu."""
        target = next(
            (e for e in self.entries if e.served_on == served_on and same_dish(e.dish, dish)),
            None,
        ) or self.latest_for(dish)
        if target is None:
            target = HistoryEntry(dish=dish, served_on=served_on or today)
            self.entries.append(target)
        self.entries = [
            replace(
                e,
                tags=tags if e is target else (),
                comment=comment if e is target else "",
                feedback_on=today if e is target and (tags or comment) else None,
            )
            if e is target or (e.has_feedback and same_dish(e.dish, dish))
            else e
            for e in self.entries
        ]

    def forget(self, dish: str) -> int:
        """Glem alt om en ret. Returnerer antal slettede poster."""
        before = len(self.entries)
        self.entries = [e for e in self.entries if not same_dish(e.dish, dish)]
        return before - len(self.entries)

    def prune(self, today: date, keep_days: int = 730) -> None:
        """Fjern gamle poster, men behold bedømte retter, som stadig blokerer for altid."""
        cutoff = today - timedelta(days=keep_days)
        self.entries = [
            e
            for e in self.entries
            if e.served_on >= cutoff or (e.verdict is Verdict.DISLIKE and not e.disliked_by)
        ]

    def remove_person(self, person_id: str) -> None:
        """Fjern en person fra alle bedømmelser (når personen slettes)."""
        cleaned: list[HistoryEntry] = []
        for entry in self.entries:
            if person_id not in entry.disliked_by:
                cleaned.append(entry)
                continue
            remaining = tuple(p for p in entry.disliked_by if p != person_id)
            if remaining:
                cleaned.append(replace(entry, disliked_by=remaining))
            else:
                # Ingen tilbage, som kunne lide det: bedømmelsen mister sin mening.
                cleaned.append(replace(entry, verdict=None, disliked_by=(), rated_on=None))
        self.entries = cleaned

    # --- lagring ---------------------------------------------------------

    def to_list(self) -> list[dict[str, Any]]:
        return [e.to_dict() for e in sorted(self.entries, key=lambda e: e.served_on)]

    @classmethod
    def from_list(cls, data: list[dict[str, Any]] | None) -> History:
        return cls([HistoryEntry.from_dict(d) for d in data or []])
