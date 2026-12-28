"""0.46.0: allergier, ekstra mad til fryseren, madpakker og aften med gæster."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta

import pytest
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.menumate.const import DOMAIN
from custom_components.menumate.diagnostics import async_get_config_entry_diagnostics
from custom_components.menumate.engine.ai_output import Dish, Ingredient
from custom_components.menumate.engine.service import Spare

from ..fakes import dish_json
from .test_config_flow import submit
from .test_integration import entity_id


def _dish(name: str, *items: str, minutes: int = 25, steps: list[str] | None = None) -> dict:
    rows = [{"name": i, "amount": 400, "unit": "g"} for i in items]
    return {
        **dish_json(name, minutes, ingredients=rows),
        "steps": steps or ["Steg det hele på panden", "Kog det møre"],
    }


MENU = [
    _dish("Kyllingegryde", "kyllingebryst", "gulerødder"),
    _dish("Laks i fad", "laks", "broccoli"),
    _dish("Chili sin carne", "kidneybønner", "hakkede tomater"),
    _dish("Oksesteg", "oksesteg", "kartofler"),
    _dish("Pastaret", "pasta", "squash"),
    _dish("Æggekage", "æg", "purløg"),
]
LUNCH = [_dish("Kyllingewrap", "kylling", "tortilla"), _dish("Ærtesalat", "ærter", "agurk")]
DESSERT = [_dish("Æblekage", "æbler", "fløde"), _dish("Bærsorbet", "hindbær", "sukker")]


@pytest.fixture
def prompts() -> list[str]:
    return []


@pytest.fixture
async def kitchen(hass, setup, prompts):
    """En AI, der svarer på det, den bliver spurgt om."""

    async def generate(call):
        text = call.data["instructions"]
        prompts.append(text)
        rows = LUNCH if "madpakker" in text else DESSERT if "dessert til" in text else MENU
        body = json.dumps({"dishes": rows}, ensure_ascii=False)
        return {"conversation_id": "test", "data": body}

    hass.services.async_register(
        "ai_task", "generate_data", generate, supports_response=SupportsResponse.ONLY
    )
    return setup


async def do(hass, service, *, answer=False, **data):
    result = await hass.services.async_call(
        DOMAIN, service, data, blocking=True, return_response=answer
    )
    await hass.async_block_till_done()
    return result


def menu_state(hass, entry) -> dict:
    return hass.states.get(entity_id(hass, entry, "menu")).attributes


async def new_menu(hass, entry, start: date | None = None, count: int = 3):
    start = start or dt_util.now().date()
    await do(hass, "generate_plan", dinners=count, start_date=start.isoformat())
    return entry.runtime_data


# --- allergier ---------------------------------------------------------------------------------


async def test_en_ret_nogen_ikke_taaler_kommer_aldrig_paa_menuen(hass, kitchen, prompts):
    await do(hass, "set_allergies", person="Emil", items="fisk, kyllingebryst")
    manager = await new_menu(hass, kitchen)
    names = [d.dish.name for d in manager.dinners]
    assert len(names) == 3 and not {"Laks i fad", "Kyllingegryde"} & set(names)
    # AI'en får at vide hvad, men aldrig hvem
    assert "fisk, kyllingebryst" in prompts[0] and "Emil" not in "".join(prompts)
    state = menu_state(hass, kitchen)["preferences"]["allergies"]
    emil = next(p for p in state["people"] if p["name"] == "Emil")
    assert [(i["key"], i["name"]) for i in emil["items"]] == [
        ("fish", "fisk"),
        ("kyllingebryst", "kyllingebryst"),
    ]
    await do(hass, "set_allergies", person="Emil", items="")
    assert manager.all_allergies == ()
    with pytest.raises(ServiceValidationError):
        await do(hass, "set_allergies", person="Ukendt", items="fisk")


async def test_ny_allergi_advarer_om_det_der_allerede_er_planlagt(hass, kitchen):
    manager = await new_menu(hass, kitchen, count=6)
    await do(hass, "set_allergies", person="p3", items=["Laks"])
    state = menu_state(hass, kitchen)
    warned = [d for d in state["dinners"] if d["allergy"]]
    assert [d["dish"] for d in warned] == ["Laks i fad"]
    assert warned[0]["allergy"][0]["who"] == ["Emil"]
    assert any("Laks i fad" in n and "Emil" in n for n in state["notes"])
    # Andre ændringer af ugen virker stadig, også med den farlige ret på menuen
    other = next(d.day for d in manager.dinners if d.dish.name != "Laks i fad")
    await do(hass, "set_day_guests", date=other.isoformat(), extra_adults=1)


async def test_ingen_bagveje_uden_om_allergien(hass, kitchen):
    manager = await new_menu(hass, kitchen)
    day = manager.dinners[0].day
    nutty = Dish("Nøddesteg", 30, "", (Ingredient("hasselnødder", 200, "g"),), ("Bag",))
    manager.spares = [Spare(nutty, 20.0)]
    await do(hass, "set_allergies", person="Emil", items="nødder")
    assert manager.alternatives_for(manager.dinners[0]) == []
    before = [d.dish.name for d in manager.dinners]
    with pytest.raises(ServiceValidationError, match="nødder"):
        await do(hass, "use_alternative", date=day.isoformat(), dish="Nøddesteg")
    assert [d.dish.name for d in manager.dinners] == before and manager.spares
    await do(
        hass, "add_recipe", name="Nøddekage", minutes=30, ingredients="200 g mandler", steps="Bag"
    )
    with pytest.raises(ServiceValidationError, match="nødder"):
        await do(hass, "plan_recipe", name="Nøddekage", date=day.isoformat(), people=4)
    assert not manager.extras


async def test_foretrukne_varer_goer_ikke_en_sikker_ret_farlig(hass, kitchen):
    manager = kitchen.runtime_data
    await do(hass, "set_allergies", person="Emil", items="nødder")
    await do(hass, "set_preferred_product", item="fløde", preferred="mandelfløde")
    dish = Dish("Suppe", 20, "", (Ingredient("fløde", 2, "dl"),), ())
    assert manager.settings.adapt(dish) == dish
    await do(hass, "set_allergies", person="Emil", items="")
    assert manager.settings.adapt(dish).ingredients[0].name == "mandelfløde"


async def test_allergien_overlever_indstillingerne(hass, kitchen):
    """Siden med indstillinger kender ikke allergierne og må ikke slette dem."""
    await do(hass, "set_allergies", person="Emil", items="fisk")
    flow = await hass.config_entries.options.async_init(kitchen.entry_id)
    done = await submit(hass, flow["flow_id"])
    await hass.async_block_till_done()
    assert done["type"] == "create_entry"
    assert kitchen.runtime_data.all_allergies == ("fish",)


async def test_fejlrapporten_naevner_ikke_allergier(hass, kitchen):
    await do(hass, "set_allergies", person="Emil", items="nødder, kiwi")
    report = json.dumps(await async_get_config_entry_diagnostics(hass, kitchen))
    assert "kiwi" not in report and "nuts" not in report


# --- fryseren -----------------------------------------------------------------------------------


async def test_lav_ekstra_og_spis_det_en_anden_dag(hass, kitchen):
    manager = await new_menu(hass, kitchen, count=4)
    first = manager.dinners[0]
    usual = manager.cook_units(first)
    amount = {i.name: i.amount for i in manager.shopping.items}
    await do(hass, "set_freezer_meals", date=first.day.isoformat(), meals=2)
    first = manager.dinners[0]
    assert first.freeze == 2 and manager.cook_units(first) == pytest.approx(usual * 3, abs=0.05)
    name = first.dish.ingredients[0].name
    more = next(i.amount for i in manager.shopping.items if i.name == name)
    assert more > amount[name] * 2.5
    assert manager.day_units(first) == usual

    await do(hass, "mark_cooked", date=first.day.isoformat())
    meal = menu_state(hass, kitchen)["freezer_meals"][0]
    assert (meal["dish"], meal["left"], meal["planned"]) == (first.dish.name, 2, [])

    third = manager.dinners[2]
    with pytest.raises(ServiceValidationError):  # samme dag, som det blev lavet
        await do(hass, "eat_from_freezer", meal=meal["id"], date=first.day.isoformat())
    await do(hass, "eat_from_freezer", meal=meal["id"], date=third.day.isoformat())
    now = manager.dinners[2]
    assert now.dish == first.dish and now.is_leftovers and manager.cook_units(now) == 0
    bought = {i.name for i in manager.shopping.to_buy}
    assert not {i.name for i in third.dish.ingredients} & bought
    state = menu_state(hass, kitchen)
    assert state["freezer_meals"][0]["left"] == 1
    assert state["freezer_meals"][0]["planned"] == [third.day.isoformat()]
    assert state["dinners"][2]["frozen"] and state["dinners"][2]["thaw_info"][0]["hours"] == 24
    # Er et af dem i brug, kan madlavningen ikke fortrydes
    with pytest.raises(ServiceValidationError):
        await do(hass, "mark_cooked", date=first.day.isoformat(), cooked=False)

    # Overlever en genstart
    await hass.config_entries.async_reload(kitchen.entry_id)
    await hass.async_block_till_done()
    manager = kitchen.runtime_data
    assert manager.dinners[2].frozen == meal["id"] and manager.freezer_state()[0]["left"] == 1

    # Dagene går: det ene er spist, og et døgn mere ændrer ikke noget
    for days in (1, 2):
        await manager.async_archive_past(third.day + timedelta(days=days))
        assert manager.meals[0]["eaten"] == [third.day.isoformat()]
        assert manager.meals[0]["meals"] == 2 and len(manager.meals) == 1
    await do(hass, "remove_freezer_meal", meal=meal["id"])
    assert manager.meals == []


async def test_fortryd_lavet_fjerner_maaltiderne(hass, kitchen):
    manager = await new_menu(hass, kitchen)
    day = manager.dinners[0].day.isoformat()
    await do(hass, "set_freezer_meals", date=day, meals=1)
    await do(hass, "mark_cooked", date=day)
    await do(hass, "mark_cooked", date=day, cooked=False)
    assert manager.meals == [] and manager.stashed == []
    await do(hass, "mark_cooked", date=day)
    assert len(manager.meals) == 1
    await do(hass, "skip_dish", date=day)
    assert manager.meals == []
    await do(hass, "skip_dish", date=day, skipped=False)
    await do(hass, "mark_cooked", date=day)
    await do(hass, "remove_dish", date=day)
    assert manager.meals == []


async def test_en_ny_menu_roerer_ikke_maaltidet_fra_fryseren(hass, kitchen):
    manager = await new_menu(hass, kitchen, count=3)
    today = dt_util.now().date()
    await do(hass, "set_freezer_meals", date=today.isoformat(), meals=1)
    await do(hass, "mark_cooked", date=today.isoformat())
    meal = manager.meals[0]["id"]
    late = today + timedelta(days=1)
    await do(hass, "eat_from_freezer", meal=meal, date=late.isoformat())
    await new_menu(hass, kitchen, start=today, count=3)
    day = next(d for d in manager.dinners if d.day == late)
    assert day.frozen == meal and len(manager.dinners) == 3
    assert not any("juleaften" in n for n in manager.notes)


async def test_fast_dag_til_fryseren(hass, kitchen, prompts):
    today = dt_util.now().date()
    keys = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
    await do(hass, "set_freezer_day", day=keys[today.weekday()], meals=2)
    manager = await new_menu(hass, kitchen)
    assert [d.freeze for d in manager.dinners] == [2, 0, 0]
    assert any("god at fryse" in p for p in prompts)
    await do(hass, "set_freezer_day", day="off")
    assert manager.batch is None and manager.settings.batch is None


# --- madpakker ------------------------------------------------------------------------------------


async def test_madpakker(hass, kitchen, prompts):
    manager = await new_menu(hass, kitchen)
    days = [manager.dinners[0].day + timedelta(days=n) for n in (1, 2)]
    dates = [d.isoformat() for d in days]
    made = await do(hass, "make_lunches", answer=True, dates=dates)
    assert made == {"lunches": ["Kyllingewrap", "Ærtesalat"]}
    assert manager.dinners[0].dish.name in prompts[-1]
    first = manager.extras[0]
    # Uden valg er det til barnet, og mængden følger alderen
    assert (first.kind, first.day, first.people) == ("lunch", days[0], 1.0)
    child = next(p for p in manager.household_summary() if p["name"] == "Emil")
    assert first.factor * 4 == pytest.approx(child["portion"], abs=0.01)
    assert any(i.name == "tortilla" for i in manager.shopping.items)
    # Aftensmaden er stadig med i en ny menu de dage
    assert not manager.extra_dinner_dates()

    # Den samme madpakke foreslås ikke igen, og allergien gælder også her
    await do(hass, "set_allergies", person="Emil", items="ærter")
    await do(hass, "unplan_recipe", id=manager.extras[1].id)
    with pytest.raises(ServiceValidationError, match="ærter"):
        await do(hass, "make_lunches", dates=dates[1:], people="Simon, Emil")
    assert len(manager.extras) == 1
    # En ny omgang afløser den gamle
    LUNCH.append(_dish("Rugbrød med æg", "rugbrød", "æg"))
    try:
        await do(hass, "make_lunches", dates=dates[:1], people=["Simon", "Emil"])
    finally:
        LUNCH.pop()
    assert [(e.dish.name, e.people) for e in manager.extras] == [("Rugbrød med æg", 2.0)]
    with pytest.raises(ServiceValidationError):
        await do(hass, "make_lunches", dates=["2020-01-01"])


# --- aften med gæster ------------------------------------------------------------------------


@pytest.fixture
def bar(hass):
    calls = []

    async def plan_party(call):
        calls.append(dict(call.data))
        drinks = [
            {"id": "a", "name": "Amaretto Sour", "count": 4, "ingredients": ["Amaretto"]},
            {"id": "g", "name": "Gin & Tonic", "count": 4, "ingredients": ["Gin", "Tonic"]},
        ]
        chosen = [d for d in drinks if d["id"] not in call.data["without"]]
        return {"drinks": chosen, "shopping": ["2 x Gin 70 cl", "3 lime"], "ice_kg": 2}

    hass.services.async_register(
        "barmate", "plan_party", plan_party, supports_response=SupportsResponse.ONLY
    )
    return calls


async def test_aften_med_gaester(hass, kitchen, bar, freezer):
    manager = await new_menu(hass, kitchen)
    lights = async_mock_service(hass, "roommate", "cosy_lights")
    day = manager.dinners[1].day
    key = day.isoformat()
    manager.add_manual("3 lime")  # står der i forvejen
    party = await do(
        hass, "plan_party", answer=True, date=key, adults=4, children=1, time="18:30:00",
        allergies="mælk, nødder",
    )  # fmt: skip
    dinner = next(d for d in manager.dinners if d.day == day)
    assert (dinner.extra_adults, dinner.extra_children) == (4, 1)
    assert party["dish"] == dinner.dish.name and party["sides"] == ["Bærsorbet"]
    assert party["allergies"] == ["mælk", "nødder"]
    assert [d["name"] for d in party["drinks"]] == ["Gin & Tonic"]  # amaretto er nødder
    # Husstandens to voksne og ét barn er med
    assert bar[0]["guests"] == 6 and bar[0]["children"] == 2 and bar[1]["without"] == ["a"]
    assert "2 x Gin 70 cl" in manager.manual_items
    side = manager.extras[0]
    assert side.people == 8
    assert side.factor * 4 == pytest.approx(manager.day_units(dinner), abs=0.01)
    assert menu_state(hass, kitchen)["parties"][key]["time"] == "18:30"

    # En ny ret den dag skal også passe gæsterne
    assert "milk" in manager.settings_on([day]).allergies
    assert "milk" not in manager.settings.allergies
    with pytest.raises(ServiceValidationError):
        await do(hass, "plan_party", date=key, adults=2)

    # En ny menu rører ikke aftenen
    await new_menu(hass, kitchen, start=dt_util.now().date())
    kept = next(d for d in manager.dinners if d.day == day)
    assert kept == dinner

    # Lyset tændes én gang, når tiden er inde
    zone = dt_util.get_default_time_zone()
    at = datetime(day.year, day.month, day.day, 18, 30, tzinfo=zone)
    assert not await manager.async_check_party(at - timedelta(minutes=1))
    assert not await manager.async_check_party(at + timedelta(hours=3))
    assert await manager.async_check_party(at)
    assert not await manager.async_check_party(at + timedelta(minutes=1))
    assert len(lights) == 1

    await do(hass, "cancel_party", date=key)
    dinner = next(d for d in manager.dinners if d.day == day)
    assert not dinner.has_changes and not manager.extras and not manager.parties
    assert manager.manual_items == ["3 lime"]


async def test_gaester_uden_de_andre_apps_og_paa_en_tom_dag(hass, kitchen):
    manager = await new_menu(hass, kitchen)
    day = dt_util.now().date() + timedelta(days=20)
    party = await do(
        hass, "plan_party", answer=True, date=day.isoformat(), adults=2, dessert=False,
        time="18:00:00",
    )  # fmt: skip
    assert party["dish"] in {d["name"] for d in MENU} and party["drinks"] == []
    assert len(manager.dinners) == 4 and menu_state(hass, kitchen)["preferences"]["helpers"] == {
        "barmate": False,
        "fixmate": False,
        "wattmate": False,
        "guests": [2, 0],
        "roommate": False,
    }
    at = datetime(day.year, day.month, day.day, 18, 5, tzinfo=dt_util.get_default_time_zone())
    assert not await manager.async_check_party(at)


async def test_behold_retten_til_gaesterne(hass, kitchen):
    manager = await new_menu(hass, kitchen)
    dinner = manager.dinners[1]
    key = dinner.day.isoformat()
    word = dinner.dish.ingredients[0].name
    with pytest.raises(ServiceValidationError):
        await do(hass, "plan_party", date=key, adults=2, keep_dish=True, allergies=word)
    assert not manager.parties and not manager.dinners[1].has_changes
    await do(hass, "plan_party", date=key, adults=2, keep_dish=True)
    assert manager.dinners[1].dish == dinner.dish and manager.dinners[1].extra_adults == 2


async def test_fejler_kokken_er_intet_aendret(hass, kitchen):
    manager = await new_menu(hass, kitchen)
    before = list(manager.dinners)

    async def down(call):
        return {"conversation_id": "x", "data": "beklager"}

    hass.services.async_register(
        "ai_task", "generate_data", down, supports_response=SupportsResponse.ONLY
    )
    day = manager.dinners[1].day.isoformat()
    for service, data in (
        ("plan_party", {"date": day, "adults": 3}),
        ("make_lunches", {"dates": [day]}),
    ):
        with pytest.raises(ServiceValidationError):
            await do(hass, service, **data)
        assert manager.dinners == before and not manager.extras and not manager.parties


async def test_ingen_drinks_alle_taaler(hass, kitchen, bar):
    manager = await new_menu(hass, kitchen)
    key = manager.dinners[1].day.isoformat()
    await do(hass, "plan_party", date=key, adults=2, allergies="gin, nødder")
    party = manager.party_state()[key]
    assert party["drinks"] == [] and any("alle tåler" in n for n in party["notes"])
