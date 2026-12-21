"""Stałe integracji OurMatters."""

from typing import Final

DOMAIN: Final = "ourmatters"
NAME: Final = "OurMatters"

CONF_URL: Final = "url"
CONF_SPACE_ID: Final = "space_id"
CONF_SPACE_NAME: Final = "space_name"
CONF_USER_ID: Final = "user_id"
CONF_VERIFY_SSL: Final = "verify_ssl"
# Opcja: użytkownicy HA bez uprawnień administratora mogą tylko oglądać listy na karcie.
CONF_ADMIN_ONLY_WRITE: Final = "admin_only_write"

OAUTH_CLIENT_ID: Final = "ourmatters-home-assistant"
OAUTH_SCOPES: Final = ["tasks:read", "tasks:write", "events:read", "offline_access"]

ACTOR_HEADER: Final = "X-OurMatters-Actor"

# Zdarzenia HA wyzwalające automatyzacje.
EVENT_ITEM_ADDED: Final = "ourmatters_item_added"
EVENT_ITEM_COMPLETED: Final = "ourmatters_item_completed"
EVENT_ITEM_UPDATED: Final = "ourmatters_item_updated"
EVENT_ITEM_REMOVED: Final = "ourmatters_item_removed"

# Sygnał dispatchera: zmiana zbioru list w przestrzeni (dodanie/usunięcie encji todo).
SIGNAL_LISTS_CHANGED: Final = "ourmatters_lists_changed_{}"

SERVICE_ADD_ITEM: Final = "add_item"
SERVICE_COMPLETE_ITEM: Final = "complete_item"

FALLBACK_REFRESH_MINUTES: Final = 10
