"""Test narzędzi LLM (llm_api.py) na bibliotekach prawdziwego Home Assistant, z atrapą API OurMatters.

Uruchamiany w obrazie HA (ma homeassistant i probatio):

  docker run --rm -v "${PWD}:/src" -w /src --entrypoint python ghcr.io/home-assistant/home-assistant:stable tests/test_llm.py
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import probatio  # noqa: E402
from homeassistant.helpers import llm  # noqa: E402

from custom_components.ourmatters import llm_api as tasks_llm  # noqa: E402
from custom_components.ourmatters.coordinator import SpaceState  # noqa: E402


class FakeApi:
    def __init__(self, state: SpaceState) -> None:
        self.state = state
        self.calls: list[tuple] = []
        self.n = 0

    async def create_item(self, list_id, body, actor=None):
        self.calls.append(("create", list_id, body, actor))
        self.n += 1
        item = {"id": f"new{self.n}", "list_id": list_id, "status": "open", "position": 99, "created_at": "z", **body}
        self.state.items[list_id].append(item)
        return item

    async def update_item(self, item_id, body, actor=None):
        self.calls.append(("update", item_id, body, actor))
        item = self.state.item(item_id)
        item.update(body)
        return item

    async def delete_item(self, item_id, actor=None):
        self.calls.append(("delete", item_id, actor))


def make_state() -> SpaceState:
    it = lambda i, lid, title, **kw: {"id": i, "list_id": lid, "title": title, "status": "open", "position": 0, "created_at": "a", **kw}  # noqa: E731
    return SpaceState(
        space_id="s1",
        lists={
            "L1": {"id": "L1", "name": "Zakupy", "type": "shopping", "position": 0},
            "L2": {"id": "L2", "name": "Do zrobienia", "type": "todo", "position": 1},
            "L3": {"id": "L3", "name": "Apteka", "type": "shopping", "show_categories": False, "position": 2},
        },
        items={
            "L1": [it("i1", "L1", "Mleko", quantity=1, unit="l", category_id="c1"), it("i2", "L1", "Chleb", category_id="c2")],
            "L2": [it("t1", "L2", "Wymień filtr", due_at="2020-01-01T00:00:00+00:00", priority=2, assignee_id="u1")],
            # Kategorie ukryte: „Plastry” mają kategorię z czasu, gdy były włączone.
            "L3": [it("a1", "L3", "Witamina C"), it("a2", "L3", "Plastry", category_id="c2")],
        },
        categories=[{"id": "c2", "name": "Pieczywo", "sort_order": 0}, {"id": "c1", "name": "Nabiał", "sort_order": 1}],
        members=[{"user_id": "u1", "display_name": "Marcin", "email": "m@example.test"}],
    )


async def main() -> None:
    state = make_state()
    api = FakeApi(state)
    entry = SimpleNamespace(
        entry_id="E1",
        title="Dom (Marcin)",
        data={"space_name": "Dom"},
        runtime_data=SimpleNamespace(api=api, coordinator=SimpleNamespace(data=state)),
    )
    hass = SimpleNamespace()
    ctx = llm.LLMContext(platform="anthropic", context=None, language="pl", assistant="conversation", device_id=None)

    lapi = tasks_llm.OurMattersLLMApi(hass, entry)
    assert lapi.id == "ourmatters-E1" and lapi.name == "OurMatters Dom"
    inst = await lapi.async_get_api_instance(ctx)
    assert "Zakupy (shopping, 2 open)" in inst.api_prompt and "Nabiał" in inst.api_prompt and "Marcin" in inst.api_prompt
    assert "Apteka (shopping, no categories, 2 open)" in inst.api_prompt
    names = [t.name for t in inst.tools]
    assert names == ["ourmatters_get_lists", "ourmatters_get_items", "ourmatters_add_items", "ourmatters_complete_items", "ourmatters_remove_items"], names
    for tool in inst.tools:
        schema = probatio.to_openapi(tool.parameters, openapi_version="3.1.0")
        assert schema["type"] == "object", (tool.name, schema)
        assert tool.integration == "ourmatters"
    print("✓ API, prompt i schematy narzędzi")

    async def call(name, **args):
        res = await inst.async_call_tool(llm.ToolInput(tool_name=name, tool_args=args))
        assert isinstance(res, llm.ToolResult)
        json.dumps(res.data)  # musi dać się zserializować
        return res

    r = await call("ourmatters_get_lists")
    assert r.data["lists"][0] == {"name": "Zakupy", "type": "shopping", "open_items": 2}
    assert r.data["lists"][2] == {"name": "Apteka", "type": "shopping", "open_items": 2, "categories": False}

    r = await call("ourmatters_get_items", list="zakupów")
    assert [i["title"] for i in r.data["items"]] == ["Chleb", "Mleko"], r.data  # kolejność alejek
    assert r.data["items"][1] == {"title": "Mleko", "done": False, "quantity": 1, "unit": "l", "category": "Nabiał"}
    r = await call("ourmatters_get_items", list="Do zrobienia")
    assert r.data["items"][0]["overdue"] is True and r.data["items"][0]["assignee"] == "Marcin"
    print("✓ odczyt list i pozycji (odmiana nazwy listy, kolejność alejek, po terminie)")

    r = await call(
        "ourmatters_add_items",
        list="Zakupy",
        items=[
            {"title": "jogurt", "quantity": 2, "unit": "szt", "category": "nabia"},
            {"title": "mleko"},
            {"title": "Chleb", "quantity": 2},
            {"title": "masło", "category": "Elektronika"},
        ],
    )
    assert r.data["added"] == ["jogurt"], r.data
    assert r.data["already_on_list"] == ["Mleko"] and r.data["updated_existing"] == ["Chleb"]
    assert "Nieznana kategoria" in r.data["errors"][0]
    create = next(c for c in api.calls if c[0] == "create")
    assert create[2] == {"title": "jogurt", "quantity": 2, "unit": "szt", "category_id": "c1"} and create[3] == "ha:assist"
    print("✓ dodawanie: kategoria po fragmencie, bez duplikatów, zmiana ilości, błąd kategorii")

    r = await call("ourmatters_get_items", list="Apteka")
    assert [i["title"] for i in r.data["items"]] == ["Witamina C", "Plastry"], r.data  # bez sortowania po alejkach
    assert all("category" not in i for i in r.data["items"])
    r = await call(
        "ourmatters_add_items",
        list="Apteka",
        items=[{"title": "ibuprofen", "quantity": 1, "category": "Nabiał"}, {"title": "bandaż", "category": "Elektronika"}],
    )
    assert r.data["added"] == ["ibuprofen", "bandaż"] and "errors" not in r.data, r.data
    assert [c[2] for c in api.calls[-2:]] == [{"title": "ibuprofen", "quantity": 1}, {"title": "bandaż"}]
    print("✓ lista bez kategorii: kategoria pomijana bez błędu, także nieznana")

    r = await call("ourmatters_add_items", list="Do zrobienia", items=[{"title": "Odkurzyć", "due": "2026-12-02", "assignee": "marcin", "priority": 3}])
    body = api.calls[-1][2]
    assert body["assignee_id"] == "u1" and body["priority"] == 3 and body["due_at"].startswith("2026-12-0"), body
    print("✓ dodawanie zadania z terminem, osobą i priorytetem")

    r = await call("ourmatters_complete_items", list="Zakupy", items=["mleka", "kawa"])
    assert r.data["done"] == ["Mleko"] and r.data["not_found"] == ["kawa"] and "open_items" in r.data, r.data
    assert api.calls[-1][:3] == ("update", "i1", {"status": "done"})
    r = await call("ourmatters_complete_items", list="Zakupy", items=["Mleko"], done=False)
    assert r.data["reopened"] == ["Mleko"]
    print("✓ odhaczanie (odmiana tytułu) i przywracanie")

    r = await call("ourmatters_remove_items", list="Zakupy", items=["chleb"])
    assert r.data["removed"] == ["Chleb"] and api.calls[-1][:2] == ("delete", "i2")
    print("✓ usuwanie")

    r = await call("ourmatters_get_items", list="Garaż")
    assert r.error and "Available lists" in r.data["error"]
    r = await call("ourmatters_get_items")
    assert r.error and "Specify the list" in r.data["error"]
    r = await call("ourmatters_add_items", list="Do zrobienia", items=[{"title": "X", "due": "jutro"}])
    assert "Invalid due date" in r.data["errors"][0]
    print("✓ błędy wracają do modelu jako ToolResult(error=True)")
    print("WSZYSTKO OK")


asyncio.run(main())
