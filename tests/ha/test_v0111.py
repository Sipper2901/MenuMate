"""0.11.1 i Home Assistant: knapper til «Regn indkøbslisten om» og «Nem aften»."""

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.menumate.const import DOMAIN

from .test_new_features import make_menu


def button(hass: HomeAssistant, entry: MockConfigEntry, key: str) -> str:
    found = er.async_get(hass).async_get_entity_id("button", DOMAIN, f"{entry.entry_id}_{key}")
    assert found
    return found


async def test_recalculate_button_makes_the_list_again(
    hass: HomeAssistant, setup: MockConfigEntry
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    await hass.services.async_call(DOMAIN, "clear_shopping_list", {}, blocking=True)
    assert manager.rows() == [] and manager.list_stale

    await hass.services.async_call(
        "button", "press", {"entity_id": button(hass, setup, "recalculate")}, blocking=True
    )
    await hass.async_block_till_done()
    assert manager.rows() and not manager.list_stale


async def test_easy_evening_button_swaps_the_first_dish(
    hass: HomeAssistant, setup: MockConfigEntry, ai_calls: list
) -> None:
    await make_menu(hass)
    manager = setup.runtime_data
    before = [d.dish.name for d in manager.dinners]
    calls = len(ai_calls)
    await hass.services.async_call(
        "button", "press", {"entity_id": button(hass, setup, "easy_evening")}, blocking=True
    )
    await hass.async_block_till_done()
    assert len(ai_calls) > calls
    assert [d.dish.name for d in manager.dinners][1:] == before[1:]
