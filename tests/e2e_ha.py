"""Test end-to-end integracji OurMatters z prawdziwym Home Assistant (Docker).

  python tests/e2e_ha.py <ha_url> <ourmatters_url_dla_przeglądarki> <ourmatters_url_dla_HA>

Zakłada świeży HA (onboarding) i pustą instancję OurMatters (pierwsze konto). Przechodzi:
onboarding HA → konfiguracja integracji (logowanie OAuth z PKCE i zgodą) → encje todo i sensory →
akcje ourmatters.add_item / ourmatters.complete_item i todo.* → push zmian z OurMatters do HA → zdarzenia HA →
komendy WebSocket karty → Magazyn (akcje, zdarzenia, sensor, encje number, karta, narzędzia Assist) → plik karty.
"""

import asyncio
import base64
import hashlib
import json
import re
import secrets
import sys
import time
from datetime import datetime
from urllib.parse import parse_qs, urlencode, urlparse

import httpx
import websockets

HA, OM_BROWSER, OM_FOR_HA = (u.rstrip("/") for u in sys.argv[1:4])
HA_USER, HA_PASS = "tester", "ha-test-pass-123"
OM_EMAIL, OM_PASS = "ha-e2e@example.test", "om-test-pass-123"


def step(msg: str) -> None:
    print(f"✓ {msg}", flush=True)


def ha_onboard(c: httpx.Client) -> str:
    client_id = f"{HA}/"
    r = c.post(f"{HA}/api/onboarding/users", json={"client_id": client_id, "name": "Tester", "username": HA_USER,
                                                    "password": HA_PASS, "language": "pl"})
    assert r.status_code == 200, r.text
    r = c.post(f"{HA}/auth/token", data={"grant_type": "authorization_code", "code": r.json()["auth_code"], "client_id": client_id})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    c.post(f"{HA}/api/onboarding/core_config", headers=h, json={})
    c.post(f"{HA}/api/onboarding/analytics", headers=h, json={})
    step("onboarding HA")
    return token


def om_session() -> httpx.Client:
    om = httpx.Client(base_url=OM_BROWSER, follow_redirects=False, timeout=15)
    r = om.post("/auth/register", data={"email": OM_EMAIL, "display_name": "Marcin", "password": OM_PASS, "password2": OM_PASS})
    assert r.status_code == 303, r.text
    # Nowe konto ma przykładowe pozycje, a scenariusz liczy otwarte pozycje od zera.
    web = {"Authorization": f"Bearer {om_web_token(om)}"}
    space_id = om.get("/api/spaces", headers=web).json()[0]["id"]
    for lst in om.get(f"/api/spaces/{space_id}/lists", headers=web).json():
        for item in om.get(f"/api/lists/{lst['id']}/items", headers=web).json():
            assert om.delete(f"/api/items/{item['id']}", headers=web).status_code == 204
    step("konto OurMatters (przestrzeń „Dom” bez przykładowych pozycji)")
    return om


def om_web_token(om: httpx.Client) -> str:
    v = secrets.token_urlsafe(48)
    ch = base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()
    r = om.get("/oauth/authorize", params={"response_type": "code", "client_id": "ourmatters-web", "redirect_uri": f"{OM_BROWSER}/callback",
                                           "code_challenge": ch, "code_challenge_method": "S256"})
    code = parse_qs(urlparse(r.headers["location"]).query)["code"][0]
    return om.post("/oauth/token", data={"grant_type": "authorization_code", "code": code, "redirect_uri": f"{OM_BROWSER}/callback",
                                         "client_id": "ourmatters-web", "code_verifier": v}).json()["access_token"]


