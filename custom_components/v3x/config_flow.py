"""Configuration flow for V3X."""

from typing import Any, override

import probatio as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_API_KEY, CONF_URL
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    V3xAuthError,
    V3xClient,
    V3xConnectionError,
    V3xRateLimitError,
    V3xResponseError,
)
from .connection import normalize_base_url, valid_api_key
from .const import (
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)

_API_KEY = TextSelector(
    TextSelectorConfig(type=TextSelectorType.PASSWORD, autocomplete="new-password")
)


class V3xConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up a V3X account."""

    VERSION = 1

    @staticmethod
    @callback
    @override
    def async_get_options_flow(config_entry: ConfigEntry) -> V3xOptionsFlow:
        """Return the options flow for an account."""
        return V3xOptionsFlow()

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Connect a new account."""
        if user_input is None:
            return self._show_account_form(None, {})

        url = user_input[CONF_URL]
        if normalize_base_url(url) is None:
            return self._show_account_form(None, {CONF_URL: "invalid_url"})

        key = user_input[CONF_API_KEY]
        if not valid_api_key(key):
            return self._show_account_form(url, {CONF_API_KEY: "invalid_api_key"})

        return await self._async_save_account(url, key)

    def _show_account_form(
        self, url: str | None, errors: dict[str, str]
    ) -> ConfigFlowResult:
        """Only a validated URL may be prefilled, never a key."""
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_URL, default=url or vol.UNDEFINED): str,
                    vol.Required(vol.Secret(CONF_API_KEY)): _API_KEY,
                }
            ),
            errors=errors,
        )

    async def _async_save_account(self, url: str, key: str) -> ConfigFlowResult:
        """Bind credentials to the authenticated profile, never to the URL."""
        client = V3xClient(async_get_clientsession(self.hass), url, key)
        try:
            profile = await client.async_get_profile()
        except V3xAuthError:
            return self._show_account_form(url, {"base": "invalid_auth"})
        except V3xConnectionError:
            return self._show_account_form(url, {"base": "cannot_connect"})
        except V3xRateLimitError:
            return self._show_account_form(url, {"base": "rate_limited"})
        except V3xResponseError:
            return self._show_account_form(url, {"base": "invalid_response"})
        await self.async_set_unique_id(profile.id)
        data = {CONF_URL: url, CONF_API_KEY: key}
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=profile.username, data=data)


class V3xOptionsFlow(OptionsFlowWithReload):
    """Configure account polling."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Set the polling interval in minutes."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL,
                        default=self.config_entry.options.get(
                            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
                        ),
                    ): vol.All(
                        int, vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)
                    ),
                }
            ),
        )
