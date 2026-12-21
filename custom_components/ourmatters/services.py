"""Akcje ourmatters.add_item i ourmatters.complete_item dla automatyzacji i skryptów."""

from __future__ import annotations

try:
    import probatio as vol
except ImportError:  # pragma: no cover
    import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .api import ApiError
from .const import DOMAIN, SERVICE_ADD_ITEM, SERVICE_COMPLETE_ITEM
from .helpers import actor_for, build_item_body, find_list_by_entity, fold

ADD_SCHEMA = vol.Schema(
    {
        vol.Required("entity_id"): cv.entity_id,
        vol.Required("title"): cv.string,
        vol.Optional("quantity"): vol.Coerce(float),
        vol.Optional("unit"): cv.string,
        vol.Optional("category"): cv.string,
        vol.Optional("notes"): cv.string,
        vol.Optional("due"): vol.Any(cv.datetime, cv.date),
        vol.Optional("priority"): vol.All(vol.Coerce(int), vol.Range(min=0, max=3)),
        vol.Optional("assignee"): cv.string,
        vol.Optional("ha_entity_id"): cv.entity_id,
        vol.Optional("skip_if_exists", default=False): cv.boolean,
    }
)

COMPLETE_SCHEMA = vol.Schema(
    {
        vol.Required("entity_id"): cv.entity_id,
        vol.Required("item"): cv.string,
        vol.Optional("done", default=True): cv.boolean,
    }
)


def async_setup_services(hass: HomeAssistant) -> None:
    async def add_item(call: ServiceCall) -> ServiceResponse:
        entry, list_id = find_list_by_entity(hass, call.data["entity_id"])
        coord = entry.runtime_data.coordinator
        lst = coord.data.lists[list_id]
        title = call.data["title"].strip()

        if call.data["skip_if_exists"]:
            for it in coord.data.items.get(list_id, []):
                if it["status"] == "open" and fold(it["title"]) == fold(title):
                    return {"item": it, "created": False}

        body = build_item_body(coord.data, lst, {**call.data, "title": title})
        try:
            item = await entry.runtime_data.api.create_item(list_id, body, actor=await actor_for(hass, call.context))
        except ApiError as err:
            raise HomeAssistantError(f"OurMatters: {err.message}") from err
        return {"item": item, "created": True}

    async def complete_item(call: ServiceCall) -> ServiceResponse:
        entry, list_id = find_list_by_entity(hass, call.data["entity_id"])
        items = entry.runtime_data.coordinator.data.items.get(list_id, [])
        ref = call.data["item"]
        done = call.data["done"]
        item = next((i for i in items if i["id"] == ref), None)
        if item is None:
            # Po tytule: najpierw pozycje w stanie, który zmieniamy.
            wanted = "open" if done else "done"
            candidates = [i for i in items if fold(i["title"]) == fold(ref)]
            item = next((i for i in candidates if i["status"] == wanted), candidates[0] if candidates else None)
        if item is None:
            raise ServiceValidationError(f"Nie znaleziono pozycji „{ref}” na liście")
        try:
            updated = await entry.runtime_data.api.update_item(
                item["id"], {"status": "done" if done else "open"}, actor=await actor_for(hass, call.context)
            )
        except ApiError as err:
            raise HomeAssistantError(f"OurMatters: {err.message}") from err
        return {"item": updated}

    hass.services.async_register(DOMAIN, SERVICE_ADD_ITEM, add_item, schema=ADD_SCHEMA, supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(
        DOMAIN, SERVICE_COMPLETE_ITEM, complete_item, schema=COMPLETE_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
