"""Narzędzia OurMatters dla agentów konwersacji (Assist z LLM).

Każdy wpis integracji (przestrzeń) rejestruje własne API LLM „OurMatters <przestrzeń>”.
Użytkownik włącza je w ustawieniach agenta konwersacji (np. Anthropic, OpenAI, Ollama)
obok „Assist”. Narzędzia czytają stan z koordynatora i zapisują przez API OurMatters
tym samym tokenem OAuth co reszta integracji.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime
import logging
from typing import TYPE_CHECKING, Any

try:
    import probatio as vol
except ImportError:  # pragma: no cover
    import voluptuous as vol

from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import llm
from homeassistant.util import dt as dt_util
from homeassistant.util.json import JsonObjectType

from .api import ApiError
from .const import DOMAIN, MAX_STOCK
from .helpers import build_item_body, describe_product, fold, match_row, parse_due, uses_categories

if TYPE_CHECKING:
    from . import TasksConfigEntry
    from .coordinator import SpaceState

_LOGGER = logging.getLogger(__name__)

MAX_ITEMS = 50
WEEKDAYS = ("poniedziałek", "wtorek", "środa", "czwartek", "piątek", "sobota", "niedziela")

API_PROMPT = """You can manage the household's shared lists in OurMatters (space "{space}").
Shopping lists hold products (with quantity, unit, store category). To-do lists hold tasks (with due date, priority, assignee).
Today is {today} ({weekday}); current local time {time}. Resolve relative dates ("tomorrow", "on Friday") yourself to ISO dates.

Shopping lists can have standing products: things the household buys regularly, with the number of pieces at home (stock). An item with the same name is linked to the product, and completing the item adds its pieces to the stock.

Lists: {lists}
Shopping categories (aisle order, separated by semicolons): {categories}
Space members: {members}

Rules:
- Pick the list from what the user said; if they say "add milk" without a list, use the shopping list (if there is exactly one), for chores use the to-do list.
- Add several products in ONE call to ourmatters_add_items. Put each product's base name (nominative, e.g. "jogurt", not "jogurty"/"jogurtów") in title and the amount in quantity/unit.
- Set category for shopping items when one of the categories above clearly fits; otherwise leave it empty.
- Lists marked "no categories" do not use categories: leave category empty there.
- Something was bought: use ourmatters_complete_items, never ourmatters_adjust_stock (the stock would grow twice). Use ourmatters_adjust_stock only for things used up ("zużyłem", "skończyło się": stock 0) or counted at home ("zostały trzy").
- Set save_as_product only when the user says it is a standing product ("zawsze to kupujemy", "dodaj do magazynu"). Recipe ingredients and one-off purchases are ordinary items.
- Answer how much there is at home or what has run out with ourmatters_get_products, not ourmatters_get_items.
- Before completing or removing items whose exact title you do not know, call ourmatters_get_items.
- Answer briefly, in the user's language, suitable for being read aloud. Do not read out IDs."""


class ToolError(Exception):
    """Błąd do przekazania modelowi (może poprawić wywołanie)."""


def _actor(hass: HomeAssistant, context: Context | None) -> Callable[[], Any]:
    async def get() -> str:
        if context is not None and context.user_id:
            user = await hass.auth.async_get_user(context.user_id)
            if user is not None:
                return f"ha:user:{user.name or user.id}|ha:assist"
        return "ha:assist"

    return get


def _find_list(state: SpaceState, name: str | None, list_type: str | None = None) -> dict:
    lists = [lst for lst in state.lists.values() if list_type is None or lst["type"] == list_type]
    if name:
        found = state.lists.get(name) or match_row(lists, name)
        if found is None:
            # Dopuszczamy brak polskich końcówek: „zakupów” → „zakupy”.
            stem = fold(name)[:-2] if len(name) > 4 else fold(name)
            candidates = [lst for lst in lists if fold(lst["name"]).startswith(stem)]
            found = candidates[0] if len(candidates) == 1 else None
        if found is None:
            raise ToolError(f"No list named '{name}'. Available lists: {', '.join(l['name'] for l in state.lists.values())}")
        return found
    if len(lists) == 1:
        return lists[0]
    raise ToolError(f"Specify the list. Available lists: {', '.join(l['name'] for l in state.lists.values())}")


def _parse_due(value: str | None) -> date | datetime | None:
    if not value:
        return None
    if parsed := dt_util.parse_datetime(value):
        return parsed
    if parsed_date := dt_util.parse_date(value):
        return parsed_date
    raise ToolError(f"Invalid due date '{value}'. Use ISO format YYYY-MM-DD or YYYY-MM-DDTHH:MM.")


