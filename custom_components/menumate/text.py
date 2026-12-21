"""Ønsker til menuen som tekstfelter: til den næste menu, og faste ønsker til alle menuer."""

from __future__ import annotations

from homeassistant.components.text import TextEntity, TextMode
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import MenuMateConfigEntry
from .const import CONF_CHEF_NAME, CONF_WISHES
from .engine.chef import MAX_NAME
from .entity import MenuMateEntity
from .manager import MAX_WISHES, MenuMateManager


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MenuMateConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    manager = entry.runtime_data
    async_add_entities(
        [NextWishesText(manager), StandingWishesText(manager), ChefNameText(manager)]
    )


class _WishesText(MenuMateEntity, TextEntity):
    _attr_mode = TextMode.TEXT
    _attr_native_min = 0
    _attr_native_max = MAX_WISHES
    _attr_icon = "mdi:chef-hat"


class NextWishesText(_WishesText):
    """Ønsker til den næste menu, fx "noget med laks". Ryddes, når menuen er lavet."""

    def __init__(self, manager: MenuMateManager) -> None:
        super().__init__(manager, "next_wishes")

    @property
    def native_value(self) -> str:
        return self.manager.next_wishes

    async def async_set_value(self, value: str) -> None:
        await self.manager.async_set_wishes(next_menu=value)


class StandingWishesText(_WishesText):
    """Ønsker, der gælder for alle menuer, fx "gerne fisk en gang om ugen"."""

    _attr_icon = "mdi:playlist-star"

    def __init__(self, manager: MenuMateManager) -> None:
        super().__init__(manager, "wishes")

    @property
    def native_value(self) -> str:
        return str(self.manager.options.get(CONF_WISHES) or "")[:MAX_WISHES]

    async def async_set_value(self, value: str) -> None:
        await self.manager.async_set_wishes(always=value)


class ChefNameText(MenuMateEntity, TextEntity):
    """Kokkens navn, fx "Svend". Tomt = "Kokken"."""

    _attr_mode = TextMode.TEXT
    _attr_native_min = 0
    _attr_native_max = MAX_NAME
    _attr_icon = "mdi:account-tie-hat"

    def __init__(self, manager: MenuMateManager) -> None:
        super().__init__(manager, "chef_name")

    @property
    def native_value(self) -> str:
        return str(self.manager.options.get(CONF_CHEF_NAME) or "")[:MAX_NAME]

    async def async_set_value(self, value: str) -> None:
        await self.manager.async_set_chef_name(value)
