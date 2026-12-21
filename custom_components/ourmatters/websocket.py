"""Komendy WebSocket HA dla karty custom:ourmatters-card.

Karta nie łączy się z API OurMatters: czyta stan z koordynatora, a zapisy idą przez integrację
z tokenem OAuth wpisu i nazwą użytkownika HA jako aktorem (ha:user:<nazwa>).
"""

from __future__ import annotations

import re
from typing import Any

try:
    import probatio as vol
except ImportError:  # pragma: no cover
    import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .api import ApiError
from .const import CONF_ADMIN_ONLY_WRITE, CONF_SPACE_NAME, DOMAIN
from .helpers import get_entry, loaded_entries

ITEM_FIELDS = {
    vol.Optional("title"): str,
    vol.Optional("notes"): vol.Any(str, None),
    vol.Optional("status"): vol.In(["open", "done"]),
    vol.Optional("quantity"): vol.Any(vol.Coerce(float), None),
    vol.Optional("unit"): vol.Any(str, None),
    vol.Optional("category_id"): vol.Any(str, None),
    vol.Optional("store_id"): vol.Any(str, None),
    vol.Optional("due_at"): vol.Any(str, None),
    vol.Optional("priority"): vol.Any(vol.All(vol.Coerce(int), vol.Range(min=0, max=3)), None),
    vol.Optional("assignee_id"): vol.Any(str, None),
    vol.Optional("recurrence"): vol.Any(str, None),
    vol.Optional("reminder_at"): vol.Any(str, None),
    vol.Optional("ha_entity_id"): vol.Any(str, None),
    vol.Optional("list_id"): str,
}


# Ikona listy w formacie HA ("mdi:cart-outline"); pusta wartość albo None przywraca domyślną.
ICON = vol.Any(None, "", vol.All(str, vol.Length(max=50), vol.Match(re.compile(r"^mdi:[a-z0-9]+(-[a-z0-9]+)*$"))))


def async_setup_commands(hass: HomeAssistant) -> None:
    for handler in (
        ws_entries,
        ws_lists,
        ws_items,
        ws_item_create,
        ws_item_update,
        ws_item_delete,
        ws_list_create,
        ws_list_update,
        ws_subscribe,
    ):
        websocket_api.async_register_command(hass, handler)


def _entity_ids(hass: HomeAssistant, entry) -> dict[str, str]:
    ent_reg = er.async_get(hass)
    prefix = f"{entry.unique_id}_"
    return {
        e.unique_id[len(prefix):]: e.entity_id
        for e in er.async_entries_for_config_entry(ent_reg, entry.entry_id)
        if e.domain == "todo" and e.unique_id.startswith(prefix)
    }


def _can_write(connection: websocket_api.ActiveConnection, entry) -> bool:
    return connection.user.is_admin or not entry.options.get(CONF_ADMIN_ONLY_WRITE, False)


def _actor(connection: websocket_api.ActiveConnection) -> str:
    return f"ha:user:{connection.user.name or connection.user.id}"


def _resolve(hass: HomeAssistant, connection, msg) -> Any:
    try:
        return get_entry(hass, msg.get("entry_id"))
    except Exception as err:  # noqa: BLE001
        connection.send_error(msg["id"], "not_found", str(err))
        return None