def _describe_item(state: SpaceState, lst: dict, item: dict) -> dict[str, Any]:
    out: dict[str, Any] = {"title": item["title"], "done": item["status"] == "done"}
    if item.get("notes"):
        out["notes"] = item["notes"]
    if lst["type"] == "shopping":
        if item.get("quantity") is not None:
            qty = item["quantity"]
            out["quantity"] = int(qty) if float(qty).is_integer() else qty
        if item.get("unit"):
            out["unit"] = item["unit"]
        if item.get("category_id") and uses_categories(lst):
            cat = next((c for c in state.categories if c["id"] == item["category_id"]), None)
            if cat:
                out["category"] = cat["name"]
        product = state.product(item["product_id"]) if item.get("product_id") else None
        if product:
            out["stock"] = product["stock"]
    else:
        due = parse_due(item.get("due_at"))
        if due is not None:
            out["due"] = due.isoformat()
            today = dt_util.now().date()
            due_day = due if not isinstance(due, datetime) else due.date()
            if item["status"] == "open" and due_day < today:
                out["overdue"] = True
        if item.get("priority"):
            out["priority"] = item["priority"]
        if item.get("assignee_id"):
            member = next((m for m in state.members if m["user_id"] == item["assignee_id"]), None)
            if member:
                out["assignee"] = member["display_name"]
    return out


def _match_inflected(rows: list[dict], name: str, key: str) -> dict | None:
    """Odmiana: „mleka” ma pasować do „Mleko”, a „tabletek do zmywarki” do „Tabletki do zmywarki”.

    Najpierw słowo po słowie, każde bez dwóch ostatnich liter, więc „Mleko owsiane” nie przeszkadza „Mleku”.
    Potem początek nazwy: „jogurtów” znajdzie „Jogurt naturalny”, jeśli to jedyny jogurt.
    """
    wanted = fold(name).split()

    def same_words(row: dict) -> bool:
        words = fold(row[key]).split()
        return len(words) == len(wanted) and all(
            a == b or (len(a) > 4 and b.startswith(a[:-2])) for a, b in zip(wanted, words, strict=True)
        )

    candidates = [r for r in rows if same_words(r)]
    if not candidates and len(fold(name)) > 4:
        candidates = [r for r in rows if fold(r[key]).startswith(fold(name)[:-2])]
    return candidates[0] if len({fold(r[key]) for r in candidates}) == 1 else None


def _find_items(items: list[dict], titles: list[str], wanted_status: str) -> tuple[list[dict], list[str]]:
    """Pozycje po tytułach. Preferuje pozycje w stanie, który zmieniamy. Zwraca (znalezione, nieznalezione)."""
    found: list[dict] = []
    missing: list[str] = []
    used: set[str] = set()
    for title in titles:
        pool = [i for i in items if i["id"] not in used]
        preferred = [i for i in pool if i["status"] == wanted_status]
        match = match_row(preferred, title, "title") or match_row(pool, title, "title") or _match_inflected(preferred, title, "title")
        if match is None:
            missing.append(title)
        else:
            used.add(match["id"])
            found.append(match)
    return found, missing


class _OurMattersTool(llm.Tool):
    integration = DOMAIN

    def __init__(self, entry: TasksConfigEntry) -> None:
        self.entry = entry

    @property
    def state(self) -> SpaceState:
        return self.entry.runtime_data.coordinator.data

    async def async_call(self, hass: HomeAssistant, tool_input: llm.ToolInput, llm_context: llm.LLMContext) -> llm.ToolResult:
        try:
            data = await self._run(hass, tool_input.tool_args, llm_context)
        except ToolError as err:
            return llm.ToolResult(data={"error": str(err)}, error=True)
        except HomeAssistantError as err:
            return llm.ToolResult(data={"error": str(err)}, error=True)
        except ApiError as err:
            _LOGGER.warning("Narzędzie %s: błąd API OurMatters: %s", self.name, err)
            return llm.ToolResult(data={"error": f"OurMatters server error: {err.message}"}, error=True)
        return llm.ToolResult(data=data)

    async def _run(self, hass: HomeAssistant, args: dict[str, Any], llm_context: llm.LLMContext) -> JsonObjectType:
        raise NotImplementedError


class GetListsTool(_OurMattersTool):
    name = "ourmatters_get_lists"
    title = "Listy OurMatters"
    description = "Get all OurMatters lists of the household with their type (shopping or todo) and number of open items."
    annotations = llm.ToolAnnotations(read_only=True, destructive=False, idempotent=True, open_world=False)

    async def _run(self, hass, args, llm_context):
        state = self.state
        return {
            "lists": [
                {
                    "name": lst["name"],
                    "type": lst["type"],
                    "open_items": state.open_count(lst["id"]),
                    **({"categories": False} if lst["type"] == "shopping" and not uses_categories(lst) else {}),
                }
                for lst in sorted(state.lists.values(), key=lambda l: l.get("position", 0))
            ]
        }


