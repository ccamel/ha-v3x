"""Sharing statistics for V3X accounts."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfInformation, UnitOfTime
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import V3xCoordinator

if TYPE_CHECKING:
    from collections.abc import Callable

    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from .api import Profile


@dataclass(frozen=True, kw_only=True)
class V3xSensorDescription(SensorEntityDescription):
    """Describe a statistic read directly from the account profile."""

    value_fn: Callable[[Profile], int | float | None]


def _transfer_description(
    key: str,
    value_fn: Callable[[Profile], int],
    state_class: SensorStateClass = SensorStateClass.TOTAL_INCREASING,
) -> V3xSensorDescription:
    """Describe a byte count and let Home Assistant handle display conversion."""
    return V3xSensorDescription(
        key=key,
        translation_key=key,
        value_fn=value_fn,
        device_class=SensorDeviceClass.DATA_SIZE,
        native_unit_of_measurement=UnitOfInformation.BYTES,
        suggested_unit_of_measurement=UnitOfInformation.GIBIBYTES,
        suggested_display_precision=2,
        state_class=state_class,
    )


_SENSORS = (
    V3xSensorDescription(
        key="sharing_ratio",
        translation_key="sharing_ratio",
        value_fn=lambda profile: profile.ratio,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
    ),
    _transfer_description("uploaded", lambda profile: profile.uploaded),
    _transfer_description("downloaded", lambda profile: profile.downloaded),
    _transfer_description("downloaded_real", lambda profile: profile.downloaded_real),
    _transfer_description(
        "buffer", lambda profile: profile.buffer, SensorStateClass.MEASUREMENT
    ),
    V3xSensorDescription(
        key="seeding",
        translation_key="seeding",
        value_fn=lambda profile: profile.seeding,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    V3xSensorDescription(
        key="leeching",
        translation_key="leeching",
        value_fn=lambda profile: profile.leeching,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    V3xSensorDescription(
        key="seed_time",
        translation_key="seed_time",
        value_fn=lambda profile: profile.seed_time_seconds,
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.DAYS,
        suggested_display_precision=2,
        state_class=SensorStateClass.TOTAL,
    ),
)


async def async_setup_entry(
    _hass: HomeAssistant,
    entry: ConfigEntry[V3xCoordinator],
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up all statistics from the account's coordinated profile."""
    async_add_entities(
        V3xSensor(entry.runtime_data, description) for description in _SENSORS
    )


class V3xSensor(CoordinatorEntity[V3xCoordinator], SensorEntity):
    """Expose one statistic on the account device."""

    _attr_has_entity_name = True
    entity_description: V3xSensorDescription

    def __init__(
        self, coordinator: V3xCoordinator, description: V3xSensorDescription
    ) -> None:
        """Bind the sensor to the stable account identifier."""
        super().__init__(coordinator)
        self.entity_description = description
        account = coordinator.data
        self._attr_unique_id = f"{account.id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, account.id)},
            name=account.username,
            manufacturer="V3X",
        )

    @property
    def native_value(self) -> int | float | None:
        """Return the unrounded profile value, or unknown for a null ratio."""
        return self.entity_description.value_fn(self.coordinator.data)
