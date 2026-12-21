"""Stan przestrzeni OurMatters w HA: pełne pobranie przez REST + zmiany na żywo z WebSocket."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import copy
from dataclasses import dataclass, field
from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ApiError, AuthError, OurMattersApi
from .const import (
    CONF_SPACE_ID,
    DOMAIN,
    EVENT_ITEM_ADDED,
    EVENT_ITEM_COMPLETED,
    EVENT_ITEM_REMOVED,
    EVENT_ITEM_UPDATED,
    FALLBACK_REFRESH_MINUTES,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class SpaceState:
    space_id: str
    lists: dict[str, dict] = field(default_factory=dict)
    items: dict[str, list[dict]] = field(default_factory=dict)
    categories: list[dict] = field(default_factory=list)
    stores: list[dict] = field(default_factory=list)
    members: list[dict] = field(default_factory=list)

    def item(self, item_id: str) -> dict | None:
        for items in self.items.values():
            for it in items:
                if it["id"] == item_id:
                    return it
        return None

    def open_count(self, list_id: str) -> int:
        return sum(1 for i in self.items.get(list_id, []) if i["status"] == "open")


def _sorted(items: list[dict]) -> list[dict]:
    return sorted(items, key=lambda i: (i["position"], i["created_at"]))


class OurMattersCoordinator(DataUpdateCoordinator[SpaceState]):
    """Jedna przestrzeń = jeden koordynator. WebSocket jest głównym źródłem zmian, odpytywanie tylko zapasem."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: OurMattersApi) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_{entry.data[CONF_SPACE_ID]}",
            update_interval=timedelta(minutes=FALLBACK_REFRESH_MINUTES),
        )
        self.api = api
        self.space_id: str = entry.data[CONF_SPACE_ID]
        self.last_seq: int | None = None
        self.connected = False
        self._listener: asyncio.Task | None = None
        # Surowe zdarzenia dla subskrybentów (karta dashboardu przez WebSocket HA).
        self._raw_listeners: list[Callable[[dict], None]] = []

    # --- Pełne pobranie ---

    async def _async_update_data(self) -> SpaceState:
        try:
            lists, categories, stores, members = await asyncio.gather(
                self.api.lists(self.space_id),
                self.api.categories(self.space_id),
                self.api.stores(self.space_id),
                self.api.members(self.space_id),
            )
            item_lists = await asyncio.gather(*(self.api.items(lst["id"]) for lst in lists))
        except AuthError as err:
            raise ConfigEntryAuthFailed("Token OurMatters został odrzucony") from err
        except ApiError as err:
            raise UpdateFailed(str(err)) from err
        return SpaceState(
            space_id=self.space_id,
            lists={lst["id"]: lst for lst in lists},
            items={lst["id"]: _sorted(items) for lst, items in zip(lists, item_lists, strict=True)},
            categories=categories,
            stores=stores,
            members=members,
        )

    # --- WebSocket ---

    def start_listener(self) -> None:
        if self._listener is None:
            self._listener = self.config_entry.async_create_background_task(
                self.hass, self.api.listen(lambda: self.last_seq, self._on_message, self._on_connected), f"{DOMAIN}_ws_{self.space_id}"
            )

    async def stop_listener(self) -> None:
        if self._listener is not None:
            self._listener.cancel()
            self._listener = None

    async def _on_connected(self, connected: bool) -> None:
        if connected and not self.connected and self.last_seq is None:
            # Pierwsze połączenie bez punktu odniesienia: dociągamy stan, żeby nic nie zginęło.
            await self.async_request_refresh()
        self.connected = connected

    async def _on_message(self, msg: dict) -> None:
        if msg["type"] == "resync":
            self.last_seq = None
            await self.async_request_refresh()
            return
        self.last_seq = msg["seq"]
        if msg["space_id"] != self.space_id or self.data is None:
            return
        self._apply(msg)

    @callback
    def async_add_raw_listener(self, cb: Callable[[dict], None]) -> Callable[[], None]:
        self._raw_listeners.append(cb)

        def remove() -> None:
            if cb in self._raw_listeners:
                self._raw_listeners.remove(cb)

        return remove

    @callback
    def _apply(self, ev: dict) -> None:
        state = copy.copy(self.data)
        state.lists = dict(state.lists)
        state.items = dict(state.items)
        entity, op, data = ev["entity"], ev["op"], ev.get("data")
        fired: tuple[str, dict, dict | None] | None = None

        if entity == "item":
            old = state.item(ev["id"])
            list_id = (data or {}).get("list_id") or (old or {}).get("list_id")
            if old is not None and old["list_id"] in state.items:
                state.items[old["list_id"]] = [i for i in state.items[old["list_id"]] if i["id"] != ev["id"]]
            if op != "delete" and data and list_id in state.items:
                if old is not None and old.get("version", 0) > data.get("version", 0):
                    data = old
                state.items[list_id] = _sorted([*state.items[list_id], data])
            if op == "create":
                fired = (EVENT_ITEM_ADDED, data, None)
            elif op == "delete":
                fired = (EVENT_ITEM_REMOVED, old or {"id": ev["id"], "list_id": list_id}, old)
            elif data and data["status"] == "done" and (old is None or old["status"] != "done"):
                fired = (EVENT_ITEM_COMPLETED, data, old)
            else:
                fired = (EVENT_ITEM_UPDATED, data, old)
        elif entity == "list":
            if op == "delete" or (data and data.get("archived")):
                state.lists.pop(ev["id"], None)
                state.items.pop(ev["id"], None)
            elif data:
                state.lists[ev["id"]] = data
                state.items.setdefault(ev["id"], [])
        elif entity in ("category", "store"):
            key = "categories" if entity == "category" else "stores"
            rows = [r for r in getattr(state, key) if r["id"] != ev["id"]]
            if op != "delete" and data:
                rows.append(data)
            setattr(state, key, sorted(rows, key=lambda r: (r["sort_order"], r["name"])))
        elif entity == "member":
            members = [m for m in state.members if m["user_id"] != ev["id"]]
            if op != "delete" and data:
                members.append(data)
            state.members = members

        for lid in state.lists:
            state.lists[lid] = {**state.lists[lid], "open_count": state.open_count(lid)}
        self.async_set_updated_data(state)

        for cb in list(self._raw_listeners):
            cb(ev)
        if fired:
            self._fire(ev, *fired)

    def _fire(self, ev: dict, event_type: str, item: dict | None, old: dict | None) -> None:
        item = item or {}
        list_id = item.get("list_id")
        lst = self.data.lists.get(list_id or "", {})
        ent_reg = er.async_get(self.hass)
        entity_id = ent_reg.async_get_entity_id("todo", DOMAIN, f"{self.config_entry.unique_id}_{list_id}") if list_id else None
        payload: dict[str, Any] = {
            "space_id": self.space_id,
            "list_id": list_id,
            "list_name": lst.get("name"),
            "list_type": lst.get("type"),
            "entity_id": entity_id,
            "item_id": ev["id"],
            "title": item.get("title"),
            "status": item.get("status"),
            "quantity": item.get("quantity"),
            "unit": item.get("unit"),
            "due_at": item.get("due_at"),
            "assignee_id": item.get("assignee_id"),
            "ha_entity_id": item.get("ha_entity_id"),
            "actor": ev.get("actor"),
        }
        if event_type == EVENT_ITEM_UPDATED and old:
            payload["changed"] = sorted(k for k in item if k not in ("version", "updated_at", "updated_by") and item.get(k) != old.get(k))
        self.hass.bus.async_fire(event_type, payload)
