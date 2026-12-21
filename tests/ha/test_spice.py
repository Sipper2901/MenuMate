"""Chili-styrken kan vælges direkte fra kortet."""

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.menumate.const import DOMAIN


async def test_set_spice_saves_the_option(hass: HomeAssistant, setup: MockConfigEntry) -> None:
    await hass.services.async_call(DOMAIN, "set_spice", {"spice": "hot"}, blocking=True)
    await hass.async_block_till_done()
    assert setup.options["spice"] == "hot"
    assert setup.runtime_data.settings.spice == "hot"