class GetItemsTool(_OurMattersTool):
    name = "ourmatters_get_items"
    title = "Pozycje listy OurMatters"
    description = (
        "Get items of one OurMatters list. By default only open (not bought / not done) items. "
        "Use it to answer what is on a list, what is overdue, or to find exact titles before completing items."
    )
    parameters = vol.Schema(
        {
            vol.Required("list", description="List name, e.g. 'Zakupy'"): str,
            vol.Optional("include_done", description="Also return bought/done items"): bool,
        }
    )
    annotations = llm.ToolAnnotations(read_only=True, destructive=False, idempotent=True, open_world=False)

    async def _run(self, hass, args, llm_context):
        state = self.state
        lst = _find_list(state, args.get("list"))
        items = state.items.get(lst["id"], [])
        if not args.get("include_done"):
            items = [i for i in items if i["status"] == "open"]
        if lst["type"] == "shopping":
            order = {c["id"]: n for n, c in enumerate(state.categories)} if uses_categories(lst) else {}
            items = sorted(items, key=lambda i: (i["status"] == "done", order.get(i.get("category_id"), len(order))))
        result: dict[str, Any] = {
            "list": lst["name"],
            "type": lst["type"],
            "items": [_describe_item(state, lst, i) for i in items[:MAX_ITEMS]],
        }
        if len(items) > MAX_ITEMS:
            result["more_items"] = len(items) - MAX_ITEMS
        return result


ITEM_SCHEMA = {
    vol.Required("title", description="Product or task name; for products the base form, e.g. 'jogurt'"): str,
    vol.Optional("quantity", description="Shopping only: amount"): vol.Coerce(float),
    vol.Optional("unit", description="Shopping only: unit, e.g. 'szt', 'kg', 'l', 'opak'"): str,
    vol.Optional("category", description="Shopping only: one of the space's categories"): str,
    vol.Optional("due", description="To-do only: ISO date YYYY-MM-DD or datetime YYYY-MM-DDTHH:MM"): str,
    vol.Optional("priority", description="To-do only: 0 none, 1 low, 2 medium, 3 high"): vol.All(
        vol.Coerce(int), vol.Range(min=0, max=3)
    ),
    vol.Optional("assignee", description="To-do only: name of a space member"): str,
    vol.Optional("notes", description="Extra note"): str,
    vol.Optional(
        "save_as_product", description="Shopping only: also keep it as a standing product with stock. Only when the user asks for that"
    ): bool,
}


class AddItemsTool(_OurMattersTool):
    name = "ourmatters_add_items"
    title = "Dodaj do listy OurMatters"
    description = (
        "Add one or more items to an OurMatters list (shopping or to-do). "
        "An item that is already open on the list is not duplicated; if a new quantity is given it is updated instead."
    )
    parameters = vol.Schema(
        {
            vol.Required("list", description="List name, e.g. 'Zakupy'"): str,
            vol.Required("items"): [ITEM_SCHEMA],
        }
    )
    annotations = llm.ToolAnnotations(read_only=False, destructive=False, idempotent=False, open_world=False)

    async def _run(self, hass, args, llm_context):
        state = self.state
        lst = _find_list(state, args.get("list"))
        api = self.entry.runtime_data.api
        actor = await _actor(hass, llm_context.context)()
        open_items = [i for i in state.items.get(lst["id"], []) if i["status"] == "open"]
        added: list[str] = []
        updated: list[str] = []
        already: list[str] = []
        saved: list[str] = []
        errors: list[str] = []
        for raw in args.get("items") or []:
            spec = {**raw, "title": str(raw.get("title", "")).strip()}
            if not spec["title"]:
                continue
            try:
                if "due" in spec:
                    spec["due"] = _parse_due(spec["due"])
                body = build_item_body(state, lst, spec)
            except (ToolError, HomeAssistantError) as err:
                errors.append(f"{spec['title']}: {err}")
                continue
            existing = next((i for i in open_items if fold(i["title"]) == fold(spec["title"])), None)
            if existing is not None:
                if existing.get("product_id"):
                    # Kategoria połączonej pozycji pochodzi z produktu.
                    body.pop("save_product", None)
                    body.pop("category_id", None)
                changes = {k: v for k, v in body.items() if k != "title" and existing.get(k) != v}
                if changes:
                    await api.update_item(existing["id"], changes, actor=actor)
                    updated.append(spec["title"])
                    if changes.get("save_product"):
                        saved.append(existing["title"])
                else:
                    already.append(existing["title"])
                continue
            item = await api.create_item(lst["id"], body, actor=actor)
            open_items.append(item)
            added.append(item["title"])
            if body.get("save_product"):
                saved.append(item["title"])
        result: dict[str, Any] = {"list": lst["name"], "added": added}
        if updated:
            result["updated_existing"] = updated
        if already:
            result["already_on_list"] = already
        if saved:
            result["saved_as_products"] = saved
        if errors:
            result["errors"] = errors
        return result


