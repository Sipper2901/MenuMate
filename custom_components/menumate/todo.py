"""Indkøbslisten som en Home Assistant to-do-liste."""

from __future__ import annotations

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import MenuMateConfigEntry
from .engine.ingredients import normalise_name
from .entity import MenuMateEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MenuMateConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([ShoppingTodo(entry.runtime_data)])


class ShoppingTodo(MenuMateEntity, TodoListEntity):
    _attr_icon = "mdi:cart"
    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
    )

    def __init__(self, manager) -> None:
        super().__init__(manager, "shopping")

    @property
    def todo_items(self) -> list[TodoItem]:
        manager = self.manager
        items: list[TodoItem] = []
        for key, item, text in manager.shopping_rows():
            status = (
                TodoItemStatus.COMPLETED if key in manager.checked else TodoItemStatus.NEEDS_ACTION
            )
            summary = text
            description = None
            if item is not None:
                if item.store:
                    summary = f"{text} ({item.store})"
                parts = []
                if item.price is not None:
                    parts.append(f"ca. {item.price:.0f} kr.")
                if item.offer_name:
                    parts.append(item.offer_name)
                if item.valid_until:
                    parts.append(f"tilbud til {item.valid_until.strftime('%d.%m')}")
                if item.note:
                    parts.append(item.note)
                description = " · ".join(parts) or None
            items.append(TodoItem(uid=key, summary=summary, status=status, description=description))
        return items

    async def async_create_todo_item(self, item: TodoItem) -> None:
        text = (item.summary or "").strip()
        if not text:
            raise ServiceValidationError("Varen skal have et navn")
        self.manager.manual_items.append(text)
        await self.manager.async_save()
        self.manager.notify()

    async def async_update_todo_item(self, item: TodoItem) -> None:
        if item.uid is None:
            return
        if item.status == TodoItemStatus.COMPLETED:
            self.manager.checked.add(item.uid)
        else:
            self.manager.checked.discard(item.uid)
        await self.manager.async_save()
        self.manager.notify()

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        manager = self.manager
        for uid in uids:
            if uid.startswith("manual:"):
                manager.manual_items = [
                    t for t in manager.manual_items if f"manual:{normalise_name(t)}" != uid
                ]
            else:
                manager.removed.add(uid)
            manager.checked.discard(uid)
        await manager.async_save()
        manager.notify()
