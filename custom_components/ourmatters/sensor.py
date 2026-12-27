"""Sensory przestrzeni: otwarte zadania, zadania po terminie, pozycje do kupienia, produkty bez zapasu."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import TasksConfigEntry
from .coordinator import OurMattersCoordinator, SpaceState
from .entity import OurMattersEntity


def _open(state: SpaceState, list_type: str) -> list[tuple[dict, dict]]:
    return [
        (lst, item)
        for lst in state.lists.values()
        if lst["type"] == list_type
        for item in state.items.get(lst["id"], [])
        if item["status"] == "open"
    ]


def _overdue(state: SpaceState) -> list[tuple[dict, dict]]:
    now = dt_util.utcnow()
    out = []
    for lst, item in _open(state, "todo"):
        due = dt_util.parse_datetime(item["due_at"]) if item.get("due_at") else None
        if due is None:
            continue
        local = dt_util.as_local(due)
        # Termin bez godziny (północ) obowiązuje do końca dnia.
        if local.hour == 0 and local.minute == 0:
            due = dt_util.as_utc(local.replace(hour=23, minute=59, second=59))
        if due < now:
            out.append((lst, item))
    return out


def _missing(state: SpaceState) -> list[tuple[dict, dict]]:
    return [(lst, p) for lst in state.lists.values() for p in state.products.get(lst["id"], []) if p["stock"] == 0]


@dataclass(frozen=True, kw_only=True)
class TasksSensorDescription(SensorEntityDescription):
    select: Callable[[SpaceState], list[tuple[dict, dict]]]
    label: str = "title"


SENSORS = (
    TasksSensorDescription(key="open_tasks", translation_key="open_tasks", icon="mdi:clipboard-list-outline", select=lambda s: _open(s, "todo")),
    TasksSensorDescription(key="overdue_tasks", translation_key="overdue_tasks", icon="mdi:clipboard-alert-outline", select=_overdue),
    TasksSensorDescription(key="to_buy", translation_key="to_buy", icon="mdi:cart-outline", select=lambda s: _open(s, "shopping")),
    TasksSensorDescription(
        key="missing_products", translation_key="missing_products", icon="mdi:package-variant", select=_missing, label="name"
    ),
)


async def async_setup_entry(hass: HomeAssistant, entry: TasksConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    coordinator = entry.runtime_data.coordinator
    async_add_entities(TasksSensor(coordinator, d) for d in SENSORS)


class TasksSensor(OurMattersEntity, SensorEntity):
    entity_description: TasksSensorDescription
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = None

    def __init__(self, coordinator: OurMattersCoordinator, description: TasksSensorDescription) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.config_entry.unique_id}_{description.key}"

    @property
    def native_value(self) -> int:
        return len(self.entity_description.select(self.coordinator.data))

    @property
    def extra_state_attributes(self) -> dict:
        rows = self.entity_description.select(self.coordinator.data)
        per_list: dict[str, int] = {}
        for lst, _ in rows:
            per_list[lst["name"]] = per_list.get(lst["name"], 0) + 1
        return {"lists": per_list, "items": [item[self.entity_description.label] for _, item in rows[:20]]}