def config_flow(c: httpx.Client, h: dict, om: httpx.Client) -> str:
    r = c.post(f"{HA}/api/config/config_entries/flow", headers=h, json={"handler": "ourmatters", "show_advanced_options": False})
    flow = r.json()
    assert flow["type"] == "form" and flow["step_id"] == "user", flow
    r = c.post(f"{HA}/api/config/config_entries/flow/{flow['flow_id']}", headers=h, json={"url": "http://nie-ma-takiego-hosta:1"})
    assert r.json()["errors"] == {"base": "cannot_connect"}, r.json()
    r = c.post(f"{HA}/api/config/config_entries/flow/{flow['flow_id']}", headers=h, json={"url": OM_FOR_HA})
    ext = r.json()
    assert ext["type"] == "external", ext
    auth_url = ext["url"]
    q = parse_qs(urlparse(auth_url).query)
    assert q["code_challenge_method"] == ["S256"] and "tasks:write" in q["scope"][0]
    step(f"krok zewnętrzny: logowanie OurMatters (redirect_uri={q['redirect_uri'][0]})")

    browser_url = OM_BROWSER + urlparse(auth_url).path + "?" + urlparse(auth_url).query
    r = om.get(browser_url)
    assert r.status_code == 200 and "Home Assistant" in r.text, r.text[:300]
    params = {k: v[0] for k, v in q.items()}
    csrf = re.search(r'name="csrf" value="([^"]+)"', r.text).group(1)
    r = om.post("/oauth/authorize", data={**params, "csrf": csrf, "decision": "allow"})
    back = parse_qs(urlparse(r.headers["location"]).query)
    step("zgoda w OurMatters udzielona")
    r = c.get(f"{HA}/auth/external/callback?" + urlencode({"code": back["code"][0], "state": back["state"][0]}))
    assert r.status_code == 200, r.text
    r = c.post(f"{HA}/api/config/config_entries/flow/{flow['flow_id']}", headers=h, json={})
    done = r.json()
    assert done["type"] == "create_entry", done
    step(f"wpis utworzony: {done['title']}")
    return done["result"]["entry_id"]


def states(c: httpx.Client, h: dict) -> dict[str, dict]:
    return {s["entity_id"]: s for s in c.get(f"{HA}/api/states", headers=h).json()}


def wait_for(predicate, timeout=10.0, what="warunek"):
    end = time.time() + timeout
    while time.time() < end:
        if (v := predicate()):
            return v
        time.sleep(0.3)
    raise AssertionError(f"Nie doczekano się: {what}")


