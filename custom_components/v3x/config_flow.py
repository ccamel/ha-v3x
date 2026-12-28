"""Configuration flow for V3X."""

from typing import TYPE_CHECKING, Any, override

import probatio as vol
from homeassistant.config_entries import (
    SOURCE_REAUTH,
    SOURCE_RECONFIGURE,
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

if TYPE_CHECKING:
    from collections.abc import Mapping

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
        return await self._async_account_step("user", user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the service URL or credentials of an existing account."""
        return await self._async_account_step(
            "reconfigure", user_input, self._get_reconfigure_entry()
        )

    async def async_step_reauth(
        self, _entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start recovery without using the entry data as form input."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Request a replacement key for the configured destination only."""
        return await self._async_account_step(
            "reauth_confirm", user_input, self._get_reauth_entry()
        )

    async def _async_account_step(
        self,
        step_id: str,
        user_input: dict[str, Any] | None,
        entry: ConfigEntry | None = None,
    ) -> ConfigFlowResult:
        """Validate the destination before selecting credentials for it."""
        url: str = entry.data[CONF_URL] if entry else ""
        current_url = normalize_base_url(url) if entry else None
        if self.source == SOURCE_REAUTH and current_url is None:
            return self.async_abort(reason="invalid_url")

        if user_input is None:
            return self._show_account_form(step_id, url if current_url else None, {})

        destination = current_url
        if self.source != SOURCE_REAUTH:
            url = user_input[CONF_URL]
            destination = normalize_base_url(url)
        if destination is None:
            return self._show_account_form(step_id, None, {CONF_URL: "invalid_url"})

        key = user_input.get(CONF_API_KEY, "")
        if self.source == SOURCE_RECONFIGURE and not key and entry:
            if destination != current_url:
                return self._show_account_form(
                    step_id, url, {CONF_API_KEY: "key_required_for_url"}
                )
            key = entry.data[CONF_API_KEY]
        if not valid_api_key(key):
            return self._show_account_form(
                step_id, url, {CONF_API_KEY: "invalid_api_key"}
            )

        return await self._async_save_account(step_id, url, key, entry)

    def _show_account_form(
        self, step_id: str, url: str | None, errors: dict[str, str]
    ) -> ConfigFlowResult:
        """Only a validated URL may be prefilled, never a key."""
        fields: dict[vol.Marker, Any] = {}
        if self.source != SOURCE_REAUTH:
            fields[vol.Required(CONF_URL, default=url or vol.UNDEFINED)] = str
        marker = vol.Optional if self.source == SOURCE_RECONFIGURE else vol.Required
        fields[marker(vol.Secret(CONF_API_KEY))] = _API_KEY
        return self.async_show_form(
            step_id=step_id, data_schema=vol.Schema(fields), errors=errors
        )

    async def _async_save_account(
        self, step_id: str, url: str, key: str, entry: ConfigEntry | None
    ) -> ConfigFlowResult:
        """Bind credentials to the authenticated profile, never to the URL."""
        client = V3xClient(async_get_clientsession(self.hass), url, key)
        try:
            profile = await client.async_get_profile()
        except V3xAuthError:
            return self._show_account_form(step_id, url, {"base": "invalid_auth"})
        except V3xConnectionError:
            return self._show_account_form(step_id, url, {"base": "cannot_connect"})
        except V3xRateLimitError:
            return self._show_account_form(step_id, url, {"base": "rate_limited"})
        except V3xResponseError:
            return self._show_account_form(step_id, url, {"base": "invalid_response"})
        await self.async_set_unique_id(profile.id)
        data = {CONF_URL: url, CONF_API_KEY: key}
        if entry is None:
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=profile.username, data=data)

        self._abort_if_unique_id_mismatch()
        return self.async_update_reload_and_abort(
            entry,
            title=profile.username,
            data_updates=data,
            reason=(
                "reauth_successful"
                if self.source == SOURCE_REAUTH
                else "reconfigure_successful"
            ),
        )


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
