"""Knapper: lav en ny menu, regn indkøbslisten om og nem aften."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import MenuMateConfigEntry
from .entity import MenuMateEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MenuMateConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    manager = entry.runtime_data
    async_add_entities(
        [
            GenerateButton(manager),
            RecalculateButton(manager),
            EasyEveningButton(manager),
            GuestsButton(manager),
        ]
    )


class GenerateButton(MenuMateEntity, ButtonEntity):
    _attr_icon = "mdi:playlist-star"

    def __init__(self, manager) -> None:
        super().__init__(manager, "generate")

    async def async_press(self) -> None:
        # Som kortet: midt i ugen kun til og med søndag, så næste uge ikke bliver lavet om.
        weekend = dt_util.now().weekday() >= 5
        await self.manager.async_generate(period="next_week" if weekend else "rest_of_week")


class RecalculateButton(MenuMateEntity, ButtonEntity):
    """Regn indkøbslisten og priserne om for den menu, der er. AI'en bruges ikke."""

    _attr_icon = "mdi:cart-arrow-down"

    def __init__(self, manager) -> None:
        super().__init__(manager, "recalculate")

    async def async_press(self) -> None:
        await self.manager.async_refresh_list()


class EasyEveningButton(MenuMateEntity, ButtonEntity):
    """Skift den første ret fra i dag, der ikke er lavet, til noget hurtigt."""

    _attr_icon = "mdi:lightning-bolt-outline"

    def __init__(self, manager) -> None:
        super().__init__(manager, "easy_evening")

    async def async_press(self) -> None:
        await self.manager.async_easy_evening()


class GuestsButton(MenuMateEntity, ButtonEntity):
    """Gæster i aften: menu, drinks, indkøb og lys på én gang."""

    _attr_icon = "mdi:account-group"

    def __init__(self, manager) -> None:
        super().__init__(manager, "guests_tonight")

    async def async_press(self) -> None:
        await self.manager.async_guests_tonight()
