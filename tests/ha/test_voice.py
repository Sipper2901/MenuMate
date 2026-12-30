"""Stemmestyring gennem Home Assistants egen Assist."""

from __future__ import annotations

import json
from datetime import timedelta

import pytest
from homeassistant.components import conversation
from homeassistant.core import Context
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.menumate import voice_ha
from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine.voice import KINDS, SLOW, Command

from .test_v0150 import _do


async def _say(hass, text: str) -> str:
    result = await hass.services.async_call(
        DOMAIN, "voice_command", {"text": text}, blocking=True, return_response=True
    )
    return result["reply"]


async def _assist(hass, text: str) -> str:
    result = await conversation.async_converse(hass, text, None, Context(), language="da")
    return result.response.speech.get("plain", {}).get("speech", "")


@pytest.fixture
async def assist(hass, entry, ai_calls):
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "conversation", {})
    hass.config.latitude, hass.config.longitude = 55.3959, 10.3883
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    from ..fakes import FakeProvider

    entry.runtime_data._provider = FakeProvider()
    return entry


def test_every_command_has_a_handler() -> None:
    for kind in set(KINDS) - SLOW:
        assert hasattr(voice_ha.VoiceMixin, f"_say_{kind}"), kind


async def test_assist_does_several_things_without_any_setup(hass, assist) -> None:
    manager = assist.runtime_data
    await _do(hass, "add_pantry_item", name="1 l mælk")
    reply = await _assist(hass, "Sæt kaffe og havregryn på listen, og vi har brugt mælken")
    assert "Kaffe og havregryn står på listen." in reply
    assert "mælken er trukket fra lageret" in reply.casefold()
    assert manager.manual_items == ["kaffe", "havregryn"] and not manager.pantry.items
    assert "Der er ingen menu endnu" in await _assist(hass, "hvad er ugens menu")
    assert "står på listen" in await _assist(hass, "Kokken, vi mangler salt")


async def test_the_rest_of_the_house_is_left_alone(hass, assist) -> None:
    for text in ("tænd lyset i stuen", "sæt lyset til 50 procent", "hvad er klokken"):
        await _assist(hass, text)
    assert assist.runtime_data.manual_items == []


async def test_turned_off_or_old_automations(hass, assist) -> None:
    hass.states.async_set("automation.x", "on", {"id": "menumate_assist_kob"})
    await hass.config_entries.async_reload(assist.entry_id)
    await hass.async_block_till_done()
    await _assist(hass, "sæt kaffe på listen")
    assert assist.runtime_data.manual_items == []
    hass.states.async_remove("automation.x")
    hass.config_entries.async_update_entry(assist, options={**assist.options, "voice": False})
    await hass.async_block_till_done()
    await _assist(hass, "sæt kaffe på listen")
    assert assist.runtime_data.manual_items == []


async def test_the_menu_by_voice(hass, setup) -> None:
    manager = setup.runtime_data
    today = dt_util.now().date()
    await _do(hass, "generate_plan", start_date=today.isoformat())
    dish = manager.dinners[0].dish.name
    assert dish in await _say(hass, "hvad skal vi have i dag")
    assert dish in await _say(hass, "hvad skal vi bruge til maden")
    assert dish in await _say(hass, "hvad er ugens menu")
    assert "minutter" in await _say(hass, "hvornår skal vi gå i gang")
    assert "På listen står" in await _say(hass, "hvad mangler vi")
    reply = await _say(hass, "vi får to gæster i morgen og emil spiser ikke med i dag")
    assert "2 ekstra i morgen" in reply and "Emil spiser ikke med i dag" in reply
    assert manager.dinners[1].extra_adults == 2 and manager.dinners[0].absent == ("p3",)
    reply = await _say(hass, "maden var et hit, godkend menuen og vi spiser ude i morgen")
    assert "godkendt" in reply and "ude i morgen" in reply
    assert manager.approved_at and manager.out_dates() == [today + timedelta(days=1)]
    assert "ude i morgen" in await _say(hass, "hvad skal vi have i morgen")
    assert "kroner" in await _say(hass, "hvor meget har vi brugt på mad")


async def test_pantry_questions_partial_use_and_bought(hass, setup) -> None:
    manager = setup.runtime_data
    reply = await _say(hass, "læg 500 g smør og 6 æg på lager og læg oksekød i fryseren")
    assert "lagt på lageret" in reply and "Oksekød er lagt i fryseren" in reply
    await _say(hass, "vi har brugt 200 g smør")
    assert manager.pantry.get("smør").base_amount().value == pytest.approx(0.3)
    reply = await _say(hass, "har vi æg hjemme")
    assert "Ja, I har" in reply
    assert "ikke ost" in await _say(hass, "har vi ost hjemme")
    await _say(hass, "vi mangler brød og ost")
    reply = await _say(hass, "vi har købt brød og fjern osten fra listen")
    assert "Brød er købt" in reply and "Osten er taget af listen" in reply
    assert "manual:brød" in manager.checked and manager.manual_items == ["brød"]
    assert "stod ikke på lageret" in await _say(hass, "vi har brugt kaviar")