async def ha_ws(token: str, om: httpx.Client, c: httpx.Client, h: dict, todo_shop: str, todo_tasks: str, entry_id: str) -> None:
    ws_url = HA.replace("http", "ws", 1) + "/api/websocket"
    async with websockets.connect(ws_url, max_size=None) as ws:
        await ws.recv()
        await ws.send(json.dumps({"type": "auth", "access_token": token}))
        assert json.loads(await ws.recv())["type"] == "auth_ok"
        n = 0
        events: list[dict] = []

        async def send(payload: dict) -> int:
            nonlocal n
            n += 1
            await ws.send(json.dumps({"id": n, **payload}))
            return n

        async def result(mid: int) -> dict:
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), 10))
                if msg.get("type") == "event":
                    events.append(msg)
                    continue
                if msg.get("id") == mid:
                    assert msg.get("success", True), msg
                    return msg

        async def wait_event(pred, what):
            end = time.time() + 10
            while time.time() < end:
                for e in events:
                    if pred(e):
                        return e
                try:
                    msg = json.loads(await asyncio.wait_for(ws.recv(), 1))
                    if msg.get("type") == "event":
                        events.append(msg)
                except TimeoutError:
                    pass
            raise AssertionError(f"Brak zdarzenia: {what}")

        for ev in ("ourmatters_item_added", "ourmatters_item_completed"):
            await result(await send({"type": "subscribe_events", "event_type": ev}))
        sub_id = await send({"type": "ourmatters/subscribe", "entry_id": entry_id})
        await result(sub_id)

        # 1. Akcja ourmatters.add_item z kategorią i odpowiedzią
        r = await result(await send({"type": "call_service", "domain": "ourmatters", "service": "add_item", "return_response": True,
                                     "service_data": {"entity_id": todo_shop, "title": "Mleko", "quantity": 2, "unit": "l", "category": "nabiał"}}))
        item = r["result"]["response"]["item"]
        assert item["quantity"] == 2 and item["category_id"]
        e = await wait_event(lambda e: e["event"].get("event_type") == "ourmatters_item_added" and e["event"]["data"]["item_id"] == item["id"],
                             "ourmatters_item_added po akcji")
        assert e["event"]["data"]["entity_id"] == todo_shop and "ha:user:Tester" in e["event"]["data"]["actor"]
        step(f"ourmatters.add_item + zdarzenie ourmatters_item_added (aktor {e['event']['data']['actor'].split('|')[-1]})")

        # 2. Zmiana w OurMatters (inny klient) → HA na żywo
        web = {"Authorization": f"Bearer {om_web_token(om)}"}
        lists = om.get(f"/api/spaces/{item and om.get('/api/spaces', headers=web).json()[0]['id']}/lists", headers=web).json()
        todo_list = next(x for x in lists if x["id"] == states(c, h)[todo_tasks]["attributes"]["list_id"])
        t0 = time.time()
        created = om.post(f"/api/lists/{todo_list['id']}/items", headers=web,
                          json={"title": "Rozwieś pranie", "due_at": "2026-11-21T18:00:00+01:00", "priority": 2}).json()
        wait_for(lambda: states(c, h)[todo_tasks]["state"] == "1", what="stan encji todo po zmianie w OurMatters")
        step(f"push z OurMatters do HA w {time.time() - t0:.2f} s (stan {todo_tasks} = 1)")

        # 3. todo.get_items i todo.update_item (status) z HA → OurMatters
        r = await result(await send({"type": "call_service", "domain": "todo", "service": "get_items", "return_response": True,
                                     "target": {"entity_id": todo_tasks}, "service_data": {}}))
        items = r["result"]["response"][todo_tasks]["items"]
        assert items[0]["summary"] == "Rozwieś pranie", items
        assert datetime.fromisoformat(items[0]["due"]) == datetime.fromisoformat("2026-11-21T18:00:00+01:00"), items
        await result(await send({"type": "call_service", "domain": "todo", "service": "update_item",
                                 "target": {"entity_id": todo_tasks}, "service_data": {"item": "Rozwieś pranie", "status": "completed"}}))
        e = await wait_event(lambda e: e["event"].get("event_type") == "ourmatters_item_completed", "ourmatters_item_completed")
        assert e["event"]["data"]["title"] == "Rozwieś pranie"
        api_item = om.get(f"/api/items/{created['id']}", headers=web).json()
        assert api_item["status"] == "done" and api_item["updated_by"].endswith("|ha:user:Tester"), api_item
        step("todo.get_items, todo.update_item → OurMatters + zdarzenie ourmatters_item_completed")

        # 4. todo.add_item z terminem-datą, przeniesienie i usunięcie
        await result(await send({"type": "call_service", "domain": "todo", "service": "add_item", "target": {"entity_id": todo_tasks},
                                 "service_data": {"item": "Wymień filtr", "due_date": "2026-12-01", "description": "oczyszczacz"}}))
        await result(await send({"type": "call_service", "domain": "todo", "service": "add_item", "target": {"entity_id": todo_tasks},
                                 "service_data": {"item": "Kup żarówki"}}))
        r = await result(await send({"type": "call_service", "domain": "todo", "service": "get_items", "return_response": True,
                                     "target": {"entity_id": todo_tasks}, "service_data": {"status": ["needs_action"]}}))
        open_items = r["result"]["response"][todo_tasks]["items"]
        filtr = next(i for i in open_items if i["summary"] == "Wymień filtr")
        assert filtr["due"] == "2026-12-01" and filtr["description"] == "oczyszczacz", filtr
        bulbs = next(i for i in open_items if i["summary"] == "Kup żarówki")
        await result(await send({"type": "todo/item/move", "entity_id": todo_tasks, "uid": bulbs["uid"]}))
        order = [i["title"] for i in om.get(f"/api/lists/{todo_list['id']}/items", headers=web).json()]
        assert order[0] == "Kup żarówki", order
        await result(await send({"type": "call_service", "domain": "todo", "service": "remove_item", "target": {"entity_id": todo_tasks},
                                 "service_data": {"item": "Kup żarówki"}}))
        wait_for(lambda: states(c, h)[todo_tasks]["state"] == "1", what="usunięcie pozycji")
        step("todo.add_item z datą, todo/item/move, todo.remove_item")

        # 5. ourmatters.complete_item po nazwie
        await result(await send({"type": "call_service", "domain": "ourmatters", "service": "complete_item",
                                 "service_data": {"entity_id": todo_shop, "item": "mleko"}}))
        wait_for(lambda: states(c, h)[todo_shop]["state"] == "0", what="odhaczenie mleka")
        step("ourmatters.complete_item po nazwie")

        # 6. Komendy karty
        r = await result(await send({"type": "ourmatters/lists", "entry_id": entry_id}))
        names = [x["name"] for x in r["result"]["lists"]]
        assert r["result"]["can_write"] and all(x["entity_id"] for x in r["result"]["lists"]), r
        r = await result(await send({"type": "ourmatters/items", "entry_id": entry_id, "list_id": todo_list["id"]}))
        assert r["result"]["list"]["type"] == "todo" and r["result"]["members"][0]["display_name"] == "Marcin"
        r = await result(await send({"type": "ourmatters/item/create", "entry_id": entry_id, "list_id": todo_list["id"],
                                     "item": {"title": "Z karty", "priority": 3}}))
        card_item = r["result"]
        await wait_event(lambda e: e.get("id") == sub_id and e["event"].get("id") == card_item["id"], "zdarzenie dla karty (ourmatters/subscribe)")
        r = await result(await send({"type": "ourmatters/item/update", "entry_id": entry_id, "item_id": card_item["id"],
                                     "item": {"status": "done"}}))
        assert r["result"]["status"] == "done"
        r = await result(await send({"type": "ourmatters/list/create", "entry_id": entry_id, "name": "Działka", "list_type": "todo"}))
        wait_for(lambda: any(s["attributes"].get("friendly_name", "").endswith("Działka") for s in states(c, h).values()),
                 what="nowa encja todo dla nowej listy")
        r = await result(await send({"type": "ourmatters/list/create", "entry_id": entry_id, "name": "Apteka", "list_type": "shopping",
                                     "show_categories": False}))
        pharmacy = r["result"]
        assert pharmacy["show_categories"] is False, pharmacy
        todo_pharmacy = wait_for(
            lambda: next((k for k, s in states(c, h).items() if s["attributes"].get("list_id") == pharmacy["id"]), None),
            what="encja todo listy bez kategorii")
        r = await result(await send({"type": "call_service", "domain": "ourmatters", "service": "add_item",
                                     "service_data": {"entity_id": todo_pharmacy, "title": "Plastry", "category": "Nabiał"}}))
        wait_for(lambda: states(c, h)[todo_pharmacy]["state"] == "1", what="Plastry na liście")
        r = await result(await send({"type": "ourmatters/items", "entry_id": entry_id, "list_id": pharmacy["id"]}))
        assert r["result"]["list"]["show_categories"] is False and r["result"]["items"][0]["category_id"] is None, r
        r = await result(await send({"type": "ourmatters/list/update", "entry_id": entry_id, "list_id": pharmacy["id"],
                                     "show_categories": True}))
        assert r["result"]["show_categories"] is True and r["result"]["name"] == "Apteka", r
        step("lista bez kategorii: utworzenie, ourmatters.add_item pomija kategorię, włączenie kategorii")
        step(f"komendy karty: ourmatters/lists {names}, items, item/create, item/update, subscribe, list/create (nowa encja)")


