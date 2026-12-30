"""Mange handlinger i tilfældig rækkefølge: ingen uventede fejl, og tilstanden hænger sammen."""

import random
from datetime import timedelta

import pytest
import voluptuous as vol
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.menumate.const import DOMAIN

from .test_new_features import make_menu


@pytest.mark.parametrize("seed", range(8))
async def test_fuzz(hass: HomeAssistant, setup: MockConfigEntry, seed: int) -> None:
    rng = random.Random(seed)
    m = setup.runtime_data
    await make_menu(hass)
    today = dt_util.now().date()

    def day():
        return (today + timedelta(days=rng.randint(-2, 8))).isoformat()

    def key():
        rows = m.rows()
        return rng.choice(rows).key if rows else "x"

    def week():
        return rng.choice(m.weeks)["id"] if m.weeks else "x"

    actions = [
        ("generate_plan", lambda: {}),
        ("replace_dish", lambda: {"dates": [day()]}),
        (
            "set_cooking_time",
            lambda: {
                "minutes": rng.choice([0, 20, 45]),
                "days": rng.sample(["mon", "tue", "sat"], 1),
            },
        ),
        ("swap_dishes", lambda: {"date": day(), "other_date": day()}),
        ("set_day_guests", lambda: {"date": day(), "extra_adults": rng.randint(0, 3)}),
        ("recalculate_shopping_list", lambda: {}),
        ("save_week", dict),
        ("use_week", lambda: {"id": week(), "period": rng.choice(["rest_of_week", "next_week"])}),
        ("remove_week", lambda: {"id": week()}),
        ("generate_plan", lambda: {"use_up": True, "dinners": rng.randint(1, 4)}),
        (
            "save_guest",
            lambda: {"name": rng.choice(["Mormor", "Bo"]), "adults": rng.randint(0, 3)},
        ),
        (
            "plan_party",
            lambda: {"date": day(), "guests": rng.choice(["Mormor", "Bo"]), "drinks_per_guest": 0},
        ),
        ("cancel_party", lambda: {"date": day()}),
        ("remove_guest", lambda: {"id": rng.choice(["Mormor", "Bo"])}),
        ("rate_dish", lambda: {"verdict": rng.choice(["hit", "fine", "dislike"])}),
        (
            "add_pantry_item",
            lambda: {"name": rng.choice(["2 kg kartofler", "6 æg", "mælk", "1 l fløde"])},
        ),
        ("remove_pantry_item", lambda: {"name": rng.choice(["kartofler", "æg", "mælk"])}),
        ("set_leftovers", lambda: {"date": day(), "leftovers": rng.random() < 0.6}),
        (
            "update_pantry_item",
            lambda: {"name": rng.choice(["kartofler", "æg"]), "change": rng.choice([-1, 1, -500])},
        ),
        ("mark_cooked", lambda: {"date": day(), "cooked": rng.random() < 0.7}),
        ("skip_dish", lambda: {"date": day(), "skipped": rng.random() < 0.6}),
        ("add_staple", lambda: {"name": rng.choice(["salt", "olie", "ris"])}),
        ("remove_staple", lambda: {"name": rng.choice(["salt", "olie", "ris"])}),
        (
            "staple_missing",
            lambda: {"name": rng.choice(["salt", "olie"]), "missing": rng.random() < 0.5},
        ),
        ("set_preferred_product", lambda: {"item": "mælk", "preferred": "letmælk"}),
        ("remove_preferred_product", lambda: {"item": "mælk"}),
        ("add_shopping_item", lambda: {"item": rng.choice(["mælk", "kaffe", "Mælk"])}),
        (
            "set_menu_days",
            lambda: {
                "days": rng.sample(
                    ["mon", "tue", "wed", "thu", "fri", "sat", "sun"], rng.randint(1, 7)
                )
            },
        ),
        ("set_milk", lambda: {"milk": rng.choice(["none", "letmaelk", "minimaelk"])}),
        ("easy_evening", lambda: {}),
        ("clear_shopping_list", lambda: {}),
        ("set_paid_price", lambda: {"key": key(), "price": rng.choice([5, 12.5])}),
        (
            "add_recipe",
            lambda: {
                "name": rng.choice(["Ret A", "Ret B"]),
                "minutes": 20,
                "ingredients": "800 g kartofler\n2 løg",
            },
        ),
        ("remove_recipe", lambda: {"name": rng.choice(["Ret A", "Ret B"])}),
        ("save_as_recipe", lambda: {"date": day()}),
        ("set_own_recipe_count", lambda: {"count": rng.randint(0, 7)}),
        ("set_dinner_time", lambda: {"time": rng.choice(["", "18:00", "17:30"])}),
        ("add_receipt", lambda: {"amount": 123.5}),
        ("set_history_days", lambda: {"days": 90}),
    ]
    for _ in range(90):
        name, data = rng.choice(actions)
        try:
            payload = data()
        except Exception:
            continue
        try:
            await hass.services.async_call(DOMAIN, name, payload, blocking=True)
        except (ServiceValidationError, vol.Invalid):
            pass
        except Exception as err:
            raise AssertionError(f"{name} {payload}: {type(err).__name__}: {err}") from err
        if rng.random() < 0.3:
            rows = m.rows()
            if rows:
                await m.async_set_done([rng.choice(rows).key], rng.random() < 0.7)
        await hass.async_block_till_done()
        # Kontroller: entiteter kan læses
        for state in hass.states.async_all():
            assert state.state is not None
        m.store_lists()
        m.economy()
        for d in m.dinners:
            m.dinner_attributes(d)
        await m.async_check_start(dt_util.now())
        keys = [r.key for r in m.rows()]
        assert len(keys) == len(set(keys)), keys
        for item in m.pantry.items:
            assert item.amount is None or item.amount > 0, item
        served = [(e.served_on, e.dish) for e in m.history.entries if e.verdict is None]
        days = {}
        for d, dish in served:
            days.setdefault(d, []).append(dish)
        for d, dishes in days.items():
            assert len(dishes) == 1, (d, dishes)
        planned = {d.day.isoformat() for d in m.dinners}
        for k in m.skipped:
            assert k in planned, k
        for d in m.dinners:
            if d.leftovers_from is not None:
                src = next((x for x in m.dinners if x.day == d.leftovers_from), None)
                assert src is not None and src.dish.name == d.dish.name, (d, src)


