"""Allergier pr. person. ``MenuMateManager`` arver fra klassen her. Reglerne ligger i
``engine/allergy.py``.

Hvem der ikke tåler hvad, bliver i Home Assistant. AI'en får kun at vide, hvad der ikke må være i
maden, aldrig hvem det handler om."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from datetime import date
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .const import CONF_ALLERGIES
from .engine.ai_output import Dish
from .engine.allergy import ALLERGENS, allergen_in, allergen_name, clean_allergies
from .engine.planner import PlannedDinner
from .engine.service import PlanSettings

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object


class AllergyMixin(_Base):
    @property
    def allergies(self) -> dict[str, tuple[str, ...]]:
        """{person-id: allergier} for dem, der stadig er i husstanden."""
        found = clean_allergies(self.options.get(CONF_ALLERGIES))
        return {p.id: found[p.id] for p in self.persons if p.id in found}

    @property
    def all_allergies(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(a for items in self.allergies.values() for a in items))

    def allergies_on(self, day: date) -> tuple[str, ...]:
        """Husstandens, og gæsternes den dag."""
        return tuple(dict.fromkeys((*self.all_allergies, *self.guest_allergies(day))))

    def settings_on(self, days: Iterable[date]) -> PlanSettings:
        """Indstillingerne med det, gæster på de dage ikke tåler."""
        extra = [a for day in days for a in self.guest_allergies(day)]
        settings = self.settings
        if not extra:
            return settings
        return replace(settings, allergies=tuple(dict.fromkeys((*settings.allergies, *extra))))

    async def async_set_allergies(self, person: str, items: Iterable[str]) -> None:
        """Det, personen ikke tåler. En tom liste fjerner det hele."""
        person_id = self._person_ids([person])[0]
        new = {k: list(v) for k, v in self.allergies.items() if k != person_id}
        if found := clean_allergies({person_id: list(items)}):
            new[person_id] = list(found[person_id])
        self._set_options(**{CONF_ALLERGIES: new})
        self.notify()

    def allergy_hits(self, dish: Dish, day: date | None = None) -> list[dict[str, Any]]:
        """Alt i retten, nogen ikke tåler, og hvem det er."""
        found = []
        guests = self.guest_allergies(day) if day else ()
        names = {p.id: p.name for p in self.persons}
        for key in dict.fromkeys((*self.all_allergies, *guests)):
            if (hit := allergen_in(dish, (key,))) is None:
                continue
            who = [names[p] for p, items in self.allergies.items() if key in items]
            if key in guests:
                who.append(self.tr("allergy_guest"))
            found.append({"item": allergen_name(key, self.language), "word": hit[1], "who": who})
        return found

    def allergy_text(self, dish: Dish, day: date | None = None) -> str | None:
        hits = self.allergy_hits(dish, day)
        if not hits:
            return None
        return self.tr(
            "allergy_stop",
            dish=dish.name,
            items=", ".join(f"{h['item']} ({', '.join(h['who'])})" for h in hits),
        )

    def refuse_unsafe(self, dish: Dish, day: date | None = None) -> None:
        """Den hårde spærring: en ret, nogen ikke tåler, kan ikke lægges på en dag."""
        if text := self.allergy_text(dish, day):
            raise ServiceValidationError(text)

    def check_new_dishes(self, dinners: Iterable[PlannedDinner]) -> None:
        """Er en ret ændret eller flyttet til en ny dag, må den ikke være farlig for nogen.

        En ret, der allerede stod der, bliver stående med en advarsel: man kan have tilføjet en
        allergi, efter menuen blev lavet, og så skal man selv bytte den."""
        today = dt_util.now().date()
        before = {(d.day, d.dish) for d in self.dinners}
        for d in dinners:
            if d.day >= today and (d.day, d.dish) not in before:
                self.refuse_unsafe(d.dish, d.day)

    def allergy_notes(self) -> list[str]:
        """Advarsler om det, der allerede står på menuen."""
        today = dt_util.now().date()
        rows = [(d.dish, d.day) for d in self.dinners if d.day >= today]
        rows += [(e.dish, e.day) for e in self.extras if e.day >= today and not e.done]
        texts = [self.allergy_text(dish, day) for dish, day in rows]
        return list(dict.fromkeys(f"⚠️ {t}" for t in texts if t))

    def allergy_state(self) -> dict[str, Any]:
        """Til kortet."""
        return {
            "people": [
                {
                    "name": p.name,
                    "items": [
                        {"key": k, "name": allergen_name(k, self.language)}
                        for k in self.allergies.get(p.id, ())
                    ],
                }
                for p in self.persons
            ],
            "known": [{"key": k, "name": allergen_name(k, self.language)} for k in ALLERGENS],
        }