def set_options(c: httpx.Client, h: dict, entry_id: str, options: dict) -> dict:
    flow = c.post(f"{HA}/api/config/config_entries/options/flow", headers=h, json={"handler": entry_id}).json()
    assert flow["type"] == "form", flow
    r = c.post(f"{HA}/api/config/config_entries/options/flow/{flow['flow_id']}", headers=h, json=options)
    assert r.json()["type"] == "create_entry", r.text
    return flow


class Assist:
    """Narzędzia API LLM wołane tak, jak robi to agent: przez wbudowaną integrację HA „Model Context Protocol Server”."""

    def __init__(self, c: httpx.Client, h: dict, entry_id: str) -> None:
        self.c, self.h, self.n = c, {**h, "Accept": "application/json, text/event-stream"}, 0
        flow = c.post(f"{HA}/api/config/config_entries/flow", headers=h, json={"handler": "mcp_server"}).json()
        api = f"ourmatters-{entry_id}"
        r = c.post(f"{HA}/api/config/config_entries/flow/{flow['flow_id']}", headers=h, json={"llm_hass_api": [api]})
        assert r.json()["type"] == "create_entry", r.text

    def rpc(self, method: str, params: dict) -> dict:
        self.n += 1
        r = self.c.post(f"{HA}/api/mcp", headers=self.h, json={"jsonrpc": "2.0", "id": self.n, "method": method, "params": params})
        assert r.status_code == 200, (r.status_code, r.text)
        return r.json()["result"]

    def call(self, name: str, **args) -> dict:
        return json.loads(self.rpc("tools/call", {"name": name, "arguments": args})["content"][0]["text"])


