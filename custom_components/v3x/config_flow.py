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
from .const import (
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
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
        """Validate the account and create its config entry."""
        errors: dict[str, str] = {}
        if user_input is not None:
            client = V3xClient(
                async_get_clientsession(self.hass),
                user_input[CONF_URL],
                user_input[CONF_API_KEY],
            )
            try:
                profile = await client.async_get_profile()
            except V3xAuthError:
                errors["base"] = "invalid_auth"
            except V3xConnectionError:
                errors["base"] = "cannot_connect"
            except V3xRateLimitError:
                errors["base"] = "rate_limited"
            except V3xResponseError:
                errors["base"] = "invalid_response"
            else:
                await self.async_set_unique_id(profile.id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=profile.username, data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_URL): str,
                    vol.Required(CONF_API_KEY): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.PASSWORD)
                    ),
                }
            ),
            errors=errors,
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