async def test_timers_wishes_and_help(hass, setup) -> None:
    manager = setup.runtime_data
    await _say(
        hass, "start et køkkenur på 12 minutter til pasta og vi vil gerne have pizza i næste uge"
    )
    assert manager.timers[0]["name"] == "pasta" and manager.next_wishes == "pizza"
    assert "stoppet" in await _say(hass, "stop køkkenuret") and not manager.timers
    assert "flere ting" in await _say(hass, "kokken, hvad kan jeg sige")


async def test_a_new_menu_is_made_in_the_background(hass, setup) -> None:
    assert "går i gang" in await _say(hass, "sæt kaffe på listen og lav en ny menu til næste uge")
    await hass.async_block_till_done(wait_background_tasks=True)
    assert setup.runtime_data.dinners and setup.runtime_data.manual_items == ["kaffe"]


async def test_the_ai_reads_what_the_rules_do_not_know(hass, setup) -> None:
    body = json.dumps({"commands": [{"kind": "add", "items": ["toiletpapir"]}]})
    calls = async_mock_service(
        hass, "ai_task", "generate_data", response={"conversation_id": "t", "data": body}
    )
    reply = await _say(hass, "toiletpapiret synger på sidste vers")
    assert len(calls) == 1 and "Toiletpapir står på listen" in reply
    # En fejl i én ting stopper ikke de andre
    reply = await _say(hass, "vi spiser ude i dag, byt mandag og mandag og sæt te på listen")
    assert "Te står på listen" in reply


async def test_one_wrong_item_does_not_stop_the_rest(hass, setup) -> None:
    manager = setup.runtime_data
    await _say(hass, "læg 2 l mælk, 500 g smør og 6 æg på lager")
    reply = await manager._reply(Command("used", ("3 kg mælk", "smør", "kaviar", "æg", "æg")))
    assert "kg" in reply and "Smør, æg og æg er trukket fra lageret." in reply
    assert "Kaviar stod ikke på lageret." in reply
    assert [i.name for i in manager.pantry.items] == ["mælk"]
    await manager._reply(Command("avoid", ("koriander",)))
    reply = await manager._reply(Command("avoid", ("koriander", "oliven")))
    assert "Oliven bliver ikke brugt mere." in reply and "koriander" in reply.casefold()
    reply = await manager._reply(Command("favorite", ("oliven", "laks")))
    assert "Laks bliver brugt oftere." in reply and len(manager.favorites) == 1


async def test_every_command_on_a_real_menu(hass, setup) -> None:
    manager = setup.runtime_data
    today = dt_util.now().date()
    one, two, three = (today + timedelta(days=n) for n in (1, 2, 3))

    async def say(kind, *items, **more) -> str:
        return await manager._reply(Command(kind, items, **more))

    for kind in ("dish", "recipe", "start", "cooked", "skip"):
        assert "Der er ingen ret" in await say(kind)
    assert "ikke noget på lageret" in await say("stock")
    assert "ingen menu" in await say("menu_cost")
    assert "ingen menu" in await say("recalc") and "REMA" in await say("rema")
    await _do(hass, "generate_plan", start_date=one.isoformat())
    manager._set_options(monthly_budget=3000, dinner_time="18:00:00", cooks=True)
    await hass.async_block_till_done()
    assert "Næste er" in await say("dish") and "Gå i gang kl. 1" in await say("start", day=one)
    await say("stock_add", "2 l mælk", "500 g kylling", frozen=True)
    assert await say("stock", frozen=True) == "I har 2 l mælk og 500 g kylling."
    assert await say("still", "mælk", "guld") == (
        "Godt, mælk er der stadig. Guld stod ikke på lageret."
    )
    assert await say("cook", "simone", day=one) == "Simone laver mad i morgen."
    assert await say("who_cooks", day=one) == "Simone laver mad i morgen."
    assert "Der er 3000 kroner tilbage" in await say("budget")
    cost = f"{manager.shopping.total_with_guess:.0f}"
    assert f"cirka {cost} kroner" in await say("menu_cost")
    assert "regnet om" in await say("recalc")
    left = await say("list")
    name = left.removeprefix("På listen står ").split(",")[0].split(" og ")[0].rstrip(".")
    assert "taget af listen" in await say("remove", name) and name not in await say("list")
    first, second = manager.dinners[1].dish.name, manager.dinners[2].dish.name
    assert "byttet plads" in await say("swap_days", day=two, other=three)
    assert [d.dish.name for d in manager.dinners[1:3]] == [second, first]
    assert "Velbekomme" in await say("cooked", day=one)
    assert "kan ikke flyttes" in await say("swap_days", day=one, other=two)
    assert "ude" in await say("eat_out", day=two) and manager.out_dates() == [two]
    assert "hjemme" in await say("eat_in", day=two) and not manager.out_dates()
    assert "sprunget over" in await say("skip", day=two)
    assert "dagen efter" in await say("double", day=two) and manager.dinners[2].is_leftovers
    assert second in await say("rate", text="hit", day=two)
    for command in (Command("easy", day=two), Command("swap", day=two, text="fisk")):
        before = manager.dinners[1].dish.name
        await manager._do_slow([command])
        assert manager.dinners[1].dish.name != before
