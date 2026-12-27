"""Coordinate updates of a V3X account profile."""

import logging
from datetime import timedelta
from typing import TYPE_CHECKING, override

from homeassistant.const import CONF_API_KEY, CONF_URL
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    Profile,
    V3xAuthError,
    V3xClient,
    V3xConnectionError,
    V3xRateLimitError,
    V3xResponseError,
)
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


class V3xCoordinator(DataUpdateCoordinator[Profile]):
    """Fetch one account and ensure its identity does not change."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the coordinator for an account."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                minutes=entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            ),
        )
        self._entry = entry
        self._retry_not_before = 0.0
        self._client = V3xClient(
            async_get_clientsession(hass),
            entry.data[CONF_URL],
            entry.data[CONF_API_KEY],
        )

    @override
    async def _async_update_data(self) -> Profile:
        """Fetch a profile, translating API errors into Home Assistant errors."""
        remaining = self._retry_not_before - self.hass.loop.time()
        if remaining > 0:
            message = "V3X API rate limit reached"
            raise UpdateFailed(message, retry_after=remaining)
        try:
            profile = await self._client.async_get_profile()
        except V3xAuthError as err:
            message = "V3X API rejected credentials"
            raise ConfigEntryAuthFailed(message) from err
        except V3xRateLimitError as err:
            self._retry_not_before = self.hass.loop.time() + err.retry_after
            message = "V3X API rate limit reached"
            raise UpdateFailed(message, retry_after=err.retry_after) from err
        except (V3xConnectionError, V3xResponseError) as err:
            message = "Could not update V3X account"
            raise UpdateFailed(message) from err
        if profile.id != self._entry.unique_id:
            message = "V3X API returned a different account"
            raise UpdateFailed(message)
        return profile
