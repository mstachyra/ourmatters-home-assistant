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

    async def change_stock(self, product_id, change, actor=None):
        self.calls.append(("stock", product_id, change, actor))
        old = self.state.product(product_id)
        new = {**old, "stock": change["set"] if "set" in change else max(0, old["stock"] + change["delta"])}
        self.state.products[old["list_id"]] = [new if p is old else p for p in self.state.products[old["list_id"]]]
        return new


def product(pid, lid, name, stock, category_id=None) -> dict:
    return {"id": pid, "list_id": lid, "name": name, "stock": stock, "category_id": category_id, "version": 1}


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
        categories=[{"id": "c2", "name": "Pieczywo", "sort_order": 0}, {"id": "c1", "name": "Nabiał", "sort_order": 1},
                    {"id": "c3", "name": "Owoce, warzywa i zioła", "sort_order": 2}],
        members=[{"user_id": "u1", "display_name": "Marcin", "email": "m@example.test"}],
        products={
            "L1": [product("p1", "L1", "Jajka", 6, "c1"), product("p2", "L1", "Mleko", 0, "c1"), product("p3", "L1", "Mleko owsiane", 2)],
            "L3": [product("p4", "L3", "Plastry", 1, "c2"), product("p5", "L3", "Jajka", 1), product("p6", "L3", "Tabletki do zmywarki", 5)],
        },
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
    assert "Pieczywo; Nabiał; Owoce, warzywa i zioła" in inst.api_prompt  # nazwa z przecinkiem to jedna kategoria
    names = [t.name for t in inst.tools]
    assert names == ["ourmatters_get_lists", "ourmatters_get_items", "ourmatters_add_items", "ourmatters_complete_items", "ourmatters_remove_items",
                     "ourmatters_get_products", "ourmatters_adjust_stock"], names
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

    # --- Magazyn ---
    r = await call("ourmatters_get_products")
    assert [(p["list"], p["name"]) for p in r.data["products"]] == [
        ("Zakupy", "Jajka"), ("Zakupy", "Mleko"), ("Zakupy", "Mleko owsiane"), ("Apteka", "Plastry"), ("Apteka", "Jajka"),
        ("Apteka", "Tabletki do zmywarki")], r.data
    r = await call("ourmatters_get_products", list="zakupów", query="mlek", out_of_stock=True)
    assert r.data["products"] == [{"name": "Mleko", "stock": 0, "category": "Nabiał", "on_list": False, "list": "Zakupy"}], r.data
    r = await call("ourmatters_get_products", list="Apteka", query="plast")
    assert "category" not in r.data["products"][0], r.data  # kategorie tej listy są ukryte
    print("✓ odczyt Magazynu: wszystkie listy, fragment nazwy, tylko brakujące")

    r = await call("ourmatters_adjust_stock", list="Zakupy", product="jajek", delta=-2)
    assert not r.error and r.data == {"product": "Jajka", "list": "Zakupy", "previous_stock": 6, "stock": 4}, r.data
    assert api.calls[-1] == ("stock", "p1", {"delta": -2}, "ha:assist")
    r = await call("ourmatters_adjust_stock", product="mleko owsiane", stock=3)
    assert r.data["stock"] == 3 and api.calls[-1][2] == {"set": 3}
    r = await call("ourmatters_adjust_stock", list="Zakupy", product="mleka", delta=1)
    assert r.data["product"] == "Mleko", r.data  # a nie „Mleko owsiane”
    r = await call("ourmatters_adjust_stock", product="tabletek do zmywarki", delta=-1)
    assert r.data["stock"] == 4, r.data
    calls = len(api.calls)
    for args, expected in (
        ({"product": "kawior", "delta": -1}, "No standing product 'kawior'. Available products: Jajka"),
        ({"product": "jajek", "delta": -1}, "several lists: Zakupy, Apteka"),
        ({"product": "Plastry"}, "exactly one"),
        ({"product": "Plastry", "delta": 1, "stock": 1}, "exactly one"),
    ):
        r = await call("ourmatters_adjust_stock", **args)
        assert r.error and expected in r.data["error"], r.data
    assert len(api.calls) == calls
    print("✓ zmiana stanu: odmiana nazwy, delta i stan, nieznany produkt, ta sama nazwa na dwóch listach")

    state.items["L1"] = [
        {"id": "m1", "list_id": "L1", "title": "Jajka", "status": "open", "category_id": "c1", "product_id": "p1", "quantity": 1},
        {"id": "m2", "list_id": "L1", "title": "Kawa", "status": "open", "category_id": None, "product_id": None},
    ]
    r = await call("ourmatters_get_items", list="Zakupy")
    assert next(i for i in r.data["items"] if i["title"] == "Jajka")["stock"] == 4, r.data
    calls = len(api.calls)
    r = await call("ourmatters_add_items", list="Zakupy", items=[
        {"title": "jajka", "category": "Pieczywo", "save_as_product": True},
        {"title": "kawa", "save_as_product": True},
        {"title": "Herbata", "save_as_product": True},
        {"title": "Ocet"},
    ])
    assert r.data["already_on_list"] == ["Jajka"] and r.data["added"] == ["Herbata", "Ocet"], r.data
    assert r.data["saved_as_products"] == ["Kawa", "Herbata"], r.data
    assert [c[2] for c in api.calls[calls:]] == [{"save_product": True}, {"title": "Herbata", "save_product": True}, {"title": "Ocet"}], api.calls[calls:]
    r = await call("ourmatters_add_items", list="Do zrobienia", items=[{"title": "Pranie", "save_as_product": True}])
    assert api.calls[-1][2] == {"title": "Pranie"}, api.calls[-1]
    print("✓ save_as_product: pozycja z produktem bez zmian, zwykła i nowa zapisane, lista zadań pomija")

    state.products = {}
    r = await call("ourmatters_get_products")
    assert r.data == {"products": []}
    r = await call("ourmatters_adjust_stock", product="Mleko", delta=-1)
    assert r.error and "(none)" in r.data["error"]
    print("✓ starszy serwer bez Magazynu")

    r = await call("ourmatters_get_items", list="Garaż")
    assert r.error and "Available lists" in r.data["error"]
    r = await call("ourmatters_get_items")
    assert r.error and "Specify the list" in r.data["error"]
    r = await call("ourmatters_add_items", list="Do zrobienia", items=[{"title": "X", "due": "jutro"}])
    assert "Invalid due date" in r.data["errors"][0]
    print("✓ błędy wracają do modelu jako ToolResult(error=True)")
    print("WSZYSTKO OK")


asyncio.run(main())
