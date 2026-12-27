"""Akcje ourmatters.* (pozycje list i stan Magazynu) dla automatyzacji i skryptów."""

from __future__ import annotations

try:
    import probatio as vol
except ImportError:  # pragma: no cover
    import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .api import ApiError
from .const import DOMAIN, MAX_STOCK, SERVICE_ADD_ITEM, SERVICE_ADJUST_STOCK, SERVICE_COMPLETE_ITEM, SERVICE_GET_PRODUCTS
from .helpers import actor_for, build_item_body, describe_product, find_list_by_entity, find_product, fold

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
        vol.Optional("save_as_product", default=False): cv.boolean,
    }
)

ADJUST_SCHEMA = vol.Schema(
    {
        vol.Required("entity_id"): cv.entity_id,
        vol.Required("product"): cv.string,
        vol.Optional("delta"): vol.All(vol.Coerce(int), vol.Range(min=-MAX_STOCK, max=MAX_STOCK)),
        vol.Optional("stock"): vol.All(vol.Coerce(int), vol.Range(min=0, max=MAX_STOCK)),
    }
)

PRODUCTS_SCHEMA = vol.Schema({vol.Required("entity_id"): cv.entity_id, vol.Optional("out_of_stock", default=False): cv.boolean})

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
                    if call.data["save_as_product"] and lst["type"] == "shopping" and not it.get("product_id"):
                        try:
                            it = await entry.runtime_data.api.update_item(
                                it["id"], {"save_product": True}, actor=await actor_for(hass, call.context)
                            )
                        except ApiError as err:
                            raise HomeAssistantError(f"OurMatters: {err.message}") from err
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

    def pantry(entity_id: str):
        entry, list_id = find_list_by_entity(hass, entity_id)
        state = entry.runtime_data.coordinator.data
        if state.lists[list_id]["type"] != "shopping":
            raise ServiceValidationError("Magazyn mają tylko listy zakupów")
        return entry, state, state.lists[list_id], state.products.get(list_id, [])

    async def adjust_stock(call: ServiceCall) -> ServiceResponse:
        entry, _, lst, products = pantry(call.data["entity_id"])
        if ("delta" in call.data) == ("stock" in call.data):
            raise ServiceValidationError("Podaj dokładnie jedno z pól: delta albo stock")
        product = find_product(products, call.data["product"])
        if product is None:
            raise ServiceValidationError(f"W Magazynie listy „{lst['name']}” nie ma produktu „{call.data['product']}”")
        change = {"delta": call.data["delta"]} if "delta" in call.data else {"set": call.data["stock"]}
        try:
            updated = await entry.runtime_data.api.change_stock(product["id"], change, actor=await actor_for(hass, call.context))
        except ApiError as err:
            raise HomeAssistantError(f"OurMatters: {err.message}") from err
        return {"product": updated}

    async def get_products(call: ServiceCall) -> ServiceResponse:
        _, state, lst, products = pantry(call.data["entity_id"])
        return {
            "list": lst["name"],
            "products": [
                {"id": p["id"], **describe_product(state, lst, p)} for p in products if not (call.data["out_of_stock"] and p["stock"])
            ],
        }

    hass.services.async_register(
        DOMAIN, SERVICE_ADJUST_STOCK, adjust_stock, schema=ADJUST_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(DOMAIN, SERVICE_GET_PRODUCTS, get_products, schema=PRODUCTS_SCHEMA, supports_response=SupportsResponse.ONLY)
    hass.services.async_register(DOMAIN, SERVICE_ADD_ITEM, add_item, schema=ADD_SCHEMA, supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(
        DOMAIN, SERVICE_COMPLETE_ITEM, complete_item, schema=COMPLETE_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
