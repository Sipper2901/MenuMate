"""Knap til at lave en ny menu."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import MenuMateConfigEntry
from .entity import MenuMateEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MenuMateConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([GenerateButton(entry.runtime_data)])


class GenerateButton(MenuMateEntity, ButtonEntity):
    _attr_icon = "mdi:playlist-star"

    def __init__(self, manager) -> None:
        super().__init__(manager, "generate")

    async def async_press(self) -> None:
        await self.manager.async_generate()
