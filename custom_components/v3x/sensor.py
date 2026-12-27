"""Sharing ratio sensor for V3X accounts."""

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import V3xCoordinator

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback


async def async_setup_entry(
    _hass: HomeAssistant,
    entry: ConfigEntry[V3xCoordinator],
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the account's sharing ratio sensor."""
    async_add_entities([SharingRatioSensor(entry.runtime_data)])


class SharingRatioSensor(CoordinatorEntity[V3xCoordinator], SensorEntity):
    """Expose the account's unrounded sharing ratio."""

    _attr_has_entity_name = True
    _attr_translation_key = "sharing_ratio"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 3

    def __init__(self, coordinator: V3xCoordinator) -> None:
        """Bind the sensor to the stable account identifier."""
        super().__init__(coordinator)
        account = coordinator.data
        self._attr_unique_id = f"{account.id}_sharing_ratio"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, account.id)},
            name=account.username,
            manufacturer="V3X",
        )

    @property
    def native_value(self) -> float | None:
        """Return the ratio, or unknown if null."""
        return self.coordinator.data.ratio
