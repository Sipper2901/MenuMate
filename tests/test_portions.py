from datetime import date

import pytest

from engine.models import Person, Sex
from engine.portions import daily_kcal, household_portions


def test_family_portions(family, today):
    result = household_portions(family, today)
    by_name = {p.name: p for p in result.people}

    assert result.adults == 2
    assert result.children == 2
    # Mand spiser mest, 3-årig mindst.
    assert by_name["Simon"].factor > by_name["Simone"].factor > by_name["Emil"].factor
    assert by_name["Emil"].factor > by_name["Maja"].factor
    # Andelene giver 100 %.
    assert sum(p.share for p in result.people) == pytest.approx(1.0, abs=0.001)
    assert result.total_units == pytest.approx(sum(p.factor for p in result.people))


def test_man_gets_more_than_woman_same_age():
    assert daily_kcal(Sex.MALE, 35) > daily_kcal(Sex.FEMALE, 35)


def test_other_sex_is_average():
    avg = (daily_kcal(Sex.MALE, 35) + daily_kcal(Sex.FEMALE, 35)) / 2
    assert daily_kcal(Sex.OTHER, 35) == pytest.approx(avg)


def test_teen_boy_eats_more_than_adult_woman():
    assert daily_kcal(Sex.MALE, 16) > daily_kcal(Sex.FEMALE, 40)


def test_age_advances_with_birthday():
    person = Person("a", "A", Sex.OTHER, 6, date(2026, 3, 10))
    assert person.age_on(date(2026, 3, 9)) == 6
    assert person.age_on(date(2027, 3, 9)) == 6
    assert person.age_on(date(2027, 3, 10)) == 7
    assert person.age_on(date(2029, 4, 1)) == 9


def test_baby_is_not_counted_as_eater():
    baby = Person("b", "Baby", Sex.OTHER, 0, date(2026, 12, 1))
    adult = Person("a", "Voksen", Sex.MALE, 40, date(2026, 12, 1))
    result = household_portions([adult, baby], date(2026, 12, 20))
    assert result.adults == 1
    assert result.children == 0
    assert result.people[1].share == 0


def test_recipe_servings_rounds_up_to_half():
    persons = [Person("a", "A", Sex.OTHER, 30, date(2026, 1, 1))]
    result = household_portions(persons, date(2026, 12, 20))
    assert result.recipe_servings * 2 == int(result.recipe_servings * 2)
    assert result.recipe_servings >= result.total_units


def test_person_validation():
    with pytest.raises(ValueError):
        Person("a", " ", Sex.MALE, 30, date(2026, 1, 1))
    with pytest.raises(ValueError):
        Person("a", "A", Sex.MALE, 200, date(2026, 1, 1))


def test_person_roundtrip():
    person = Person("a", "Åse", Sex.FEMALE, 41, date(2026, 5, 1))
    assert Person.from_dict(person.to_dict()) == person


def test_guest_counts_as_an_average_adult_or_child():
    from engine.portions import guest_factor

    assert guest_factor(child=False) == pytest.approx(1.0, abs=0.1)
    assert 0.4 < guest_factor(child=True) < 0.9


def test_day_units_with_guests_and_absent(family, today):
    from engine.portions import day_units, guest_factor

    household = household_portions(family, today)
    assert day_units(household) == pytest.approx(household.total_units)

    plus = day_units(household, extra_adults=2, extra_children=1)
    assert plus == pytest.approx(
        household.total_units + 2 * guest_factor(child=False) + guest_factor(child=True), abs=0.02
    )

    by_name = {p.name: p for p in household.people}
    minus = day_units(household, absent=(by_name["Simon"].person_id,))
    assert minus == pytest.approx(household.total_units - by_name["Simon"].factor, abs=0.02)

    # Ukendte id'er og negative tal gør ingenting; hele husstanden kan ikke blive til under 0.
    assert day_units(household, absent=("findes-ikke",), extra_adults=-3) == pytest.approx(
        household.total_units
    )
    everyone = tuple(p.person_id for p in household.people)
    assert day_units(household, absent=everyone) == 0
