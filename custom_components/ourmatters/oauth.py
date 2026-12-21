"""Implementacja OAuth2 dla serwera OurMatters o adresie podanym przez użytkownika."""

from __future__ import annotations

import hashlib
from typing import override

from yarl import URL

from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_entry_oauth2_flow

from .const import DOMAIN, OAUTH_CLIENT_ID, OAUTH_SCOPES


def implementation_key(url: str) -> str:
    """Każdy serwer ma osobną implementację (klucz zapisany w config entry)."""
    return f"{DOMAIN}_{hashlib.sha256(url.encode()).hexdigest()[:12]}"


class OurMattersOAuth2Implementation(config_entry_oauth2_flow.LocalOAuth2ImplementationWithPkce):
    """Authorization Code + PKCE z wbudowanym klientem publicznym `ourmatters-home-assistant`.

    application_credentials nie pasuje tutaj, bo adres serwera autoryzacji zależy od instalacji.
    """

    def __init__(self, hass: HomeAssistant, url: str) -> None:
        self.url = url.rstrip("/")
        super().__init__(
            hass,
            implementation_key(self.url),
            OAUTH_CLIENT_ID,
            authorize_url=f"{self.url}/oauth/authorize",
            token_url=f"{self.url}/oauth/token",
        )

    @property
    @override
    def name(self) -> str:
        return f"OurMatters ({URL(self.url).host})"

    @property
    @override
    def extra_authorize_data(self) -> dict:
        data: dict = {"scope": " ".join(OAUTH_SCOPES)}
        data.update(super().extra_authorize_data)
        return data


def async_register(hass: HomeAssistant, url: str) -> OurMattersOAuth2Implementation:
    impl = OurMattersOAuth2Implementation(hass, url)
    config_entry_oauth2_flow.async_register_implementation(hass, DOMAIN, impl)
    return impl
