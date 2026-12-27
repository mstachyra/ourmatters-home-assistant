"""Klient REST i WebSocket API OurMatters."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any
import uuid

import aiohttp

from .const import ACTOR_HEADER

_LOGGER = logging.getLogger(__name__)


class ApiError(Exception):
    """Błąd odpowiedzi API."""

    def __init__(self, status: int, message: str, body: Any = None) -> None:
        super().__init__(f"{status}: {message}")
        self.status = status
        self.message = message
        self.body = body


class AuthError(ApiError):
    """Token odrzucony (401) – potrzebne ponowne logowanie."""


class OurMattersApi:
    """Cienki klient REST. Token dostarcza callback (OAuth2Session HA odświeża go sam)."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        base_url: str,
        token_getter: Callable[[], Awaitable[str]],
        verify_ssl: bool = True,
    ) -> None:
        self._session = session
        self.base_url = base_url.rstrip("/")
        self._token = token_getter
        self._ssl = None if verify_ssl else False

    async def request(self, method: str, path: str, *, actor: str | None = None, version: int | None = None, **kwargs: Any) -> Any:
        headers = {"Authorization": f"Bearer {await self._token()}"}
        if actor:
            headers[ACTOR_HEADER] = actor
        if version is not None:
            headers["If-Match"] = f'"{version}"'
        if self._ssl is not None:
            kwargs["ssl"] = self._ssl
        try:
            async with self._session.request(
                method, f"{self.base_url}{path}", headers=headers, timeout=aiohttp.ClientTimeout(total=15), **kwargs
            ) as resp:
                if resp.status == 204:
                    return None
                try:
                    data = await resp.json(content_type=None)
                except (json.JSONDecodeError, aiohttp.ContentTypeError):
                    data = None
                if resp.status >= 400:
                    detail = data.get("detail") if isinstance(data, dict) else None
                    if isinstance(detail, list):
                        detail = "; ".join(str(d.get("msg")) for d in detail)
                    cls = AuthError if resp.status == 401 else ApiError
                    raise cls(resp.status, str(detail or resp.reason), data)
                return data
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise ApiError(0, f"Brak połączenia z OurMatters: {err.__class__.__name__}") from err

    # --- Odczyt ---

    async def me(self) -> dict:
        return await self.request("GET", "/api/me")

    async def spaces(self) -> list[dict]:
        return await self.request("GET", "/api/spaces")

    async def lists(self, space_id: str) -> list[dict]:
        return await self.request("GET", f"/api/spaces/{space_id}/lists")

    async def items(self, list_id: str) -> list[dict]:
        return await self.request("GET", f"/api/lists/{list_id}/items")

    async def products(self, list_id: str) -> list[dict]:
        """Stałe produkty listy zakupów (Magazyn). Starszy serwer ich nie zna: wtedy lista jest pusta."""
        try:
            return await self.request("GET", f"/api/lists/{list_id}/products")
        except ApiError as err:
            if err.status == 404:
                return []
            raise

    async def categories(self, space_id: str) -> list[dict]:
        return await self.request("GET", f"/api/spaces/{space_id}/categories")

    async def stores(self, space_id: str) -> list[dict]:
        return await self.request("GET", f"/api/spaces/{space_id}/stores")

    async def members(self, space_id: str) -> list[dict]:
        return await self.request("GET", f"/api/spaces/{space_id}/members")

    # --- Zapis ---

    async def create_item(self, list_id: str, data: dict, actor: str | None = None) -> dict:
        return await self.request("POST", f"/api/lists/{list_id}/items", json=data, actor=actor)

    async def update_item(self, item_id: str, data: dict, actor: str | None = None, version: int | None = None) -> dict:
        return await self.request("PATCH", f"/api/items/{item_id}", json=data, actor=actor, version=version)

    async def delete_item(self, item_id: str, actor: str | None = None) -> None:
        await self.request("DELETE", f"/api/items/{item_id}", actor=actor)

    async def reorder_items(self, list_id: str, ids: list[str], actor: str | None = None) -> list[dict]:
        return await self.request("PUT", f"/api/lists/{list_id}/items/order", json={"ids": ids}, actor=actor)

    async def create_list(self, space_id: str, data: dict, actor: str | None = None) -> dict:
        return await self.request("POST", f"/api/spaces/{space_id}/lists", json=data, actor=actor)

    async def update_list(self, list_id: str, data: dict, actor: str | None = None) -> dict:
        return await self.request("PATCH", f"/api/lists/{list_id}", json=data, actor=actor)

    async def create_product(self, list_id: str, data: dict, actor: str | None = None) -> dict:
        return await self.request("POST", f"/api/lists/{list_id}/products", json=data, actor=actor)

    async def update_product(self, product_id: str, data: dict, actor: str | None = None) -> dict:
        return await self.request("PATCH", f"/api/products/{product_id}", json=data, actor=actor)

    async def delete_product(self, product_id: str, actor: str | None = None) -> None:
        await self.request("DELETE", f"/api/products/{product_id}", actor=actor)

    async def change_stock(self, product_id: str, change: dict, actor: str | None = None) -> dict:
        """`change`: {"delta": -1} albo {"set": 3}. Stałe `id` sprawia, że ponowienie nie policzy zmiany drugi raz."""
        body = {"id": str(uuid.uuid4()), **change}
        try:
            return await self.request("POST", f"/api/products/{product_id}/stock", json=body, actor=actor)
        except ApiError as err:
            if err.status != 0:
                raise
            return await self.request("POST", f"/api/products/{product_id}/stock", json=body, actor=actor)

    # --- Zdarzenia na żywo ---

    async def listen(
        self,
        since: Callable[[], int | None],
        on_message: Callable[[dict], Awaitable[None]],
        on_connected: Callable[[bool], Awaitable[None]],
    ) -> None:
        """Utrzymuje WebSocket /ws z ponownym łączeniem. Kończy się tylko przez anulowanie zadania."""
        ws_url = self.base_url.replace("https://", "wss://", 1).replace("http://", "ws://", 1) + "/ws"
        delay = 1.0
        while True:
            try:
                token = await self._token()
                async with self._session.ws_connect(ws_url, heartbeat=30, ssl=self._ssl if self._ssl is not None else True) as ws:
                    await ws.send_json({"type": "auth", "token": token, "since": since()})
                    async for msg in ws:
                        if msg.type != aiohttp.WSMsgType.TEXT:
                            break
                        data = json.loads(msg.data)
                        if data.get("type") == "ready":
                            delay = 1.0
                            await on_connected(True)
                        elif data.get("type") in ("event", "resync"):
                            await on_message(data)
                    code = ws.close_code
                await on_connected(False)
                if code == 4001:
                    # Token wygasł – od razu ponownie (OAuth2Session odświeży token).
                    continue
            except asyncio.CancelledError:
                raise
            except AuthError:
                await on_connected(False)
            except Exception as err:  # noqa: BLE001 – połączenie ma przetrwać każdy błąd
                _LOGGER.debug("WebSocket OurMatters rozłączony: %s", err)
                await on_connected(False)
            await asyncio.sleep(delay)
            delay = min(delay * 2, 60)
