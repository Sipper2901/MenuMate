"""Ret retten: ændr én ting ved en ret på menuen, og fortryd det igen.

``MenuMateManager`` arver fra klassen her. Motoren ligger i ``engine/adjust.py``."""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .engine.adjust import MAX_CHANGE, AdjustError, adjust_dish, diff
from .engine.ai_output import Dish, Ingredient
from .engine.history import same_dish
from .engine.ingredients import is_staple
from .engine.planner import PlannedDinner
from .engine.service import PlanError, PlanOutcome, refresh_menu
from .engine.title_check import missing_amount, missing_from_steps

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object


class AdjustMixin(_Base):
    def setup_adjust(self) -> None:
        # Navnet på den rettede ret -> ændringen og retten, som den var (så den kan fortrydes)
        self.adjusted: dict[str, dict[str, Any]] = {}
        # Retnavn -> varer i trinene, I har sagt, at I har
        self.missing_ok: dict[str, list[str]] = {}

    def _open_dinner(self, day: date) -> PlannedDinner:
        """Retten den dag, hvis den stadig kan ændres."""
        dinner = next((d for d in self.dinners if d.day == day), None)
        if dinner is None:
            known = ", ".join(d.day.isoformat() for d in self.dinners) or "-"
            raise ServiceValidationError(self.tr("no_such_day", day=day.isoformat(), known=known))
        if dinner.is_leftovers:
            raise ServiceValidationError(self.tr("adjust_leftovers"))
        if day < dt_util.now().date() or day.isoformat() in self.cooked:
            raise ServiceValidationError(self.tr("adjust_done"))
        return dinner

    async def async_adjust_dish(self, day: date, change: str) -> dict[str, Any]:
        """Behold retten, og ændr kun det, der står i ``change``. Indkøbslisten regnes om."""
        change = " ".join(change.split())[:MAX_CHANGE]
        if not change:
            raise ServiceValidationError(self.tr("adjust_empty"))
        old = self._open_dinner(day).dish
        made: list[Dish] = []

        async def work() -> PlanOutcome:
            try:
                new = await adjust_dish(self.ask_ai, old, change, self.settings_on([day]))
            except AdjustError as err:
                raise PlanError(self.tr("adjust_failed", err=err)) from err
            if any(same_dish(new.name, d.dish.name) for d in self.dinners if d.dish != old):
                raise PlanError(self.tr("adjust_failed", err=self.tr("rej_duplicate")))
            made.append(new)
            return await self._with_dish(old, new)

        outcome = await self._locked(work)
        new = made[0]
        first = self.adjusted.pop(old.name, None)  # rettet før: fortryd går helt tilbage
        original = first["dish"] if first else old.to_dict()
        self.adjusted[new.name] = {
            "change": f"{first['change']}; {change}" if first else change,
            "dish": original,
        }
        await self._dish_changed(outcome, old, new, change)
        return self.adjusted_state(new)

    async def async_undo_adjust(self, day: date) -> None:
        """Sæt retten tilbage, som den var. AI'en bruges ikke."""
        current = self._open_dinner(day).dish
        saved = self.adjusted.get(current.name)
        if saved is None:
            raise ServiceValidationError(self.tr("adjust_none"))
        original = Dish.from_dict(saved["dish"])
        self.refuse_unsafe(original, day)
        outcome = await self._locked(lambda: self._with_dish(current, original))
        self.adjusted.pop(current.name, None)
        await self._dish_changed(outcome, current, original, "")

    # --- noget i trinene, som ikke står i ingredienserne ------------------------------

    def steps_missing(self, dinner: PlannedDinner) -> list[str]:
        """Varer, trinene bruger, men som ikke er købt ind til. Det, der er hjemme, tæller ikke."""
        if dinner.is_leftovers:
            return []
        dish = dinner.dish
        accepted = self.missing_ok.get(dish.name, [])
        return [
            x
            for x in missing_from_steps(
                dish.steps, [n for i in dish.ingredients for n in (i.name, i.name_da, i.was)]
            )
            if x not in accepted and self.pantry.find(x) is None and not is_staple(x, self.staples)
        ]

    async def async_answer_missing(self, day: date, item: str, have: bool) -> dict[str, Any]:
        """Har I varen? Ja: advarslen forsvinder. Nej: den kommer med i retten og på listen."""
        dinner = self._open_dinner(day)
        dish = dinner.dish
        item = item.strip().casefold()
        if item not in self.steps_missing(dinner):
            raise ServiceValidationError(self.tr("missing_unknown", item=item))
        if have:
            self.missing_ok[dish.name] = [*self.missing_ok.get(dish.name, []), item]
            await self.async_save()
            self.notify()
            return {"item": item, "have": True}
        amount, unit, guessed = missing_amount(item, dish.steps)
        new = replace(dish, ingredients=(*dish.ingredients, Ingredient(item, amount, unit)))
        outcome = await self._locked(lambda: self._with_dish(dish, new))
        self._apply(outcome, refresh=True)
        await self.async_save()
        self.notify()
        row = next((i for i in self.shopping.items if i.name == item), None)
        return {
            "item": item,
            "have": False,
            "text": row.display if row is not None else item,
            "guessed": guessed,
        }

    async def _with_dish(self, old: Dish, new: Dish) -> PlanOutcome:
        today = dt_util.now().date()
        # Restedagen spiser den samme ret, så den følger med.
        dinners = [
            replace(d, dish=new) if d.dish == old and not d.frozen else d for d in self.dinners
        ]
        self.check_new_dishes(dinners)
        return await refresh_menu(
            provider=self.provider(),
            location=self.location,
            persons=self.persons,
            pantry=self.pantry,
            settings=self.settings,
            today=today,
            current=dinners,
            done=self.done_days(dinners),
            prices=self._price_book(today),
            shelves=self.shelves,
        )

    async def _dish_changed(self, outcome: PlanOutcome, old: Dish, new: Dish, change: str) -> None:
        """Gem den ændrede menu. Først nu røres resten, så en fejl undervejs intet ændrer."""
        days = {d.day for d in self.dinners if d.dish == old and not d.is_leftovers}
        reasons = self.why.pop(old.name, [])
        gone = diff(old, new).removed
        kept = [
            r
            for r in reasons
            if not any(x.casefold() in r.casefold() for x in gone)
            and not r.startswith(self.tr("why_adjusted", change=""))
        ]
        self.why[new.name] = [
            *([self.tr("why_adjusted", change=change)] if change else []),
            *kept,
        ][:3]
        self.history.entries = [
            replace(e, dish=new.name)
            if e.verdict is None and e.served_on in days and same_dish(e.dish, old.name)
            else e
            for e in self.history.entries
        ]
        for day in days:
            self.milk_ok.pop(day.isoformat(), None)
        self._apply(outcome, refresh=True)
        await self.async_save()
        self.notify()

    def adjusted_state(self, dish: Dish) -> dict[str, Any]:
        """Til kortet: hvad der blev ændret, regnet ud af koden og ikke fortalt af AI'en."""
        saved = self.adjusted.get(dish.name)
        if saved is None:
            return {}
        try:
            changes = diff(Dish.from_dict(saved["dish"]), dish)
        except (KeyError, TypeError, ValueError):
            return {}
        return {
            "change": saved["change"],
            "removed": list(changes.removed),
            "added": list(changes.added),
        }

    def prune_adjusted(self) -> None:
        names = {d.dish.name for d in self.dinners}
        self.adjusted = {k: v for k, v in self.adjusted.items() if k in names}
        self.missing_ok = {k: v for k, v in self.missing_ok.items() if k in names}