async def test_cook_and_undo_restores_pantry(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    m = setup.runtime_data
    for text in ("2 kg kartofler", "3 løg", "1 l mælk", "500 g hakket oksekød"):
        await hass.services.async_call(DOMAIN, "add_pantry_item", {"name": text}, blocking=True)
    await make_menu(hass)
    before = sorted((i.name, round(i.amount or 0, 3), i.unit) for i in m.pantry.items)
    for d in m.dinners[:3]:
        await m.async_mark_cooked(d.day, True)
    for d in m.dinners[:3]:
        await m.async_mark_cooked(d.day, False)
    after = sorted((i.name, round(i.amount or 0, 3), i.unit) for i in m.pantry.items)
    assert before == after


async def test_buy_and_unbuy_restores_pantry(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    m = setup.runtime_data
    await hass.services.async_call(
        DOMAIN, "add_pantry_item", {"name": "1 kg kartofler"}, blocking=True
    )
    await make_menu(hass)
    before = sorted((i.name, round(i.amount or 0, 3), i.unit) for i in m.pantry.items)
    keys = [r.key for r in m.rows()]
    await m.async_set_done(keys, True)
    await m.async_set_done(keys, False)
    after = sorted((i.name, round(i.amount or 0, 3), i.unit) for i in m.pantry.items)
    assert before == after
    assert not m.ledger.purchases


async def test_cooked_day_cannot_be_swapped(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    m = setup.runtime_data
    await make_menu(hass)
    day = m.dinners[0].day
    await m.async_mark_cooked(day)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "replace_dish", {"dates": [day.isoformat()]}, blocking=True
        )


async def test_swapped_day_forgets_skip(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    m = setup.runtime_data
    await make_menu(hass)
    day = m.dinners[1].day
    await m.async_skip(day)
    await hass.services.async_call(
        DOMAIN, "replace_dish", {"dates": [day.isoformat()]}, blocking=True
    )
    assert day.isoformat() not in m.skipped


async def test_same_own_item_twice_is_one_row(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    m = setup.runtime_data
    await make_menu(hass)
    for text in ("kaffe", "Kaffe"):
        await hass.services.async_call(DOMAIN, "add_shopping_item", {"item": text}, blocking=True)
    rows = [r for r in m.rows() if r.is_manual]
    assert len(rows) == 1
    await m.async_remove_rows([rows[0].key])
    assert not [r for r in m.rows() if r.is_manual]


async def test_ai_timeout_becomes_a_message(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    from homeassistant.core import SupportsResponse

    async def slow(call):
        raise TimeoutError

    hass.services.async_register(
        "ai_task", "generate_data", slow, supports_response=SupportsResponse.ONLY
    )
    with pytest.raises(ServiceValidationError, match="TimeoutError"):
        await hass.services.async_call(DOMAIN, "generate_plan", {}, blocking=True)
    assert not setup.runtime_data.generating
