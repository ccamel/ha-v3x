"""Privacy-preserving diagnostics for V3X configuration entries."""

from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.loader import async_get_integration

from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN
from .coordinator import (
    V3xConnectionUpdateFailed,
    V3xRateLimitUpdateFailed,
    V3xResponseUpdateFailed,
)

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

    from .coordinator import V3xCoordinator


def _failure_category(coordinator: V3xCoordinator) -> str | None:
    """Classify the last failed update without exposing its exception."""
    if coordinator.last_update_success:
        return None
    error = coordinator.last_exception
    if isinstance(error, ConfigEntryAuthFailed):
        return "authentication"
    if isinstance(error, V3xConnectionUpdateFailed):
        return "connection"
    if isinstance(error, V3xRateLimitUpdateFailed):
        return "rate_limit"
    if isinstance(error, V3xResponseUpdateFailed):
        return "invalid_response"
    return "unknown"


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return only approved operational data, without contacting the API."""
    integration = await async_get_integration(hass, DOMAIN)
    coordinator: V3xCoordinator | None = getattr(entry, "runtime_data", None)
    return {
        "integration_version": integration.version,
        "polling_interval_minutes": entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
        ),
        "entry_state": entry.state.value,
        "coordinator_update_success": (
            coordinator.last_update_success if coordinator is not None else None
        ),
        "profile_available": coordinator.data is not None if coordinator else None,
        "last_update_failure_category": (
            _failure_category(coordinator) if coordinator is not None else None
        ),
        "rate_limit_active": coordinator.rate_limit_active if coordinator else None,
    }
