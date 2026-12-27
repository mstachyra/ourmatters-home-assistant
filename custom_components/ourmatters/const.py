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

# Opcja: listy zakupów, których stałe produkty są encjami number.
CONF_PRODUCT_LISTS: Final = "product_lists"

OAUTH_CLIENT_ID: Final = "ourmatters-home-assistant"
OAUTH_SCOPES: Final = ["tasks:read", "tasks:write", "events:read", "offline_access"]

ACTOR_HEADER: Final = "X-OurMatters-Actor"

# Zdarzenia HA wyzwalające automatyzacje.
EVENT_ITEM_ADDED: Final = "ourmatters_item_added"
EVENT_ITEM_COMPLETED: Final = "ourmatters_item_completed"
EVENT_ITEM_UPDATED: Final = "ourmatters_item_updated"
EVENT_ITEM_REMOVED: Final = "ourmatters_item_removed"
EVENT_PRODUCT_STOCK_CHANGED: Final = "ourmatters_product_stock_changed"
EVENT_PRODUCT_OUT_OF_STOCK: Final = "ourmatters_product_out_of_stock"

# Sygnał dispatchera: zmiana zbioru list w przestrzeni (dodanie/usunięcie encji todo).
SIGNAL_LISTS_CHANGED: Final = "ourmatters_lists_changed_{}"

SERVICE_ADD_ITEM: Final = "add_item"
SERVICE_COMPLETE_ITEM: Final = "complete_item"
SERVICE_ADJUST_STOCK: Final = "adjust_stock"
SERVICE_GET_PRODUCTS: Final = "get_products"

# Granica stanu produktu w API.
MAX_STOCK: Final = 1_000_000

FALLBACK_REFRESH_MINUTES: Final = 10