@websocket_api.websocket_command({vol.Required("type"): "ourmatters/entries"})
@callback
def ws_entries(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    connection.send_result(
        msg["id"],
        [
            {"entry_id": e.entry_id, "title": e.title, "space_id": e.runtime_data.coordinator.space_id,
             "space_name": e.data[CONF_SPACE_NAME], "can_write": _can_write(connection, e)}
            for e in loaded_entries(hass)
        ],
    )


@websocket_api.websocket_command({vol.Required("type"): "ourmatters/lists", vol.Optional("entry_id"): str})
@callback
def ws_lists(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    if (entry := _resolve(hass, connection, msg)) is None:
        return
    data = entry.runtime_data.coordinator.data
    ids = _entity_ids(hass, entry)
    lists = sorted(data.lists.values(), key=lambda lst: (lst["position"], lst["created_at"]))
    connection.send_result(
        msg["id"],
        {
            "entry_id": entry.entry_id,
            "space_name": entry.data[CONF_SPACE_NAME],
            "can_write": _can_write(connection, entry),
            "lists": [{**lst, "open_count": data.open_count(lst["id"]), "entity_id": ids.get(lst["id"])} for lst in lists],
        },
    )


@websocket_api.websocket_command({vol.Required("type"): "ourmatters/items", vol.Optional("entry_id"): str, vol.Required("list_id"): str})
@callback
def ws_items(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    if (entry := _resolve(hass, connection, msg)) is None:
        return
    data = entry.runtime_data.coordinator.data
    lst = data.lists.get(msg["list_id"])
    if lst is None:
        connection.send_error(msg["id"], "not_found", "Nie znaleziono listy")
        return
    connection.send_result(
        msg["id"],
        {
            "list": {**lst, "open_count": data.open_count(lst["id"])},
            "items": data.items.get(lst["id"], []),
            "categories": data.categories,
            "stores": data.stores,
            "members": data.members,
            "can_write": _can_write(connection, entry),
        },
    )


async def _write(hass: HomeAssistant, connection, msg, action) -> None:
    if (entry := _resolve(hass, connection, msg)) is None:
        return
    if not _can_write(connection, entry):
        connection.send_error(msg["id"], "unauthorized", "Edycja list jest dostępna tylko dla administratorów")
        return
    try:
        result = await action(entry.runtime_data.api, _actor(connection))
    except ApiError as err:
        connection.send_error(msg["id"], "conflict" if err.status == 409 else "api_error", err.message)
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {vol.Required("type"): "ourmatters/item/create", vol.Optional("entry_id"): str, vol.Required("list_id"): str, vol.Required("item"): ITEM_FIELDS}
)
@websocket_api.async_response
async def ws_item_create(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    await _write(hass, connection, msg, lambda api, actor: api.create_item(msg["list_id"], msg["item"], actor=actor))


@websocket_api.websocket_command(
    {vol.Required("type"): "ourmatters/item/update", vol.Optional("entry_id"): str, vol.Required("item_id"): str, vol.Required("item"): ITEM_FIELDS}
)
@websocket_api.async_response
async def ws_item_update(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    await _write(hass, connection, msg, lambda api, actor: api.update_item(msg["item_id"], msg["item"], actor=actor))


@websocket_api.websocket_command({vol.Required("type"): "ourmatters/item/delete", vol.Optional("entry_id"): str, vol.Required("item_id"): str})
@websocket_api.async_response
async def ws_item_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    async def action(api, actor):
        await api.delete_item(msg["item_id"], actor=actor)
        return {"deleted": msg["item_id"]}

    await _write(hass, connection, msg, action)


@websocket_api.websocket_command(
    {vol.Required("type"): "ourmatters/list/create", vol.Optional("entry_id"): str, vol.Required("name"): str,
     vol.Required("list_type"): vol.In(["todo", "shopping"]), vol.Optional("icon"): ICON,
     vol.Optional("show_categories"): bool}
)
@websocket_api.async_response
async def ws_list_create(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    async def action(api, actor):
        entry = get_entry(hass, msg.get("entry_id"))
        data = {"name": msg["name"], "type": msg["list_type"]}
        if msg.get("icon"):
            data["icon"] = msg["icon"]
        if "show_categories" in msg:
            data["show_categories"] = msg["show_categories"]
        return await api.create_list(entry.runtime_data.coordinator.space_id, data, actor=actor)

    await _write(hass, connection, msg, action)


@websocket_api.websocket_command(
    {vol.Required("type"): "ourmatters/list/update", vol.Optional("entry_id"): str, vol.Required("list_id"): str,
     vol.Optional("name"): vol.All(str, vol.Length(min=1, max=100)), vol.Optional("icon"): ICON,
     vol.Optional("show_categories"): bool}
)
@websocket_api.async_response
async def ws_list_update(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Zmiana nazwy, ikony lub widoczności kategorii listy (na razie tylko te pola są edytowalne z karty)."""
    async def action(api, actor):
        entry = get_entry(hass, msg.get("entry_id"))
        if msg["list_id"] not in entry.runtime_data.coordinator.data.lists:
            raise ApiError(404, "Nie znaleziono listy")
        data = {k: msg[k] for k in ("name", "icon", "show_categories") if k in msg}
        if "icon" in data and not data["icon"]:
            data["icon"] = None
        return await api.update_list(msg["list_id"], data, actor=actor)

    await _write(hass, connection, msg, action)


@websocket_api.websocket_command({vol.Required("type"): "ourmatters/subscribe", vol.Optional("entry_id"): str})
@callback
def ws_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Przekazuje karcie zdarzenia OurMatters (pozycje, listy, kategorie) z kanału API."""
    if (entry := _resolve(hass, connection, msg)) is None:
        return

    @callback
    def forward(ev: dict) -> None:
        connection.send_message(websocket_api.event_message(msg["id"], {k: ev.get(k) for k in ("entity", "op", "id", "version", "data", "actor")}))

    connection.subscriptions[msg["id"]] = entry.runtime_data.coordinator.async_add_raw_listener(forward)
    connection.send_result(msg["id"])


__all__ = ["DOMAIN", "async_setup_commands"]
