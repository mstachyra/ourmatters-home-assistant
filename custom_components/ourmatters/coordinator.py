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
    EVENT_PRODUCT_OUT_OF_STOCK,
    EVENT_PRODUCT_STOCK_CHANGED,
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
    # Magazyny: stałe produkty list zakupów, alfabetycznie.
    products: dict[str, list[dict]] = field(default_factory=dict)

    def product(self, product_id: str) -> dict | None:
        return next((p for products in self.products.values() for p in products if p["id"] == product_id), None)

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


def _sorted_products(products: list[dict]) -> list[dict]:
    return sorted(products, key=lambda p: p["name"].casefold())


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
            shopping = [lst["id"] for lst in lists if lst["type"] == "shopping"]
            item_lists, product_lists = await asyncio.gather(
                asyncio.gather(*(self.api.items(lst["id"]) for lst in lists)),
                asyncio.gather(*(self.api.products(list_id) for list_id in shopping)),
            )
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
            products={list_id: _sorted_products(rows) for list_id, rows in zip(shopping, product_lists, strict=True)},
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
        state.products = dict(state.products)
        entity, op, data = ev["entity"], ev["op"], ev.get("data")
        fired: tuple[str, dict, dict | None] | None = None
        stock: tuple[dict, dict] | None = None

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
                state.products.pop(ev["id"], None)
            elif data:
                if op == "update" and ev["id"] not in state.lists:
                    # Lista wróciła z archiwum: jej pozycji i produktów nie ma w zdarzeniu.
                    self.hass.async_create_task(self.async_request_refresh())
                state.lists[ev["id"]] = data
                state.items.setdefault(ev["id"], [])
        elif entity == "product":
            old = state.product(ev["id"])
            list_id = (data or {}).get("list_id") or (old or {}).get("list_id")
            rows = [p for p in state.products.get(list_id, []) if p["id"] != ev["id"]]
            if op == "delete":
                # Pozycje zostają jako zwykłe; API nie wysyła o tym osobnych zdarzeń.
                if list_id in state.items:
                    state.items[list_id] = [{**i, "product_id": None} if i.get("product_id") == ev["id"] else i for i in state.items[list_id]]
            elif data:
                if old is not None and old["version"] > data["version"]:
                    data = old
                rows.append(data)
                if old is not None and old["stock"] != data["stock"]:
                    stock = (data, old)
            if list_id in state.lists:
                state.products[list_id] = _sorted_products(rows)
        elif entity in ("category", "store"):
            key = "categories" if entity == "category" else "stores"
            rows = [r for r in getattr(state, key) if r["id"] != ev["id"]]
            if op != "delete" and data:
                rows.append(data)
            setattr(state, key, sorted(rows, key=lambda r: (r["sort_order"], r["name"])))
            if entity == "category" and op == "delete":
                # API czyści kategorię pozycji i produktów bez osobnych zdarzeń.
                clear = lambda r: {**r, "category_id": None} if r.get("category_id") == ev["id"] else r  # noqa: E731
                state.items = {lid: [clear(i) for i in items] for lid, items in state.items.items()}
                state.products = {lid: [clear(p) for p in products] for lid, products in state.products.items()}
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
        if stock:
            self._fire_stock(ev, *stock)

    def _todo_entity_id(self, list_id: str | None) -> str | None:
        if not list_id:
            return None
        return er.async_get(self.hass).async_get_entity_id("todo", DOMAIN, f"{self.config_entry.unique_id}_{list_id}")

    def _fire_stock(self, ev: dict, product: dict, old: dict) -> None:
        list_id = product["list_id"]
        payload = {
            "space_id": self.space_id,
            "list_id": list_id,
            "list_name": self.data.lists.get(list_id, {}).get("name"),
            "entity_id": self._todo_entity_id(list_id),
            "product_id": product["id"],
            "name": product["name"],
            "old_stock": old["stock"],
            "new_stock": product["stock"],
            "actor": ev.get("actor"),
        }
        self.hass.bus.async_fire(EVENT_PRODUCT_STOCK_CHANGED, payload)
        if product["stock"] == 0:
            self.hass.bus.async_fire(EVENT_PRODUCT_OUT_OF_STOCK, payload)

    def _fire(self, ev: dict, event_type: str, item: dict | None, old: dict | None) -> None:
        item = item or {}
        list_id = item.get("list_id")
        lst = self.data.lists.get(list_id or "", {})
        payload: dict[str, Any] = {
            "space_id": self.space_id,
            "list_id": list_id,
            "list_name": lst.get("name"),
            "list_type": lst.get("type"),
            "entity_id": self._todo_entity_id(list_id),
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
