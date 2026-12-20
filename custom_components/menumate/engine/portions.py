"""Portionsstørrelser ud fra køn og alder.

VIGTIGT: Tallene er grove tommelfingerregler for dagligt energibehov ved
normal aktivitet. De er IKKE hentet fra de officielle nordiske anbefalinger
(NNR) og er ikke sundhedsrådgivning. De er samlet ét sted, så de nemt kan
udskiftes med officielle værdier.

Spædbørn (0 år) regnes ikke med, fordi de ikke spiser med på samme måde.
Graviditet, amning, sygdom og meget høj eller lav aktivitet er ikke med.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .models import Person, Sex

# Én voksenportion svarer til dette daglige energibehov (kcal).
REFERENCE_KCAL = 2300.0

# Andel af dagens energi, der skal komme fra aftensmaden.
DINNER_SHARE = 0.35

# (fra alder, mand kcal/dag, kvinde kcal/dag)
_ENERGY_BANDS: tuple[tuple[int, float, float], ...] = (
    (0, 0.0, 0.0),
    (1, 1000.0, 950.0),
    (3, 1250.0, 1200.0),
    (4, 1450.0, 1350.0),
    (6, 1650.0, 1550.0),
    (8, 1900.0, 1750.0),
    (10, 2100.0, 1900.0),
    (12, 2400.0, 2100.0),
    (14, 2800.0, 2200.0),
    (18, 2700.0, 2100.0),
    (31, 2600.0, 2050.0),
    (51, 2450.0, 1950.0),
    (66, 2200.0, 1800.0),
)


def daily_kcal(sex: Sex, age: int) -> float:
    """Ca. dagligt energibehov i kcal."""
    band = _ENERGY_BANDS[0]
    for candidate in _ENERGY_BANDS:
        if candidate[0] <= age:
            band = candidate
    _, male, female = band
    if sex is Sex.MALE:
        return male
    if sex is Sex.FEMALE:
        return female
    return (male + female) / 2


@dataclass(frozen=True, slots=True)
class PersonPortion:
    """Hvor meget en person ca. skal have af aftensmaden."""

    person_id: str
    name: str
    age: int
    is_adult: bool
    kcal_day: float
    dinner_kcal: float
    factor: float  # 1,0 = én voksenportion
    share: float  # andel af hele retten (0-1)


@dataclass(frozen=True, slots=True)
class HouseholdPortions:
    """Portioner for hele husstanden."""

    people: tuple[PersonPortion, ...]
    total_units: float  # samlet antal voksenportioner
    adults: int
    children: int

    @property
    def recipe_servings(self) -> float:
        """Samlede portioner afrundet op til nærmeste halve."""
        return round(self.total_units * 2 + 0.499) / 2


def household_portions(
    persons: list[Person] | tuple[Person, ...],
    today: date,
    *,
    dinner_share: float = DINNER_SHARE,
) -> HouseholdPortions:
    """Regn portioner ud for alle i husstanden."""
    raw: list[tuple[Person, int, float]] = []
    for person in persons:
        age = person.age_on(today)
        kcal = daily_kcal(person.sex, age)
        if person.is_adult_on(today) and age > 0:
            # En ung, der er valgt som voksen, får mindst en almindelig voksenportion.
            kcal = max(kcal, daily_kcal(person.sex, 18))
        raw.append((person, age, kcal))

    total_kcal = sum(kcal for _, _, kcal in raw)
    portions: list[PersonPortion] = []
    for person, age, kcal in raw:
        factor = kcal / REFERENCE_KCAL
        share = kcal / total_kcal if total_kcal > 0 else 0.0
        portions.append(
            PersonPortion(
                person_id=person.id,
                name=person.name,
                age=age,
                is_adult=person.is_adult_on(today),
                kcal_day=kcal,
                dinner_kcal=round(kcal * dinner_share),
                factor=round(factor, 2),
                share=round(share, 4),
            )
        )
    eating = [p for p in portions if p.kcal_day > 0]
    return HouseholdPortions(
        people=tuple(portions),
        total_units=round(sum(p.factor for p in portions), 2),
        adults=sum(1 for p in eating if p.is_adult),
        children=sum(1 for p in eating if not p.is_adult),
    )


# En gæst regnes som en gennemsnitlig voksen (30 år) eller et barn på 8 år.
MAX_GUESTS = 20  # flere gæster end det på én dag er ikke et middagsselskab
GUEST_ADULT_AGE = 30
GUEST_CHILD_AGE = 8


def guest_factor(*, child: bool) -> float:
    """Voksenportioner for én ekstra gæst."""
    age = GUEST_CHILD_AGE if child else GUEST_ADULT_AGE
    return round(daily_kcal(Sex.OTHER, age) / REFERENCE_KCAL, 2)


def day_units(
    household: HouseholdPortions,
    *,
    extra_adults: int = 0,
    extra_children: int = 0,
    absent: tuple[str, ...] = (),
) -> float:
    """Voksenportioner til en bestemt dag: husstanden, minus dem der ikke er med, plus gæster."""
    away = set(absent)
    units = sum(p.factor for p in household.people if p.person_id not in away)
    units += max(0, extra_adults) * guest_factor(child=False)
    units += max(0, extra_children) * guest_factor(child=True)
    return round(max(0.0, units), 2)
