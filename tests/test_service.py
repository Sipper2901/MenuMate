from datetime import date, timedelta

import pytest

from engine.geo import Location
from engine.history import History, RepeatRules
from engine.ingredients import normalise_name
from engine.models import Verdict
from engine.pantry import Pantry, PantryItem
from engine.savings import DishCost
from engine.service import PlanError, PlanSettings, make_plan

from .fakes import FakeAI, FakeProvider, dish_json

TODAY = date(2026, 12, 20)
HOME = Location(latitude=55.3959, longitude=10.3883)


def dishes_for_test():
    return [
        dish_json(
            "Frikadeller med kartofler",
            ingredients=[
                {"name": "hakket oksekød", "amount": 500, "unit": "g"},
                {"name": "kartofler", "amount": 800, "unit": "g"},
                {"name": "løg", "amount": 2, "unit": "stk"},
                {"name": "salt", "amount": 1, "unit": "tsk"},
            ],
        ),
        dish_json(
            "Kyllingegryde",
            minutes=40,
            ingredients=[
                {"name": "kyllingebryst", "amount": 600, "unit": "g"},
                {"name": "løg", "amount": 1, "unit": "stk"},
                {"name": "letmælk", "amount": 3, "unit": "dl"},
            ],
        ),
        dish_json("Kartoffelsuppe", minutes=25),
    ]


async def run(**overrides):
    kwargs = {
        "ask": FakeAI(dishes_for_test()),
        "provider": FakeProvider(),
        "location": HOME,
        "persons": [],
        "pantry": Pantry(),
        "history": History(),
        "settings": PlanSettings(dinners=3, radius_km=2),
        "today": TODAY,
    }
    kwargs.update(overrides)
    return await make_plan(**kwargs)


async def test_full_plan(family):
    history = History()
    outcome = await run(persons=family, history=history)

    assert len(outcome.dinners) == 3
    assert outcome.household.adults == 2 and outcome.household.children == 2
    assert {c.business.name for c in outcome.chains} == {"REMA 1000", "365discount"}
    assert outcome.generation.complete

    # Indkøbslisten har varer fra de nære butikker, og intet fra Lidl eller andre kæder uden butik.
    stores = {i.store for i in outcome.shopping.to_buy if i.store}
    assert stores <= {"REMA 1000", "365discount"}
    assert outcome.shopping.estimated_total > 0
    by_name = {i.name: i for i in outcome.shopping.items}
    assert by_name["kartofler"].store == "REMA 1000"
    assert by_name["kyllingebryst"].store == "REMA 1000"
    # REMA's hakkede oksekød er blandet med grønt, og Lidl ligger udenfor radius.
    # Så der er ingen brugbare tilbud, og varen hører til hovedbutikken.
    assert by_name["hakket oksekød"].offer_id is None
    assert by_name["hakket oksekød"].store == outcome.main_store
    assert by_name["hakket oksekød"].note.startswith("Ingen tilbud fundet")
    # Retterne er nu i historikken
    assert len(history.entries) == 3


async def test_prompt_uses_ages_but_no_names(family):
    ai = FakeAI(dishes_for_test())
    await run(persons=family, ask=ai)
    prompt = ai.prompts[0]
    assert "2 voksne og 2 børn i alderen 3, 7 år" in prompt
    for person in family:
        assert person.name not in prompt
    # Billige varer fra de nære kæder er sendt med som inspiration
    assert "kr/kg" in prompt


async def test_radius_zero_chains_gives_plan_without_prices(family):
    outcome = await run(
        persons=family,
        location=Location(latitude=56.5, longitude=10.9),
        settings=PlanSettings(dinners=3, radius_km=1),
    )
    assert outcome.chains == []
    assert outcome.shopping.estimated_total == 0
    assert any("Ingen dagligvarebutikker" in n for n in outcome.notes)
    assert len(outcome.dinners) == 3


async def test_provider_down_still_makes_plan(family):
    outcome = await run(persons=family, provider=FakeProvider(fail="stores"))
    assert len(outcome.dinners) == 3
    assert outcome.shopping.estimated_total == 0
    assert any("Kunne ikke hente butikker" in n for n in outcome.notes)


async def test_offers_failing_midway_is_reported(family):
    outcome = await run(persons=family, provider=FakeProvider(fail="offers"))
    assert len(outcome.dinners) == 3
    assert any("Kunne ikke hente" in n for n in outcome.notes)