async def ha_pantry(token: str, om: httpx.Client, c: httpx.Client, h: dict, todo_shop: str, entry_id: str) -> None:
    web = {"Authorization": f"Bearer {om_web_token(om)}"}
    list_id = states(c, h)[todo_shop]["attributes"]["list_id"]
    async with websockets.connect(HA.replace("http", "ws", 1) + "/api/websocket", max_size=None) as ws:
        await ws.recv()
        await ws.send(json.dumps({"type": "auth", "access_token": token}))
        assert json.loads(await ws.recv())["type"] == "auth_ok"
        n = 0
        events: list[dict] = []

        async def ask(payload: dict, ok: bool = True) -> dict:
            nonlocal n
            n += 1
            await ws.send(json.dumps({"id": n, **payload}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), 10))
                if msg.get("type") == "event":
                    events.append(msg["event"])
                elif msg.get("id") == n:
                    assert msg["success"] is ok, msg
                    return msg.get("result") if ok else msg["error"]

        async def event(name: str) -> dict:
            end = time.time() + 10
            while time.time() < end:
                if found := next((e for e in events if e.get("event_type") == name), None):
                    events.remove(found)
                    return found["data"]
                try:
                    msg = json.loads(await asyncio.wait_for(ws.recv(), 1))
                    if msg.get("type") == "event":
                        events.append(msg["event"])
                except TimeoutError:
                    pass
            raise AssertionError(f"Brak zdarzenia: {name}")

        async def action(service: str, ok: bool = True, response: bool = True, **data) -> dict:
            r = await ask({"type": "call_service", "domain": "ourmatters", "service": service, "return_response": response,
                           "service_data": {"entity_id": todo_shop, **data}}, ok)
            return r["response"] if ok and response else r

        async def pantry() -> dict[str, dict]:
            r = await ask({"type": "ourmatters/products", "entry_id": entry_id, "list_id": list_id})
            return {p["name"]: p for p in r["products"]}

        async def until(pred, what: str):
            end = time.time() + 10
            while time.time() < end:
                if v := pred(await pantry()):
                    return v
                await asyncio.sleep(0.1)
            raise AssertionError(f"Nie doczekano się: {what}")

        for ev in ("ourmatters_product_stock_changed", "ourmatters_product_out_of_stock"):
            await ask({"type": "subscribe_events", "event_type": ev})

        # Akcje: zapis stałego produktu, odhaczenie, zużycie do zera
        r = await action("add_item", title="Tabletki do zmywarki", quantity=2, save_as_product=True)
        tabs = r["item"]["product_id"]
        assert tabs, r
        await until(lambda p: p.get("Tabletki do zmywarki"), "produkt po save_as_product")
        await action("complete_item", item="Tabletki do zmywarki")
        d = await event("ourmatters_product_stock_changed")
        assert (d["name"], d["old_stock"], d["new_stock"], d["entity_id"]) == ("Tabletki do zmywarki", 0, 2, todo_shop), d
        await action("adjust_stock", product="tabletki do zmywarki", delta=-1, response=False)
        assert not [e for e in events if e.get("event_type") == "ourmatters_product_out_of_stock"]
        await event("ourmatters_product_stock_changed")
        await action("adjust_stock", product=tabs, delta=-1)
        d = await event("ourmatters_product_out_of_stock")
        assert (d["product_id"], d["old_stock"], d["new_stock"]) == (tabs, 1, 0) and "ha:user:Tester" in d["actor"], d
        r = await action("get_products", out_of_stock=True)
        assert [p["name"] for p in r["products"]] == ["Tabletki do zmywarki"], r
        for bad in ({"product": "kawior", "delta": 1}, {"product": tabs}, {"product": tabs, "delta": 1, "stock": 1}):
            await action("adjust_stock", ok=False, response=False, **bad)
        sensor = next(k for k, s in states(c, h).items() if k.startswith("sensor.") and "lists" in s["attributes"]
                      and "Tabletki do zmywarki" in s["attributes"]["items"])
        assert states(c, h)[sensor]["state"] == "1"
        step(f"Magazyn: save_as_product, odhaczenie +2, adjust_stock, get_products, zdarzenia i {sensor}")

        # Automatyzacja: koniec zapasu dodaje produkt do listy
        await ask({"type": "call_service", "domain": "ourmatters", "service": "adjust_stock",
                   "service_data": {"entity_id": todo_shop, "product": tabs, "stock": 1}})
        r = c.post(f"{HA}/api/config/automation/config/magazyn_e2e", headers=h, json={
            "alias": "Skończyło się", "mode": "queued",
            "triggers": [{"trigger": "event", "event_type": "ourmatters_product_out_of_stock"}],
            "actions": [{"action": "ourmatters.add_item", "data": {"entity_id": "{{ trigger.event.data.entity_id }}",
                                                              "title": "{{ trigger.event.data.name }}", "skip_if_exists": True}}]})
        assert r.status_code == 200, r.text
        wait_for(lambda: any(k.startswith("automation.") for k in states(c, h)), what="automatyzacja")

        # Assist: „zużyłem tabletki do zmywarki”
        assist = Assist(c, h, entry_id)
        names = [t["name"] for t in assist.rpc("tools/list", {})["tools"]]
        assert "ourmatters_adjust_stock" in names and "ourmatters_get_products" in names, names
        r = assist.call("ourmatters_adjust_stock", product="tabletek do zmywarki", delta=-1)
        assert r.get("product") == "Tabletki do zmywarki" and (r["previous_stock"], r["stock"]) == (1, 0), r
        await until(lambda p: p["Tabletki do zmywarki"]["stock"] == 0, "stan na karcie po Assist")

        def listed() -> dict | None:
            rows = om.get(f"/api/lists/{list_id}/items", headers=web).json()
            return next((i for i in rows if i["product_id"] == tabs and i["status"] == "open"), None)

        item = wait_for(listed, what="pozycja dodana przez automatyzację")
        assert item["updated_by"].endswith("|ha:automation"), item
        step("Assist (odmieniona nazwa) zmienia stan na karcie, a automatyzacja dodaje skończony produkt do listy")

        # Karta: koszyk, stan, edycja, usuwanie
        r = await ask({"type": "ourmatters/product/create", "entry_id": entry_id, "list_id": list_id, "name": "Kawa ziarnista", "stock": 3})
        coffee = r["id"]
        assert (await ask({"type": "ourmatters/product/create", "entry_id": entry_id, "list_id": list_id, "name": "kawa  ZIARNISTA"}, False))["code"] == "conflict"
        await until(lambda p: p.get("Kawa ziarnista"), "nowy produkt z karty")
        buy = {"type": "ourmatters/product/buy", "entry_id": entry_id, "product_id": coffee}
        assert (await ask(buy))["item"]["quantity"] == 1
        r = await ask({**buy, "count": 2})
        assert r["changed"] and r["item"]["quantity"] == 3, r
        await ask({"type": "ourmatters/item/update", "entry_id": entry_id, "item_id": r["item"]["id"], "item": {"quantity": 1.5, "unit": "kg"}})
        r = await ask(buy)
        assert not r["changed"] and r["item"]["quantity"] == 1.5, r
        assert (await ask({"type": "ourmatters/product/stock", "entry_id": entry_id, "product_id": coffee, "delta": -5}))["stock"] == 0
        await ask({"type": "ourmatters/product/stock", "entry_id": entry_id, "product_id": coffee}, False)
        step("karta: nowy produkt, zajęta nazwa, koszyk ×1 → ×3, „1,5 kg” bez zmian, stan nie spada poniżej zera")

        # Encje number: wyłączone domyślnie, włączane w opcjach
        def numbers() -> dict[str, dict]:
            return {k: s for k, s in states(c, h).items() if k.startswith("number.")}

        assert not numbers(), numbers()
        flow = set_options(c, h, entry_id, {"admin_only_write": False, "product_lists": [list_id]})
        assert [f["name"] for f in flow["data_schema"]] == ["admin_only_write", "product_lists"], flow
        found = wait_for(lambda: (s := numbers()) and len(s) == 2 and s, what="encje number")
        entity = next(k for k, s in found.items() if s["attributes"]["product_id"] == coffee)
        await ask({"type": "call_service", "domain": "number", "service": "set_value", "target": {"entity_id": entity}, "service_data": {"value": 4}})
        await until(lambda p: p["Kawa ziarnista"]["stock"] == 4, "stan z encji number")
        await ask({"type": "ourmatters/product/update", "entry_id": entry_id, "product_id": coffee, "name": "Kawa"})
        wait_for(lambda: numbers()[entity]["attributes"]["friendly_name"].endswith("Kawa"), what="ta sama encja po zmianie nazwy")
        await ask({"type": "ourmatters/product/delete", "entry_id": entry_id, "product_id": coffee})
        wait_for(lambda: entity not in numbers() and len(numbers()) == 1, what="encja znika z produktem")
        set_options(c, h, entry_id, {"admin_only_write": False, "product_lists": []})
        wait_for(lambda: not numbers(), what="encje znikają po odznaczeniu listy")
        registry = await ask({"type": "config/entity_registry/list"})
        assert not [e for e in registry if e["platform"] == "ourmatters" and e["entity_id"].startswith("number.")]
        step(f"encje number: domyślnie brak, włączenie, {entity} = 4, zmiana nazwy, usunięcie, wyłączenie")


