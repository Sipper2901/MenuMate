"""Lav mad én gang, og spis flere: ekstra måltider til fryseren.

På en dag kan man vælge at lave 1-4 ekstra måltider. De kommer med på indkøbslisten, og når retten
er lavet, ligger de i fryseren som færdige måltider, der kan lægges på en anden dag. Så skal der
hverken købes ind eller laves mad den dag.

``MenuMateManager`` arver fra klassen her."""

from __future__ import annotations

import uuid
from dataclasses import replace
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .const import CONF_BATCH_DAY, CONF_BATCH_MEALS, DAY_KEYS
from .engine.ai_output import Dish
from .engine.planner import PlannedDinner

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

MAX_FREEZE = 4
MAX_AHEAD = 30  # så langt frem kan et måltid lægges på en dag
KEEP_STASHED = 60
OLD_DAYS = 90  # derefter siger kortet, at det bør spises: smagen bliver dårligere


class FreezerMixin(_Base):
    def setup_freezer(self) -> None:
        # {"id", "dish", "meals", "made", "eaten": [dato]}
        self.meals: list[dict[str, Any]] = []
        self.stashed: list[str] = []  # dage, hvis ekstra måltider er lagt i fryseren

    def load_freezer(self, data: dict[str, Any]) -> None:
        self.stashed = [str(x) for x in data.get("stashed") or []]
        self.meals = []
        for raw in data.get("meals") or []:
            try:
                self.meals.append(
                    {
                        "id": str(raw["id"]),
                        "dish": Dish.from_dict(raw["dish"]),
                        "meals": int(raw["meals"]),
                        "made": date.fromisoformat(raw["made"]),
                        "eaten": [str(x) for x in raw.get("eaten") or []],
                    }
                )
            except (KeyError, TypeError, ValueError):
                continue

    def save_freezer(self) -> dict[str, Any]:
        oldest = (dt_util.now().date() - timedelta(days=KEEP_STASHED)).isoformat()
        self.stashed = [x for x in self.stashed if x >= oldest]
        return {
            "stashed": self.stashed,
            "meals": [
                {**m, "dish": m["dish"].to_dict(), "made": m["made"].isoformat()}
                for m in self.meals
            ],
        }

    # --- fast dag ---------------------------------------------------------------------

    @property
    def batch(self) -> tuple[int, int] | None:
        """(ugedag, ekstra måltider), når der altid skal laves til fryseren på den dag."""
        day = str(self.options.get(CONF_BATCH_DAY) or "off")
        try:
            meals = int(self.options.get(CONF_BATCH_MEALS) or 2)
        except (TypeError, ValueError):
            meals = 2
        if day not in DAY_KEYS:
            return None
        return DAY_KEYS.index(day), max(1, min(meals, MAX_FREEZE))

    def batch_settings(self) -> dict[str, Any]:
        """Køkkenets indstillinger, og på den faste dag noget, der er godt at fryse."""
        found = self.kitchen_settings()
        if self.batch and self.batch[0] not in dict(found["themes"]):
            found["themes"] = (*found["themes"], (self.batch[0], self.tr("batch_theme")))
        return {**found, "batch": self.batch}

    async def async_set_batch(self, day: str, meals: int = 2) -> None:
        self._set_options(**{CONF_BATCH_DAY: day, CONF_BATCH_MEALS: meals})
        self.notify()

    # --- lav ekstra --------------------------------------------------------------------

    async def async_set_freeze(self, day: date, meals: int) -> None:
        """Lav ``meals`` ekstra måltider til fryseren den dag. 0 = kun til dagen selv."""
        dinner = self._open_dinner(day)
        if dinner.freeze == meals:
            return
        await self._recount(
            [replace(d, freeze=meals) if d.day == day else d for d in self.dinners], quiet=True
        )

    def stash(self, dinner: PlannedDinner) -> None:
        """Retten er lavet: læg de ekstra måltider i fryseren. Kun én gang pr. dag."""
        key = dinner.day.isoformat()
        if not dinner.freeze or dinner.is_leftovers or key in self.stashed:
            return
        self.stashed.append(key)
        self.meals.append(
            {
                "id": uuid.uuid4().hex[:8],
                "dish": dinner.dish,
                "meals": dinner.freeze,
                "made": dinner.day,
                "eaten": [],
            }
        )

    def check_unstash(self, day: date) -> None:
        """Er et af måltiderne spist eller lagt på en dag, kan madlavningen ikke fortrydes."""
        for meal in self.meals:
            if meal["made"] == day and (meal["eaten"] or self._planned(meal["id"])):
                raise ServiceValidationError(self.tr("freezer_used", dish=meal["dish"].name))

    def unstash(self, day: date) -> None:
        self.stashed = [x for x in self.stashed if x != day.isoformat()]
        self.meals = [m for m in self.meals if m["made"] != day]

    # --- spis af det ---------------------------------------------------------------------

    def _planned(self, meal_id: str) -> list[date]:
        """Dage, måltidet er lagt på og ikke spist endnu."""
        eaten = next((m["eaten"] for m in self.meals if m["id"] == meal_id), [])
        return [
            d.day
            for d in self.dinners
            if d.frozen == meal_id
            and d.day.isoformat() not in eaten
            and d.day.isoformat() not in self.skipped
        ]

    def _left(self, meal: dict[str, Any]) -> int:
        return meal["meals"] - len(meal["eaten"]) - len(self._planned(meal["id"]))

    def _meal(self, meal_id: str) -> dict[str, Any]:
        meal = next((m for m in self.meals if m["id"] == meal_id), None)
        if meal is None:
            raise ServiceValidationError(self.tr("freezer_unknown"))
        return meal

    async def async_eat_frozen(self, meal_id: str, day: date) -> None:
        """Læg et færdigt måltid på dagen. Står der en ret, ryger den ud, og dens varer med."""
        meal = self._meal(meal_id)
        if self._lock.locked():
            raise ServiceValidationError(self.tr("busy"))
        today = dt_util.now().date()
        if not today <= day <= today + timedelta(days=MAX_AHEAD):
            raise ServiceValidationError(self.tr("extra_day", n=MAX_AHEAD))
        key = day.isoformat()
        if key in self.cooked:
            raise ServiceValidationError(self.tr("easy_cooked"))
        if day <= meal["made"]:
            raise ServiceValidationError(self.tr("freezer_same_day"))
        if self._left(meal) < 1:
            raise ServiceValidationError(self.tr("freezer_empty"))
        self.refuse_unsafe(meal["dish"], day)
        old = next((d for d in self.dinners if d.day == day), None)
        dinners, _ = self._without(day)
        if old is not None and old.counts:
            self._unserve(old)
        base = old or PlannedDinner(day, meal["dish"])
        new = replace(
            base, dish=meal["dish"], leftovers_from=meal["made"], frozen=meal["id"], freeze=0
        )
        self.milk_ok.pop(key, None)
        for days in (self.skipped, self.shifted, self.carried):
            days.discard(key)
        self.eating_out.pop(key, None)
        self.history.record_served(new.dish.name, day)
        await self._recount([*dinners, new], quiet=True)

    async def async_remove_frozen(self, meal_id: str) -> None:
        """Ét måltid er spist uden for menuen eller smidt ud."""
        meal = self._meal(meal_id)
        if self._left(meal) < 1:
            raise ServiceValidationError(self.tr("freezer_empty"))
        meal["meals"] -= 1
        self._tidy_meals()
        await self.async_save()
        self.notify()

    def check_frozen(self, rows: list[PlannedDinner]) -> None:
        """Kommer en dag tilbage på menuen, skal måltidet stadig ligge i fryseren."""
        for row in rows:
            if row.frozen and self._left(self._meal(row.frozen)) < 1:
                raise ServiceValidationError(self.tr("freezer_empty"))

    def note_eaten(self, dinner: PlannedDinner, eaten: bool) -> None:
        """Dagens måltid fra fryseren er spist, eller det er fortrudt."""
        key = dinner.day.isoformat()
        for meal in self.meals:
            if meal["id"] == dinner.frozen:
                meal["eaten"] = [x for x in meal["eaten"] if x != key] + ([key] if eaten else [])

    def _tidy_meals(self) -> None:
        self.meals = [m for m in self.meals if m["meals"] > len(m["eaten"])]

    def settle_meals(self, today: date) -> bool:
        """Dage, der er gået: måltidet er spist, og det, der blev lavet ekstra, er i fryseren."""
        before = repr(self.save_freezer())
        for dinner in self.dinners:
            key = dinner.day.isoformat()
            if dinner.day >= today or key in self.skipped:
                continue
            self.stash(dinner)
            for meal in self.meals:
                if meal["id"] == dinner.frozen and key not in meal["eaten"]:
                    meal["eaten"].append(key)
        self._tidy_meals()
        return repr(self.save_freezer()) != before

    def kept_dinners(self) -> list[PlannedDinner]:
        """Dage, I selv har aftalt, og som en ny menu ikke må røre: gæster og fryseren."""
        today = dt_util.now().date()
        return [
            d
            for d in self.dinners
            if d.day >= today
            and d.day.isoformat() not in self.skipped
            and (d.frozen or d.day.isoformat() in self.parties)
        ]

    def freezer_state(self) -> list[dict[str, Any]]:
        """Til kortet. Det ældste først."""
        today = dt_util.now().date()
        return [
            {
                "id": m["id"],
                "dish": m["dish"].name,
                "left": self._left(m),
                "made": m["made"].isoformat(),
                "old": (today - m["made"]).days > OLD_DAYS,
                "planned": sorted(d.isoformat() for d in self._planned(m["id"])),
            }
            for m in sorted(self.meals, key=lambda m: m["made"])
            if self._left(m) or self._planned(m["id"])
        ]