async def test_pantry_is_used_and_sent_to_ai(family):
    pantry = Pantry([PantryItem("kartofler", 5, "kg"), PantryItem("rødkål")])
    ai = FakeAI(dishes_for_test())
    outcome = await run(persons=family, pantry=pantry, ask=ai)
    assert "rødkål" in ai.prompts[0]
    potatoes = [i for i in outcome.shopping.items if i.name == "kartofler"]
    assert potatoes and potatoes[0].covered_by_pantry


async def test_blocked_dishes_do_not_return(family):
    history = History()
    history.record_served("Kyllingegryde", TODAY - timedelta(days=7))
    history.rate("Kyllingegryde", Verdict.DISLIKE, TODAY - timedelta(days=7), disliked_by=("p3",))
    ai = FakeAI([*dishes_for_test(), dish_json("Wok med grønt", 20)])
    outcome = await run(persons=family, history=history, ask=ai)
    names = [d.dish.name for d in outcome.dinners]
    assert "Kyllingegryde" not in names
    assert "Wok med grønt" in names


async def test_regenerating_replaces_old_plan(family):
    history = History()
    first = await run(persons=family, history=history)
    assert len(history.entries) == 3

    ai = FakeAI([dish_json(f"Helt ny ret {c * 4}") for c in "ABCDE"])
    second = await run(persons=family, history=history, previous=first.dinners, ask=ai)
    names_new = {d.dish.name for d in second.dinners}
    assert not names_new & {d.dish.name for d in first.dinners}
    # De gamle, uvurderede retter er ryddet væk, så de ikke tæller som spist
    assert len(history.entries) == 3
    assert {e.dish for e in history.entries} == names_new


async def test_rated_dishes_survive_regeneration(family):
    history = History()
    first = await run(persons=family, history=history)
    history.rate(first.dinners[0].dish.name, Verdict.HIT, TODAY)
    ai = FakeAI([dish_json(f"Anden ret {c * 4}") for c in "ABCDE"])
    await run(persons=family, history=history, previous=first.dinners, ask=ai)
    assert any(e.verdict is Verdict.HIT for e in history.entries)


async def test_requires_a_person():
    with pytest.raises(PlanError, match="person"):
        await run(persons=[])


async def test_fails_clearly_when_ai_is_useless(family):
    async def useless(prompt: str) -> str:
        return "Jeg ved det ikke."

    with pytest.raises(PlanError, match="Kunne ikke lave en menu"):
        await run(persons=family, ask=useless)


async def test_partial_plan_is_reported(family):
    outcome = await run(
        persons=family,
        ask=FakeAI(dishes_for_test()[:2], per_call=2),
        settings=PlanSettings(dinners=3, radius_km=2, max_attempts=2),
    )
    assert len(outcome.dinners) == 2
    assert any("Kun 2 af 3" in n for n in outcome.notes)


async def test_repeat_rules_are_respected(family):
    history = History()
    history.record_served("Kartoffelsuppe", TODAY - timedelta(days=3))
    settings = PlanSettings(dinners=2, radius_km=2, rules=RepeatRules(repeat_weeks=2))
    outcome = await run(persons=family, history=history, settings=settings)
    assert "Kartoffelsuppe" not in [d.dish.name for d in outcome.dinners]


async def test_refresh_menu_scales_one_day_without_the_ai(family):
    from dataclasses import replace

    from engine.service import refresh_menu

    ai = FakeAI(dishes_for_test())
    outcome = await run(persons=family, ask=ai)
    prompts = len(ai.prompts)
    before = {i.name: i for i in outcome.shopping.items}

    meatballs = next(d for d in outcome.dinners if d.dish.name.startswith("Frikadeller"))
    dinners = [
        replace(d, extra_adults=2, extra_children=1) if d is meatballs else d
        for d in outcome.dinners
    ]
    refreshed = await refresh_menu(
        provider=FakeProvider(),
        location=HOME,
        persons=family,
        pantry=Pantry(),
        settings=PlanSettings(dinners=3, radius_km=2),
        today=TODAY,
        current=dinners,
    )
    assert len(ai.prompts) == prompts  # ingen nye kald til AI'en
    assert [d.dish.name for d in refreshed.dinners] == [d.dish.name for d in outcome.dinners]
    assert sum(d.extra_adults for d in refreshed.dinners) == 2
    after = {i.name: i for i in refreshed.shopping.items}

    # Kødet bruges kun i den første ret, så det skal ikke være lidt mere, men meget mere
    assert after["hakket oksekød"].amount > before["hakket oksekød"].amount * 1.4
    # Frikadelleretten bliver ikke billigere (en pakke kartofler kan dække begge mængder), og
    # retter uden ændring koster det samme som før
    name = meatballs.dish.name
    assert refreshed.dish_costs[name].estimated >= outcome.dish_costs[name].estimated
    other = next(d.dish.name for d in outcome.dinners if d.dish.name == "Kyllingegryde")
    # Varer, retterne deler (fx løg), fordeles efter forbruget, så den kan rykke en smule.
    assert refreshed.dish_costs[other].estimated == pytest.approx(
        outcome.dish_costs[other].estimated, abs=2
    )


