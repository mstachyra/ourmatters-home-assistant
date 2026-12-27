"""Test Magazynu w integracji na bibliotekach prawdziwego Home Assistant, z atrapą API OurMatters:
zdarzenia i stan koordynatora, dokładanie produktu na listę z karty, starszy serwer.

  docker run --rm -v "${PWD}:/src" -w /src --entrypoint python ghcr.io/home-assistant/home-assistant:stable tests/test_magazyn.py
"""

from __future__ import annotations

import asyncio
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from custom_components.ourmatters.api import ApiError, OurMattersApi  # noqa: E402
from custom_components.ourmatters.coordinator import OurMattersCoordinator, SpaceState  # noqa: E402
from custom_components.ourmatters.helpers import counts_pieces  # noqa: E402
from custom_components.ourmatters.websocket import buy_product  # noqa: E402

MILK = {"id": "p1", "list_id": "L1", "name": "Mleko", "category_id": "c1", "stock": 2, "version": 3}


def make_coordinator() -> tuple[OurMattersCoordinator, list[tuple[str, dict]], list[int]]:
    fired: list[tuple[str, dict]] = []
    refreshed: list[int] = []
    coord = OurMattersCoordinator.__new__(OurMattersCoordinator)
    coord.hass = SimpleNamespace(
        bus=SimpleNamespace(async_fire=lambda name, data: fired.append((name, data))),
        async_create_task=lambda coro: (coro.close(), refreshed.append(1)),
    )
    coord.space_id = "s1"
    coord._raw_listeners = []
    coord._todo_entity_id = lambda list_id: f"todo.{list_id}"
    coord.async_set_updated_data = lambda state: setattr(coord, "data", state)
    coord.data = SpaceState(
        space_id="s1",
        lists={"L1": {"id": "L1", "name": "Zakupy", "type": "shopping", "position": 0}},
        items={"L1": [{"id": "i1", "list_id": "L1", "title": "Mleko", "status": "open", "product_id": "p1", "category_id": "c1"}]},
        categories=[{"id": "c1", "name": "Nabiał", "sort_order": 0}],
        products={"L1": [dict(MILK)]},
    )
    return coord, fired, refreshed


def test_events() -> None:
    coord, fired, refreshed = make_coordinator()
    ev = lambda op, data, eid="p1", entity="product": coord._apply({"entity": entity, "op": op, "id": eid, "data": data, "actor": "user:1"})  # noqa: E731

    ev("update", {**MILK, "stock": 1, "version": 4})
    assert [n for n, _ in fired] == ["ourmatters_product_stock_changed"], fired
    assert fired[0][1] == {"space_id": "s1", "list_id": "L1", "list_name": "Zakupy", "entity_id": "todo.L1", "product_id": "p1",
                           "name": "Mleko", "old_stock": 2, "new_stock": 1, "actor": "user:1"}, fired
    fired.clear()
    ev("update", {**MILK, "stock": 0, "version": 5})
    assert [n for n, _ in fired] == ["ourmatters_product_stock_changed", "ourmatters_product_out_of_stock"], fired
    fired.clear()
    ev("update", {**MILK, "stock": 9, "version": 4})  # spóźnione zdarzenie
    ev("update", {**MILK, "name": "Mleko 2%", "stock": 0, "version": 6})  # sama nazwa
    ev("create", {**MILK, "id": "p2", "name": "Kawa", "stock": 0, "version": 1}, "p2")
    assert not fired and [(p["name"], p["stock"]) for p in coord.data.products["L1"]] == [("Kawa", 0), ("Mleko 2%", 0)], (fired, coord.data.products)
    print("✓ zdarzenia o stanie: zmiana, koniec zapasu, cisza przy nazwie, nowym produkcie i spóźnionej wersji")

    ev("delete", None, "c1", "category")
    assert coord.data.product("p1")["category_id"] is None and coord.data.item("i1")["category_id"] is None
    ev("delete", {"list_id": "L1"})
    assert coord.data.product("p1") is None and coord.data.item("i1")["product_id"] is None
    lst = coord.data.lists["L1"]
    ev("update", {**lst, "archived": True}, "L1", "list")
    assert "L1" not in coord.data.products and not refreshed
    ev("update", lst, "L1", "list")
    assert refreshed == [1]
    print("✓ usunięcie kategorii i produktu, archiwizacja listy i powrót z archiwum")


class ListApi:
    def __init__(self, items: list[dict], conflicts: int = 0) -> None:
        self.rows, self.conflicts, self.saved = items, conflicts, []

    async def items(self, list_id):
        return self.rows

    async def create_item(self, list_id, data, actor=None):
        self.saved.append(data)
        return {"id": "nowa", **data}

    async def update_item(self, item_id, data, actor=None, version=None):
        if self.conflicts:
            self.conflicts -= 1
            raise ApiError(409, "Konflikt")
        assert version == 7
        self.saved.append(data)
        return {"id": item_id, **data}


async def test_buy() -> None:
    def item(quantity, unit=None, status="open"):
        return {"id": "i1", "product_id": "p1", "status": status, "quantity": quantity, "unit": unit, "version": 7}

    for rows, count, expected in (
        ([], 2, {"title": "Mleko", "quantity": 2}),
        ([item(3, status="done")], 1, {"title": "Mleko", "quantity": 1}),
        ([item(None)], 1, {"quantity": 2}),
        ([item(3, "opak.")], 2, {"quantity": 5}),
        ([item(0)], 1, {"quantity": 1}),
    ):
        api = ListApi(rows)
        result = await buy_product(api, MILK, count, None)
        assert result["changed"] and api.saved == [expected], (rows, api.saved)
    api = ListApi([item(2, "l")])
    assert (await buy_product(api, MILK, 1, None))["changed"] is False and not api.saved
    api = ListApi([item(1)], conflicts=2)
    assert (await buy_product(api, MILK, 1, None))["changed"] and api.saved == [{"quantity": 2}]
    try:
        await buy_product(ListApi([item(1)], conflicts=9), MILK, 1, None)
    except ApiError as err:
        assert err.status == 409
    else:
        raise AssertionError("ciągły konflikt powinien wrócić jako błąd")
    assert not counts_pieces({"quantity": 1.5, "unit": None}) and counts_pieces({"quantity": 2.0, "unit": " Sztuki "})
    print("✓ dokładanie na listę: nowa pozycja, sztuki, „2 l” bez zmian, konflikt wersji")


async def test_old_server() -> None:
    api = OurMattersApi.__new__(OurMattersApi)

    async def request(method, path, **kwargs):
        raise ApiError(status, "błąd")

    api.request = request
    status = 404
    assert await api.products("L1") == []
    status = 500
    try:
        await api.products("L1")
    except ApiError:
        pass
    else:
        raise AssertionError("błąd 500 nie może udawać pustego Magazynu")

    sent: list[dict] = []

    async def flaky(method, path, json=None, **kwargs):
        sent.append(json)
        if len(sent) == 1:
            raise ApiError(0, "brak połączenia")
        return MILK

    api.request = flaky
    await api.change_stock("p1", {"delta": -1})
    assert len(sent) == 2 and sent[0] == sent[1] and sent[0]["id"], sent
    print("✓ starszy serwer: pusty Magazyn; ponowiona zmiana stanu ma to samo id")


test_events()
asyncio.run(test_buy())
asyncio.run(test_old_server())
print("WSZYSTKO OK")
