"""Stan stałych produktów (Magazyn) jako encje number, tylko dla list wybranych w opcjach integracji."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import TasksConfigEntry
from .api import ApiError
from .const import CONF_PRODUCT_LISTS, MAX_STOCK
from .coordinator import OurMattersCoordinator
from .entity import OurMattersEntity
from .helpers import actor_for


def _unique_id(entry: TasksConfigEntry, product_id: str) -> str:
    return f"{entry.unique_id}_product_{product_id}"


async def async_setup_entry(hass: HomeAssistant, entry: TasksConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    coordinator = entry.runtime_data.coordinator
    known: set[str] | None = None

    @callback
    def sync_products() -> None:
        nonlocal known
        chosen = entry.options.get(CONF_PRODUCT_LISTS, [])
        current = {p["id"] for list_id in chosen for p in coordinator.data.products.get(list_id, [])}
        if current == known:
            return
        # Znikają encje produktów usuniętych i list odznaczonych w opcjach, także z czasu, gdy HA nie działał.
        keep = {_unique_id(entry, product_id) for product_id in current}
        ent_reg = er.async_get(hass)
        for ent in er.async_entries_for_config_entry(ent_reg, entry.entry_id):
            if ent.domain == "number" and ent.unique_id not in keep:
                ent_reg.async_remove(ent.entity_id)
        new = current - (known or set())
        known = current
        async_add_entities(OurMattersProductStock(coordinator, product_id) for product_id in new)

    sync_products()
    # Zmiana opcji też powiadamia słuchaczy koordynatora (_async_options_updated).
    entry.async_on_unload(coordinator.async_add_listener(sync_products))


class OurMattersProductStock(OurMattersEntity, NumberEntity):
    _attr_icon = "mdi:package-variant-closed"
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 0
    _attr_native_max_value = MAX_STOCK
    _attr_native_step = 1

    def __init__(self, coordinator: OurMattersCoordinator, product_id: str) -> None:
        super().__init__(coordinator)
        self.product_id = product_id
        self._attr_unique_id = _unique_id(coordinator.config_entry, product_id)

    @property
    def _product(self) -> dict | None:
        return self.coordinator.data.product(self.product_id)

    @property
    def available(self) -> bool:
        return super().available and self._product is not None

    @property
    def name(self) -> str | None:
        return self._product["name"] if self._product else None

    @property
    def native_value(self) -> int | None:
        return self._product["stock"] if self._product else None

    @property
    def extra_state_attributes(self) -> dict:
        list_id = (self._product or {}).get("list_id")
        lst = self.coordinator.data.lists.get(list_id or "", {})
        return {"product_id": self.product_id, "list_id": list_id, "list_name": lst.get("name")}

    async def async_set_native_value(self, value: float) -> None:
        try:
            await self.coordinator.api.change_stock(self.product_id, {"set": int(value)}, actor=await actor_for(self.hass, self._context))
        except ApiError as err:
            raise HomeAssistantError(f"OurMatters: {err.message}") from err