class CompleteItemsTool(_OurMattersTool):
    name = "ourmatters_complete_items"
    title = "Odhacz na liście OurMatters"
    description = (
        "Mark items on an OurMatters list as bought/done (or, with done=false, back to open). "
        "Titles are matched case-insensitively; call ourmatters_get_items first if unsure of exact titles."
    )
    parameters = vol.Schema(
        {
            vol.Required("list", description="List name"): str,
            vol.Required("items", description="Item titles"): [str],
            vol.Optional("done", description="false reopens the items; default true"): bool,
        }
    )
    annotations = llm.ToolAnnotations(read_only=False, destructive=False, idempotent=True, open_world=False)

    async def _run(self, hass, args, llm_context):
        state = self.state
        lst = _find_list(state, args.get("list"))
        done = args.get("done", True)
        found, missing = _find_items(state.items.get(lst["id"], []), args.get("items") or [], "open" if done else "done")
        actor = await _actor(hass, llm_context.context)()
        status = "done" if done else "open"
        changed: list[str] = []
        for item in found:
            if item["status"] != status:
                await self.entry.runtime_data.api.update_item(item["id"], {"status": status}, actor=actor)
            changed.append(item["title"])
        result: dict[str, Any] = {"list": lst["name"], "done" if done else "reopened": changed}
        if missing:
            result["not_found"] = missing
            result["open_items"] = [i["title"] for i in state.items.get(lst["id"], []) if i["status"] == "open"][:MAX_ITEMS]
        return result


class RemoveItemsTool(_OurMattersTool):
    name = "ourmatters_remove_items"
    title = "Usuń z listy OurMatters"
    description = (
        "Permanently delete items from an OurMatters list. Use only when the user explicitly asks to delete/remove items, "
        "not when they bought or finished something (use ourmatters_complete_items for that)."
    )
    parameters = vol.Schema(
        {
            vol.Required("list", description="List name"): str,
            vol.Required("items", description="Item titles"): [str],
        }
    )
    annotations = llm.ToolAnnotations(read_only=False, destructive=True, idempotent=True, open_world=False)

    async def _run(self, hass, args, llm_context):
        state = self.state
        lst = _find_list(state, args.get("list"))
        found, missing = _find_items(state.items.get(lst["id"], []), args.get("items") or [], "open")
        actor = await _actor(hass, llm_context.context)()
        for item in found:
            await self.entry.runtime_data.api.delete_item(item["id"], actor=actor)
        result: dict[str, Any] = {"list": lst["name"], "removed": [i["title"] for i in found]}
        if missing:
            result["not_found"] = missing
        return result


def _pantries(state: SpaceState, name: str | None) -> list[tuple[dict, dict]]:
    """Pary (lista, produkt) z jednej listy zakupów albo ze wszystkich."""
    lists = [_find_list(state, name, "shopping")] if name else [lst for lst in state.lists.values() if lst["type"] == "shopping"]
    return [(lst, p) for lst in sorted(lists, key=lambda l: l.get("position", 0)) for p in state.products.get(lst["id"], [])]


class GetProductsTool(_OurMattersTool):
    name = "ourmatters_get_products"
    title = "Magazyn OurMatters"
    description = (
        "Get standing products with their stock (pieces at home), e.g. to answer 'how much milk do we have?' or 'what have we run out of?'. "
        "A product that is not returned has no known stock."
    )
    parameters = vol.Schema(
        {
            vol.Optional("list", description="Shopping list name; leave out for all shopping lists"): str,
            vol.Optional("query", description="Fragment of the product name; use a short stem, e.g. 'mlek'"): str,
            vol.Optional("out_of_stock", description="Only products with no stock"): bool,
        }
    )
    annotations = llm.ToolAnnotations(read_only=True, destructive=False, idempotent=True, open_world=False)

    async def _run(self, hass, args, llm_context):
        state = self.state
        needle = fold(args.get("query") or "")
        rows = [
            (lst, p)
            for lst, p in _pantries(state, args.get("list"))
            if needle in fold(p["name"]) and not (args.get("out_of_stock") and p["stock"])
        ]
        result: dict[str, Any] = {"products": [{**describe_product(state, lst, p), "list": lst["name"]} for lst, p in rows[:MAX_ITEMS]]}
        if len(rows) > MAX_ITEMS:
            result["more_products"] = len(rows) - MAX_ITEMS
        return result


