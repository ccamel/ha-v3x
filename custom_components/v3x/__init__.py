"""V3X integration for Home Assistant."""

from typing import TYPE_CHECKING

from homeassistant.const import CONF_API_KEY, CONF_URL, Platform
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryError

from .connection import normalize_base_url, valid_api_key
from .const import DOMAIN
from .coordinator import V3xCoordinator

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.typing import ConfigType

_PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]


async def async_setup(_hass: HomeAssistant, _config: ConfigType) -> bool:
    """Set up the V3X integration."""
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up an account and its entities."""
    # Older entries could contain destinations that are no longer safe to use.
    if normalize_base_url(entry.data[CONF_URL]) is None:
        raise ConfigEntryError(translation_domain=DOMAIN, translation_key="invalid_url")
    if not valid_api_key(entry.data[CONF_API_KEY]):
        raise ConfigEntryAuthFailed(
            translation_domain=DOMAIN, translation_key="invalid_api_key"
        )
    coordinator = V3xCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, _PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload an account and its entities."""
    return await hass.config_entries.async_unload_platforms(entry, _PLATFORMS)
