"""Indkøbslisterne som Home Assistant to-do-lister: én samlet og én pr. butik."""

from __future__ import annotations

from dataclasses import replace
from datetime import date

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import MenuMateConfigEntry
from .engine.ingredients import normalise_name
from .engine.lists import Row, slug
from .engine.pantry import PantryItem, parse_pantry_text, split_pantry_text
from .engine.shopping import offer_end_text
from .entity import MenuMateEntity
from .manager import MenuMateManager, signal

FEATURES = (
    TodoListEntityFeature.CREATE_TODO_ITEM
    | TodoListEntityFeature.DELETE_TODO_ITEM
    | TodoListEntityFeature.UPDATE_TODO_ITEM
    | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MenuMateConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    manager = entry.runtime_data
    async_add_entities([ShoppingTodo(manager), PantryTodo(manager)])

    known: dict[str, StoreTodo] = {}
    registry = er.async_get(hass)
    prefix = f"{entry.entry_id}_store_"

    @callback
    def sync_store_lists() -> None:
        """Én liste pr. butik på den nuværende menu. Butikker, der ikke er med mere, fjernes."""
        current = {slug(name): name for name in manager.store_names()}
        new = []
        for key, name in current.items():
            if key not in known:
                known[key] = StoreTodo(manager, name)
                new.append(known[key])
        for key in [k for k in known if k not in current]:
            entity = known.pop(key)
            if entity.entity_id and registry.async_get(entity.entity_id):
                registry.async_remove(entity.entity_id)
        if new:
            async_add_entities(new)

    # Lister fra butikker, der var med før en genstart, men ikke er det nu.
    current_ids = {f"{prefix}{slug(name)}" for name in manager.store_names()}
    for reg_entry in er.async_entries_for_config_entry(registry, entry.entry_id):
        if reg_entry.unique_id.startswith(prefix) and reg_entry.unique_id not in current_ids:
            registry.async_remove(reg_entry.entity_id)

    sync_store_lists()
    entry.async_on_unload(async_dispatcher_connect(hass, signal(entry.entry_id), sync_store_lists))


def _description(manager: MenuMateManager, row: Row) -> str | None:
    item = row.item
    if item is None:
        return None
    parts = []
    price = item.price_text(manager.language)
    if price:
        parts.append(price)
    if item.offer_name:
        parts.append(item.offer_name)
    ends = offer_end_text(item.offer_ends, dt_util.now().date(), manager.language)
    if ends:
        parts.append(ends)
    if item.note:
        parts.append(item.note)
    return " · ".join(parts) or None


def _todo_item(manager: MenuMateManager, row: Row, *, with_store: bool) -> TodoItem:
    status = TodoItemStatus.COMPLETED if row.key in manager.checked else TodoItemStatus.NEEDS_ACTION
    summary = manager.shown_text(row)
    if with_store and row.store and (row.item or manager.own_price(row).get("text")):
        summary = f"{summary} ({row.store})"
    return TodoItem(
        uid=row.key, summary=summary, status=status, description=_description(manager, row)
    )


class _BaseTodo(MenuMateEntity, TodoListEntity):
    _attr_icon = "mdi:cart"
    _attr_supported_features = FEATURES

    def _rows(self) -> list[Row]:
        raise NotImplementedError

    def _store_for_new(self) -> str | None:
        return None

    async def async_create_todo_item(self, item: TodoItem) -> None:
        text = (item.summary or "").strip()
        if not text:
            raise ServiceValidationError(self.manager.tr("item_needs_name"))
        self.manager.add_manual(text, self._store_for_new())
        await self.manager.async_save()
        self.manager.notify()

    async def async_update_todo_item(self, item: TodoItem) -> None:
        if item.uid is None:
            return
        manager = self.manager
        done = item.status == TodoItemStatus.COMPLETED
        text = " ".join((item.summary or "").split())
        old = next((i for i in self.todo_items or () if i.uid == item.uid), None)
        if old is not None and text and text != old.summary and manager.is_own_row(item.uid):
            await manager.async_rename_own(item.uid, text, done)
            return
        await manager.async_set_done([item.uid], done)

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        await self.manager.async_remove_rows(uids)


class ShoppingTodo(_BaseTodo):
    """Den samlede liste: alle butikker, sorteret butik for butik."""

    def __init__(self, manager: MenuMateManager) -> None:
        super().__init__(manager, "shopping")

    @property
    def todo_items(self) -> list[TodoItem]:
        manager = self.manager
        return [_todo_item(manager, row, with_store=True) for row in manager.rows()]


class StoreTodo(_BaseTodo):
    """Listen til én butik, med varerne i den rækkefølge, man går forbi dem i butikken."""

    def __init__(self, manager: MenuMateManager, store: str) -> None:
        super().__init__(manager, f"store_{slug(store)}")
        self.store = store
        self._attr_translation_key = "store_list"
        self._attr_translation_placeholders = {"store": store}

    @property
    def todo_items(self) -> list[TodoItem]:
        manager = self.manager
        rows = manager.rows_by_store().get(self.store, [])
        return [_todo_item(manager, row, with_store=False) for row in rows]

    def _store_for_new(self) -> str | None:
        return self.store

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        return {"store": self.store}


class PantryTodo(MenuMateEntity, TodoListEntity):
    """Lageret som liste: skriv "2 kg kartofler", og AI'en bruger det først.

    At sætte flueben (eller slette) betyder, at det er brugt op, og så fjernes det fra lageret.
    """

    _attr_icon = "mdi:fridge-outline"
    _attr_supported_features = FEATURES

    def __init__(self, manager: MenuMateManager) -> None:
        super().__init__(manager, "pantry_list")

    @property
    def todo_items(self) -> list[TodoItem]:
        language = self.manager.language
        items = []
        # Det, der snart er for gammelt, øverst; så resten i alfabetisk rækkefølge.
        ordered = sorted(
            self.manager.pantry.items,
            key=lambda i: (i.expires is None, i.expires or date.max, i.name.casefold()),
        )
        for item in ordered:
            details = []
            if item.expires:
                details.append(
                    self.manager.tr("pantry_expires", date=item.expires.strftime("%d.%m"))
                )
            if not item.use_first:
                details.append(self.manager.tr("pantry_keep"))
            items.append(
                TodoItem(
                    uid=normalise_name(item.name),
                    summary=item.text(language),
                    status=TodoItemStatus.NEEDS_ACTION,
                    description=" · ".join(details) or None,
                )
            )
        return items

    def _parse(self, text: str) -> list[PantryItem]:
        try:
            parsed = [parse_pantry_text(part) for part in split_pantry_text(text)]
        except ValueError as err:
            raise ServiceValidationError(self.manager.tr("pantry_parse", text=text)) from err
        if not parsed:
            raise ServiceValidationError(self.manager.tr("pantry_parse", text=text))
        return parsed

    async def async_create_todo_item(self, item: TodoItem) -> None:
        await self.manager.async_add_pantry_text((item.summary or "").strip())

    async def async_update_todo_item(self, item: TodoItem) -> None:
        if item.uid is None:
            return
        current = next(
            (i for i in self.manager.pantry.items if normalise_name(i.name) == item.uid), None
        )
        if current is None:
            return
        if item.status == TodoItemStatus.COMPLETED:
            await self.manager.async_remove_pantry(current.name)  # brugt op
            return
        text = (item.summary or "").strip()
        if text and text != current.text(self.manager.language):
            # Ny tekst betyder, at tingen er rettet: den gamle erstattes af den nye.
            parsed = self._parse(text)
            await self.manager.async_remove_pantry(current.name)
            for new in parsed:
                await self.manager.async_add_pantry(
                    replace(
                        current,
                        name=new.name,
                        amount=new.amount,
                        unit=new.unit,
                        more=new.more,
                        frozen=current.frozen or new.frozen,
                    )
                )

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        for uid in uids:
            match = next(
                (i for i in self.manager.pantry.items if normalise_name(i.name) == uid), None
            )
            if match is not None:
                await self.manager.async_remove_pantry(match.name)