async def test_refresh_menu_with_someone_away_buys_less(family):
    from dataclasses import replace

    from engine.service import refresh_menu

    outcome = await run(persons=family)
    before = {i.name: i for i in outcome.shopping.items}
    away = tuple(p.id for p in family if p.name in {"Simon", "Simone"})
    dinners = [
        replace(d, absent=away) if d.dish.name.startswith("Frikadeller") else d
        for d in outcome.dinners
    ]
    refreshed = await refresh_menu(
        provider=FakeProvider(),
        location=HOME,
        persons=family,
        pantry=Pantry(),
        settings=PlanSettings(dinners=3, radius_km=2),
        today=TODAY,
        current=dinners,
    )
    after = {i.name: i for i in refreshed.shopping.items}
    assert after["hakket oksekød"].amount < before["hakket oksekød"].amount * 0.6


async def test_dishes_know_which_ingredients_are_on_offer(family):
    outcome = await run(persons=family)
    # Retten med kartofler: REMA har dem på tilbud, og det er den vare, der står på listen
    first = next(c for n, c in outcome.dish_costs.items() if n.startswith("Frikadeller"))
    status, store = first.status_of("kartofler")
    assert (status, store) == ("offer", "REMA 1000")
    # Kødet uden brugbart tilbud er ikke markeret
    assert first.status_of("hakket oksekød")[0] == "none"
    assert "kartofler" in {normalise_name(n) for n in first.on_offer}
    # Oplysningerne overlever at blive gemt og indlæst
    again = DishCost.from_dict(first.to_dict())
    assert again.status_of("kartofler") == ("offer", "REMA 1000")


async def test_a_new_menu_has_no_guests(family):
    outcome = await run(persons=family)
    assert all(not d.has_changes for d in outcome.dinners)


async def test_pantry_notes_tell_what_was_not_used(family):
    from engine.service import pantry_notes

    pantry = Pantry([PantryItem("kartofler", 2, "kg"), PantryItem("rødkål"), PantryItem("ris")])
    outcome = await run(persons=family, pantry=pantry)
    dishes = [d.dish for d in outcome.dinners]
    notes = pantry_notes(pantry, dishes, TODAY)
    assert len(notes) == 1
    assert "rødkål" in notes[0] and "ris" in notes[0] and "kartofler" not in notes[0]
    assert pantry_notes(Pantry([PantryItem("kartofler")]), dishes, TODAY) == []
    assert pantry_notes(pantry, dishes, TODAY, "en")[0].startswith("Not used in the menu")


async def test_failed_menu_keeps_the_history(family):
    history = History()
    first = await run(persons=family, history=history)
    before = [(e.dish, e.served_on) for e in history.entries]

    async def useless(prompt: str) -> str:
        return "Jeg ved det ikke."

    with pytest.raises(PlanError):
        await run(persons=family, history=history, previous=first.dinners, ask=useless)
    assert [(e.dish, e.served_on) for e in history.entries] == before


async def test_replace_with_too_few_new_dishes_keeps_the_old_in_history(family):
    from engine.service import replace_dishes

    history = History()
    first = await run(persons=family, history=history)
    days = [d.day for d in first.dinners[:2]]
    outcome = await replace_dishes(
        ask=FakeAI([dish_json("Kun én ny ret AAAA")]),
        provider=FakeProvider(),
        location=HOME,
        persons=family,
        pantry=Pantry(),
        history=history,
        settings=PlanSettings(dinners=3, radius_km=2, max_attempts=1),
        today=TODAY,
        current=first.dinners,
        days=days,
    )
    on_menu = {(d.dish.name, d.day) for d in outcome.dinners}
    in_history = {(e.dish, e.served_on) for e in history.entries}
    assert on_menu <= in_history
    assert len(history.entries) == len(outcome.dinners)
