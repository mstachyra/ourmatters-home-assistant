"""Każda lista OurMatters jest encją todo.*."""

from __future__ import annotations

from homeassistant.components.todo import TodoItem, TodoItemStatus, TodoListEntity, TodoListEntityFeature
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import TasksConfigEntry
from .api import ApiError
from .const import DOMAIN
from .coordinator import OurMattersCoordinator
from .entity import OurMattersEntity
from .helpers import actor_for, due_to_api, parse_due

TODO_FEATURES = (
    TodoListEntityFeature.CREATE_TODO_ITEM
    | TodoListEntityFeature.UPDATE_TODO_ITEM
    | TodoListEntityFeature.DELETE_TODO_ITEM
    | TodoListEntityFeature.MOVE_TODO_ITEM
    | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
)
DUE_FEATURES = TodoListEntityFeature.SET_DUE_DATE_ON_ITEM | TodoListEntityFeature.SET_DUE_DATETIME_ON_ITEM


async def async_setup_entry(hass: HomeAssistant, entry: TasksConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    coordinator = entry.runtime_data.coordinator
    known: set[str] = set()

    @callback
    def sync_lists() -> None:
        current = set(coordinator.data.lists)
        new = current - known
        if new:
            known.update(new)
            async_add_entities(OurMattersTodoList(coordinator, list_id) for list_id in new)
        # Usunięte i zarchiwizowane listy znikają z rejestru encji.
        ent_reg = er.async_get(hass)
        for list_id in known - current:
            known.discard(list_id)
            if entity_id := ent_reg.async_get_entity_id("todo", DOMAIN, f"{entry.unique_id}_{list_id}"):
                ent_reg.async_remove(entity_id)

    sync_lists()
    entry.async_on_unload(coordinator.async_add_listener(sync_lists))


class OurMattersTodoList(OurMattersEntity, TodoListEntity):
    def __init__(self, coordinator: OurMattersCoordinator, list_id: str) -> None:
        super().__init__(coordinator)
        self.list_id = list_id
        self._attr_unique_id = f"{coordinator.config_entry.unique_id}_{list_id}"

    @property
    def _list(self) -> dict | None:
        return self.coordinator.data.lists.get(self.list_id)

    @property
    def available(self) -> bool:
        return super().available and self._list is not None

    @property
    def name(self) -> str | None:
        return self._list["name"] if self._list else None

    @property
    def icon(self) -> str:
        if self._list and self._list.get("icon", "") and str(self._list["icon"]).startswith("mdi:"):
            return self._list["icon"]
        return "mdi:cart-outline" if self._list and self._list["type"] == "shopping" else "mdi:clipboard-check-outline"

    @property
    def supported_features(self) -> TodoListEntityFeature:
        if self._list and self._list["type"] == "todo":
            return TODO_FEATURES | DUE_FEATURES
        return TODO_FEATURES

    @property
    def extra_state_attributes(self) -> dict:
        lst = self._list or {}
        return {
            "list_id": self.list_id,
            "list_type": lst.get("type"),
            "space_id": lst.get("space_id"),
            # Karta rozpoznaje po tym encje OurMatters i wie, z którego wpisu wziąć listę.
            "entry_id": self.coordinator.config_entry.entry_id,
        }

    @property
    def todo_items(self) -> list[TodoItem] | None:
        items = self.coordinator.data.items.get(self.list_id)
        if items is None:
            return None
        return [
            TodoItem(
                uid=i["id"],
                summary=i["title"],
                status=TodoItemStatus.COMPLETED if i["status"] == "done" else TodoItemStatus.NEEDS_ACTION,
                due=parse_due(i.get("due_at")),
                description=i.get("notes"),
                completed=dt_util.parse_datetime(i["completed_at"]) if i.get("completed_at") else None,
            )
            for i in items
        ]

    async def _actor(self) -> str:
        return await actor_for(self.hass, self._context)

    async def async_create_todo_item(self, item: TodoItem) -> None:
        body: dict = {"title": item.summary or ""}
        if item.description:
            body["notes"] = item.description
        if item.due:
            body["due_at"] = due_to_api(item.due)
        if item.status == TodoItemStatus.COMPLETED:
            body["status"] = "done"
        await self._call(self.coordinator.api.create_item(self.list_id, body, actor=await self._actor()))

    async def async_update_todo_item(self, item: TodoItem) -> None:
        body: dict = {
            "title": item.summary or "",
            "notes": item.description,
            "status": "done" if item.status == TodoItemStatus.COMPLETED else "open",
        }
        if self.supported_features & TodoListEntityFeature.SET_DUE_DATE_ON_ITEM:
            body["due_at"] = due_to_api(item.due)
        await self._call(self.coordinator.api.update_item(item.uid or "", body, actor=await self._actor()))

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        actor = await self._actor()
        for uid in uids:
            await self._call(self.coordinator.api.delete_item(uid, actor=actor))

    async def async_move_todo_item(self, uid: str, previous_uid: str | None = None) -> None:
        ids = [i["id"] for i in self.coordinator.data.items.get(self.list_id, []) if i["id"] != uid]
        index = ids.index(previous_uid) + 1 if previous_uid in ids else 0
        ids.insert(index, uid)
        await self._call(self.coordinator.api.reorder_items(self.list_id, ids, actor=await self._actor()))

    async def _call(self, coro) -> None:
        try:
            await coro
        except ApiError as err:
            raise HomeAssistantError(f"OurMatters: {err.message}") from err
