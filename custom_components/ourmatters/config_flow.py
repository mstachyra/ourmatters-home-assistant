"""Konfiguracja: adres serwera → logowanie OAuth2 (PKCE) → wybór przestrzeni."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any, override

import aiohttp

try:  # HA 2026+ używa probatio (zgodne z voluptuous)
    import probatio as vol
except ImportError:  # pragma: no cover
    import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import config_entry_oauth2_flow, selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import oauth
from .api import ApiError, OurMattersApi
from .const import (
    CONF_ADMIN_ONLY_WRITE,
    CONF_PRODUCT_LISTS,
    CONF_SPACE_ID,
    CONF_SPACE_NAME,
    CONF_URL,
    CONF_USER_ID,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


def normalize_url(raw: str) -> str:
    url = raw.strip().rstrip("/")
    if not url.startswith(("http://", "https://")):
        url = "http://" + url
    return url


class OurMattersConfigFlow(config_entry_oauth2_flow.AbstractOAuth2FlowHandler, domain=DOMAIN):
    """Konfiguracja integracji OurMatters."""

    DOMAIN = DOMAIN
    VERSION = 1

    def __init__(self) -> None:
        super().__init__()
        self._url: str | None = None
        self._token_data: dict | None = None
        self._user: dict | None = None
        self._spaces: list[dict] = []

    @property
    @override
    def logger(self) -> logging.Logger:
        return _LOGGER

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return OurMattersOptionsFlow()

    async def _check_server(self, url: str) -> str | None:
        """Zwraca kod błędu albo None, jeśli pod adresem działa serwer OurMatters."""
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(f"{url}/.well-known/oauth-authorization-server", timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    return "invalid_server"
                meta = await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError):
            return "cannot_connect"
        if "S256" not in meta.get("code_challenge_methods_supported", []) or "authorization_endpoint" not in meta:
            return "invalid_server"
        return None

    @override
    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            url = normalize_url(user_input[CONF_URL])
            if (error := await self._check_server(url)) is None:
                self._url = url
                impl = oauth.async_register(self.hass, url)
                return await self.async_step_pick_implementation({"implementation": impl.domain})
            errors["base"] = error
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_URL, default=(user_input or {}).get(CONF_URL, "http://")): str}),
            errors=errors,
            # hassfest nie pozwala na adresy URL w tłumaczeniach.
            description_placeholders={"example_lan": "http://tasks.lan:8128", "example_public": "https://tasks.example.com"},
        )

    @override
    async def async_oauth_create_entry(self, data: dict) -> ConfigFlowResult:
        token = data["token"]["access_token"]

        async def _token() -> str:
            return token

        api = OurMattersApi(async_get_clientsession(self.hass), self._url or "", _token)
        try:
            self._user = await api.me()
            self._spaces = await api.spaces()
        except ApiError as err:
            _LOGGER.error("Nie udało się pobrać danych konta OurMatters: %s", err)
            return self.async_abort(reason="cannot_connect")
        self._token_data = data

        if self.source == "reauth":
            entry = self._get_reauth_entry()
            if entry.data[CONF_USER_ID] != self._user["id"]:
                return self.async_abort(reason="wrong_account")
            return self.async_update_reload_and_abort(entry, data_updates=data)

        if not self._spaces:
            return self.async_abort(reason="no_spaces")
        if len(self._spaces) == 1:
            return await self._create(self._spaces[0])
        return await self.async_step_space()

    async def async_step_space(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            space = next(s for s in self._spaces if s["id"] == user_input[CONF_SPACE_ID])
            return await self._create(space)
        return self.async_show_form(
            step_id="space",
            data_schema=vol.Schema(
                {vol.Required(CONF_SPACE_ID): vol.In({s["id"]: f"{s['name']} ({s['role']})" for s in self._spaces})}
            ),
        )

    async def _create(self, space: dict) -> ConfigFlowResult:
        assert self._user is not None and self._token_data is not None
        await self.async_set_unique_id(f"{self._user['id']}_{space['id']}")
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=f"{space['name']} ({self._user['display_name']})",
            data={
                **self._token_data,
                CONF_URL: self._url,
                CONF_SPACE_ID: space["id"],
                CONF_SPACE_NAME: space["name"],
                CONF_USER_ID: self._user["id"],
            },
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        self._url = entry_data[CONF_URL]
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is None:
            return self.async_show_form(step_id="reauth_confirm", description_placeholders={"url": self._url or ""})
        impl = oauth.async_register(self.hass, self._url or "")
        return await self.async_step_pick_implementation({"implementation": impl.domain})


class OurMattersOptionsFlow(OptionsFlow):
    """Opcje: kto może edytować listy z karty i których list produkty są encjami."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        options = self.config_entry.options
        if user_input is not None:
            return self.async_create_entry(data={**options, **user_input})
        schema: dict = {vol.Required(CONF_ADMIN_ONLY_WRITE, default=options.get(CONF_ADMIN_ONLY_WRITE, False)): bool}
        # Bez połączenia nazwy list są nieznane: pole znika, a dotychczasowy wybór zostaje.
        if (runtime := getattr(self.config_entry, "runtime_data", None)) is not None:
            shopping = [lst for lst in runtime.coordinator.data.lists.values() if lst["type"] == "shopping"]
            ids = {lst["id"] for lst in shopping}
            schema[vol.Optional(CONF_PRODUCT_LISTS, default=[i for i in options.get(CONF_PRODUCT_LISTS, []) if i in ids])] = (
                selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[selector.SelectOptionDict(value=lst["id"], label=lst["name"]) for lst in shopping],
                        multiple=True,
                        mode=selector.SelectSelectorMode.LIST,
                    )
                )
            )
        return self.async_show_form(step_id="init", data_schema=vol.Schema(schema))