class AdjustStockTool(_OurMattersTool):
    name = "ourmatters_adjust_stock"
    title = "Zmień stan w Magazynie OurMatters"
    description = (
        "Change the stock of a standing product after something was used up or counted at home. "
        "Give exactly one of: delta (-2 for 'we used two') or stock (3 for 'three left', 0 for 'we ran out'). "
        "Do not use it for purchases of items on the list: ourmatters_complete_items already adds them to the stock."
    )
    parameters = vol.Schema(
        {
            vol.Required("product", description="Product name"): str,
            vol.Optional("list", description="Shopping list name; needed only when several lists have this product"): str,
            vol.Optional("delta", description="Pieces to add; negative when used up"): vol.All(
                vol.Coerce(int), vol.Range(min=-MAX_STOCK, max=MAX_STOCK)
            ),
            vol.Optional("stock", description="Counted number of pieces"): vol.All(vol.Coerce(int), vol.Range(min=0, max=MAX_STOCK)),
        }
    )
    annotations = llm.ToolAnnotations(read_only=False, destructive=False, idempotent=False, open_world=False)

    async def _run(self, hass, args, llm_context):
        if (args.get("delta") is None) == (args.get("stock") is None):
            raise ToolError("Give exactly one of: delta or stock.")
        rows = _pantries(self.state, args.get("list"))
        products = [p for _, p in rows]
        name = args["product"]
        product = match_row(products, name) or _match_inflected(products, name, "name")
        if product is None:
            names = ", ".join(p["name"] for p in products[:MAX_ITEMS]) or "(none)"
            raise ToolError(f"No standing product '{name}'. Available products: {names}")
        same = [lst["name"] for lst, p in rows if fold(p["name"]) == fold(product["name"])]
        if len(same) > 1:
            raise ToolError(f"'{product['name']}' is on several lists: {', '.join(same)}. Specify the list.")
        change = {"set": args["stock"]} if args.get("delta") is None else {"delta": args["delta"]}
        actor = await _actor(hass, llm_context.context)()
        updated = await self.entry.runtime_data.api.change_stock(product["id"], change, actor=actor)
        return {"product": updated["name"], "list": same[0], "previous_stock": product["stock"], "stock": updated["stock"]}


TOOLS: tuple[type[_OurMattersTool], ...] = (
    GetListsTool,
    GetItemsTool,
    AddItemsTool,
    CompleteItemsTool,
    RemoveItemsTool,
    GetProductsTool,
    AdjustStockTool,
)


class OurMattersLLMApi(llm.API):
    """API LLM jednej przestrzeni OurMatters."""

    def __init__(self, hass: HomeAssistant, entry: TasksConfigEntry) -> None:
        super().__init__(hass=hass, id=api_id(entry), name=f"OurMatters {entry.data.get('space_name') or entry.title}")
        self.entry = entry

    async def async_get_api_instance(self, llm_context: llm.LLMContext) -> llm.APIInstance:
        state: SpaceState = self.entry.runtime_data.coordinator.data
        now = dt_util.now()
        lists = "; ".join(
            f"{lst['name']} ({lst['type']}, "
            f"{'no categories, ' if lst['type'] == 'shopping' and not uses_categories(lst) else ''}{state.open_count(lst['id'])} open)"
            for lst in sorted(state.lists.values(), key=lambda l: l.get("position", 0))
        )
        prompt = API_PROMPT.format(
            space=self.entry.data.get("space_name") or self.entry.title,
            today=now.date().isoformat(),
            weekday=WEEKDAYS[now.weekday()],
            time=now.strftime("%H:%M"),
            lists=lists or "(none)",
            categories="; ".join(c["name"] for c in state.categories) or "(none)",
            members=", ".join(m["display_name"] for m in state.members) or "(none)",
        )
        return llm.APIInstance(
            api=self,
            api_prompt=prompt,
            llm_context=llm_context,
            tools=[tool(self.entry) for tool in TOOLS],
        )


def api_id(entry: TasksConfigEntry) -> str:
    return f"{DOMAIN}-{entry.entry_id}"


def async_register(hass: HomeAssistant, entry: TasksConfigEntry) -> Callable[[], None]:
    return llm.async_register_api(hass, OurMattersLLMApi(hass, entry))
