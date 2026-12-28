"""Coordinate updates of a V3X account profile."""

import logging
from datetime import timedelta
from typing import TYPE_CHECKING, override

from homeassistant.const import CONF_API_KEY, CONF_URL
from homeassistant.core import callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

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
    from datetime import datetime

    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


class V3xConnectionUpdateFailed(UpdateFailed):
    """A profile update failed because the service could not be reached."""


class V3xResponseUpdateFailed(UpdateFailed):
    """A profile update returned invalid or unexpected data."""


class V3xRateLimitUpdateFailed(UpdateFailed):
    """A profile update was deferred by rate limiting."""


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
        self._pending_poll: datetime | None = None
        self._retry_not_before = 0.0
        self._client = V3xClient(
            async_get_clientsession(hass),
            entry.data[CONF_URL],
            entry.data[CONF_API_KEY],
        )

    @property
    def rate_limit_active(self) -> bool:
        """Return whether the server's retry deadline is still active."""
        return self._retry_not_before > self.hass.loop.time()

    @callback
    @override
    def _schedule_refresh(self) -> None:
        """Schedule the rate-limit deadline, expiration, or regular poll."""
        if self._retry_not_before > self.hass.loop.time():
            self._retry_after = None
            if self._entry.pref_disable_polling:
                return
            self._async_unsub_refresh()
            self._unsub_refresh = self.hass.loop.call_at(
                self._retry_not_before, self._handle_rate_limit_deadline
            ).cancel
            return
        if not self.last_update_success or not self.update_interval:
            super()._schedule_refresh()
            return
        if self._entry.pref_disable_polling:
            return

        now = dt_util.utcnow()
        if self._pending_poll is not None and self._pending_poll <= now:
            self._pending_poll = None

        deadline = self._pending_poll
        for active, until in (
            (self.data.freeleech, self.data.freeleech_until),
            (self.data.global_freeleech, self.data.global_freeleech_until),
        ):
            if not active or until is None or until <= now:
                continue
            if deadline is None or until < deadline:
                deadline = until

        if deadline is None or deadline - now > self.update_interval:
            super()._schedule_refresh()
            return

        # Use the coordinator's single timer so refreshes and unload cancel it.
        if self._pending_poll is None:
            self._pending_poll = now + self.update_interval
        self._async_unsub_refresh()
        self._unsub_refresh = async_track_point_in_utc_time(
            self.hass, self._handle_refresh_interval, deadline
        )

    @callback
    def _handle_rate_limit_deadline(self) -> None:
        """Run the single scheduled retry when the account's deadline arrives."""
        self._entry.async_create_background_task(
            self.hass,
            self._handle_refresh_interval(),
            name=f"{self.name} - {self._entry.title} - rate limit retry",
            eager_start=True,
        )

    @override
    async def _async_update_data(self) -> Profile:
        """Fetch a profile, translating API errors into Home Assistant errors."""
        remaining = self._retry_not_before - self.hass.loop.time()
        if remaining > 0:
            message = "V3X API rate limit reached"
            raise V3xRateLimitUpdateFailed(message, retry_after=remaining)
        self._retry_not_before = 0.0
        try:
            profile = await self._client.async_get_profile()
        except V3xAuthError as err:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="invalid_api_key"
            ) from err
        except V3xRateLimitError as err:
            self._retry_not_before = self.hass.loop.time() + err.retry_after
            self._pending_poll = None
            message = "V3X API rate limit reached"
            raise V3xRateLimitUpdateFailed(
                message, retry_after=err.retry_after
            ) from err
        except V3xConnectionError:
            # Home Assistant logs chained exceptions, including transport details.
            message = "Could not update V3X account"
            raise V3xConnectionUpdateFailed(message) from None
        except V3xResponseError:
            message = "Could not update V3X account"
            raise V3xResponseUpdateFailed(message) from None
        if profile.id != self._entry.unique_id:
            message = "V3X API returned a different account"
            raise V3xResponseUpdateFailed(message)
        return profile
