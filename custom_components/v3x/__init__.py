"""V3X integration for Home Assistant."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.typing import ConfigType


async def async_setup(_hass: HomeAssistant, _config: ConfigType) -> bool:
    """Set up the V3X integration without external services."""
    return True