def main() -> None:
    # Nagłówek frontendu HA: bez integracji My z niego powstaje adres powrotu po logowaniu.
    c = httpx.Client(timeout=20, headers={"HA-Frontend-Base": HA})
    token = ha_onboard(c)
    h = {"Authorization": f"Bearer {token}"}
    om = om_session()
    entry_id = config_flow(c, h, om)

    st = wait_for(lambda: (s := states(c, h)) and [k for k in s if k.startswith("todo.") and "ourmatters" in k] and s, what="encje todo")
    todos = {k: v for k, v in st.items() if k.startswith("todo.") and "ourmatters" in k}
    sensors = {k: v["state"] for k, v in st.items() if k.startswith("sensor.") and "ourmatters" in k}
    step(f"encje: {sorted(todos)}; sensory: {sensors}")
    # Nowa przestrzeń ma też „Aptekę” i „Remont”, na których kategorie są wyłączone.
    todo_shop = next(k for k in todos if k.endswith("_spozywcze"))
    todo_tasks = next(k for k, v in todos.items() if v["attributes"].get("list_type") == "todo")

    asyncio.run(ha_ws(token, om, c, h, todo_shop, todo_tasks, entry_id))
    asyncio.run(ha_pantry(token, om, c, h, todo_shop, entry_id))

    r = c.get(f"{HA}/ourmatters_static/ourmatters-card.js")
    if r.status_code == 200:
        assert "ourmatters-card" in r.text
        step(f"karta serwowana: /ourmatters_static/ourmatters-card.js ({len(r.content) // 1024} KB)")
    else:
        print(f"! karta niedostępna ({r.status_code})")
    print("OK")


if __name__ == "__main__":
    main()
