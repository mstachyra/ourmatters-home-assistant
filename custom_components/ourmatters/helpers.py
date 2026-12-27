"""Wspólne funkcje: aktor zmian, konwersje dat, wybór wpisu konfiguracji."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import TYPE_CHECKING, Any

from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .const import DOMAIN

if TYPE_CHECKING:
    from . import TasksConfigEntry
    from .coordinator import SpaceState


async def actor_for(hass: HomeAssistant, context: Context | None) -> str:
    """Opis wykonawcy do ChangeLog: ha:user:<nazwa> albo ha:automation."""
    if context is not None and context.user_id:
        user = await hass.auth.async_get_user(context.user_id)
        if user is not None:
            return f"ha:user:{user.name or user.id}"
    return "ha:automation"


def parse_due(value: str | None) -> date | datetime | None:
    """Termin z API → data (gdy północ czasu lokalnego) albo datetime w strefie HA."""
    if not value:
        return None
    parsed = dt_util.parse_datetime(value)
    if parsed is None:
        return None
    local = dt_util.as_local(parsed)
    if local.time() == time(0, 0):
        return local.date()
    return local


def due_to_api(value: date | datetime | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=dt_util.get_default_time_zone())
        return dt_util.as_utc(value).isoformat()
    midnight = datetime.combine(value, time(0, 0), tzinfo=dt_util.get_default_time_zone())
    return dt_util.as_utc(midnight).isoformat()


def loaded_entries(hass: HomeAssistant) -> list[TasksConfigEntry]:
    return [e for e in hass.config_entries.async_loaded_entries(DOMAIN) if getattr(e, "runtime_data", None)]


def get_entry(hass: HomeAssistant, entry_id: str | None) -> TasksConfigEntry:
    entries = loaded_entries(hass)
    if entry_id:
        for e in entries:
            if e.entry_id == entry_id:
                return e
        raise ServiceValidationError(f"Nie znaleziono wpisu OurMatters {entry_id}")
    if not entries:
        raise ServiceValidationError("Integracja OurMatters nie jest skonfigurowana")
    return entries[0]


def find_list_by_entity(hass: HomeAssistant, entity_id: str) -> tuple[TasksConfigEntry, str]:
    """Encja todo.* → (wpis, list_id)."""
    from homeassistant.helpers import entity_registry as er

    ent = er.async_get(hass).async_get(entity_id)
    if ent is None or ent.platform != DOMAIN or ent.domain != "todo":
        raise ServiceValidationError(f"{entity_id} nie jest listą OurMatters")
    for e in loaded_entries(hass):
        prefix = f"{e.unique_id}_"
        if ent.config_entry_id == e.entry_id and ent.unique_id.startswith(prefix):
            return e, ent.unique_id[len(prefix):]
    raise ServiceValidationError(f"Lista {entity_id} nie jest teraz dostępna")


def fold(text: str) -> str:
    return " ".join(text.casefold().split())


def match_row(rows: list[dict], name: str, key: str = "name") -> dict | None:
    """Wiersz po nazwie: dokładnie (bez wielkości liter), a potem jedyny pasujący fragment."""
    needle = fold(name)
    if not needle:
        return None
    exact = [r for r in rows if fold(r.get(key) or "") == needle]
    if exact:
        return exact[0]
    part = [r for r in rows if needle in fold(r.get(key) or "")]
    return part[0] if len(part) == 1 else None


def find_member(state: SpaceState, name: str) -> dict | None:
    return match_row(state.members, name, "display_name") or match_row(state.members, name, "email")


PIECE_UNITS = {"", "szt", "sztuka", "sztuki", "sztuk", "opak", "opakowanie", "opakowania", "opakowań"}


def counts_pieces(item: dict) -> bool:
    """Czy ilość pozycji to sztuki (jak w api/app/stock.py). „500 g” i „1,5” to nie sztuki, a brak ilości to jedna."""
    quantity = item.get("quantity")
    unit = (item.get("unit") or "").strip().casefold().rstrip(".")
    return unit in PIECE_UNITS and (quantity is None or float(quantity).is_integer())


def find_product(products: list[dict], ref: str) -> dict | None:
    """Stały produkt po `id` albo pełnej nazwie."""
    return next((p for p in products if p["id"] == ref), None) or next((p for p in products if fold(p["name"]) == fold(ref)), None)


def describe_product(state: SpaceState, lst: dict, product: dict) -> dict[str, Any]:
    out: dict[str, Any] = {"name": product["name"], "stock": product["stock"]}
    if uses_categories(lst) and (cat := next((c for c in state.categories if c["id"] == product.get("category_id")), None)):
        out["category"] = cat["name"]
    out["on_list"] = any(i.get("product_id") == product["id"] and i["status"] == "open" for i in state.items.get(lst["id"], []))
    return out


def uses_categories(lst: dict) -> bool:
    """Lista zakupów z włączonymi kategoriami. Starszy serwer nie zwraca pola: wtedy są włączone."""
    return lst["type"] == "shopping" and lst.get("show_categories", True)


def build_item_body(state: SpaceState, lst: dict, data: dict[str, Any]) -> dict[str, Any]:
    """Treść POST/PATCH pozycji z pól akcji/narzędzia. Pola nie pasujące do typu listy są pomijane."""
    body: dict[str, Any] = {}
    for key in ("title", "notes", "ha_entity_id"):
        if data.get(key) is not None:
            body[key] = data[key]
    if lst["type"] == "shopping":
        for key in ("quantity", "unit"):
            if data.get(key) is not None:
                body[key] = data[key]
        if data.get("category") and uses_categories(lst):
            cat = match_row(state.categories, data["category"])
            if cat is None:
                raise ServiceValidationError(
                    f"Nieznana kategoria „{data['category']}”. Dostępne: {'; '.join(c['name'] for c in state.categories)}"
                )
            body["category_id"] = cat["id"]
        if data.get("save_as_product"):
            body["save_product"] = True
    else:
        if data.get("due") is not None:
            body["due_at"] = due_to_api(data["due"])
        if data.get("priority") is not None:
            body["priority"] = data["priority"]
        if data.get("assignee"):
            member = find_member(state, data["assignee"])
            if member is None:
                raise ServiceValidationError(
                    f"Nieznana osoba „{data['assignee']}”. Członkowie: {', '.join(m['display_name'] for m in state.members)}"
                )
            body["assignee_id"] = member["user_id"]
    return body
