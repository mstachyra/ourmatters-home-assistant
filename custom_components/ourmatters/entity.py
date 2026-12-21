"""Wspólna baza encji OurMatters."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_SPACE_NAME, CONF_URL, DOMAIN, NAME
from .coordinator import OurMattersCoordinator


class OurMattersEntity(CoordinatorEntity[OurMattersCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: OurMattersCoordinator) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id or entry.entry_id)},
            name=f"{NAME} {entry.data[CONF_SPACE_NAME]}",
            manufacturer=NAME,
            model="Przestrzeń",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=entry.data[CONF_URL],
        )
