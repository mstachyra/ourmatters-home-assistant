"""Integracja OurMatters: wspólne listy zadań i zakupów w Home Assistant."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_entry_oauth2_flow, config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from . import llm_api, oauth, services, websocket
from .api import OurMattersApi
from .const import CONF_URL, DOMAIN
from .coordinator import OurMattersCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.TODO, Platform.SENSOR, Platform.NUMBER]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

CARD_URL = "/ourmatters_static/ourmatters-card.js"
CARD_FILE = Path(__file__).parent / "frontend" / "ourmatters-card.js"


@dataclass
class TasksRuntime:
    api: OurMattersApi
    coordinator: OurMattersCoordinator
    session: config_entry_oauth2_flow.OAuth2Session


type TasksConfigEntry = ConfigEntry[TasksRuntime]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Elementy wspólne dla wszystkich wpisów: akcje, komendy WebSocket i karta dashboardu."""
    services.async_setup_services(hass)
    websocket.async_setup_commands(hass)
    if CARD_FILE.exists():
        await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(CARD_FILE), True)])
        version = int(CARD_FILE.stat().st_mtime)
        add_extra_js_url(hass, f"{CARD_URL}?v={version}")
    return True


async def async_setup_entry(hass: HomeAssistant, entry: TasksConfigEntry) -> bool:
    oauth.async_register(hass, entry.data[CONF_URL])
    try:
        implementation = await config_entry_oauth2_flow.async_get_config_entry_implementation(hass, entry)
    except config_entry_oauth2_flow.ImplementationUnavailableError as err:
        raise ConfigEntryNotReady("Implementacja OAuth jest niedostępna") from err
    session = config_entry_oauth2_flow.OAuth2Session(hass, entry, implementation)

    async def token() -> str:
        await session.async_ensure_token_valid()
        return session.token["access_token"]

    api = OurMattersApi(async_get_clientsession(hass), entry.data[CONF_URL], token)
    coordinator = OurMattersCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = TasksRuntime(api=api, coordinator=coordinator, session=session)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    coordinator.start_listener()
    # Narzędzia dla agentów konwersacji Assist (faza 3).
    entry.async_on_unload(llm_api.async_register(hass, entry))
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: TasksConfigEntry) -> None:
    """Uprawnienia czyta się przy każdej komendzie, a encje produktów dopasowuje słuchacz koordynatora."""
    entry.runtime_data.coordinator.async_update_listeners()


async def async_unload_entry(hass: HomeAssistant, entry: TasksConfigEntry) -> bool:
    await entry.runtime_data.coordinator.stop_listener()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
