"""Sensors for V3X account profiles."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfInformation, UnitOfTime

from .api import RatioStatus
from .entity import V3xEntity

if TYPE_CHECKING:
    from collections.abc import Callable
    from datetime import date, datetime

    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from .api import Profile
    from .coordinator import V3xCoordinator


@dataclass(frozen=True, kw_only=True)
class V3xSensorDescription(SensorEntityDescription):
    """Describe a value read directly from the account profile."""

    value_fn: Callable[[Profile], int | float | str | date | datetime | None]


def _diagnostic(
    key: str,
    value_fn: Callable[[Profile], str | date | datetime | None],
    device_class: SensorDeviceClass | None = None,
) -> V3xSensorDescription:
    """Describe account information shown in the device's diagnostics."""
    return V3xSensorDescription(
        key=key,
        translation_key=key,
        value_fn=value_fn,
        device_class=device_class,
        entity_category=EntityCategory.DIAGNOSTIC,
    )


def _transfer_description(
    key: str,
    value_fn: Callable[[Profile], int],
    state_class: SensorStateClass = SensorStateClass.TOTAL,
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


def _measurement(
    key: str,
    value_fn: Callable[[Profile], int | float | None],
    *,
    unit: str | None = None,
    precision: int = 0,
) -> V3xSensorDescription:
    """Describe a current account value with its suggested display precision."""
    return V3xSensorDescription(
        key=key,
        translation_key=key,
        value_fn=value_fn,
        native_unit_of_measurement=unit,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=precision,
    )


def _threshold(
    key: str, value_fn: Callable[[Profile], float], *, precision: int = 0
) -> V3xSensorDescription:
    """Describe a server limit without recording measurement statistics."""
    return V3xSensorDescription(
        key=key,
        translation_key=key,
        value_fn=value_fn,
        suggested_display_precision=precision,
    )


_SENSORS = (
    _diagnostic("role", lambda profile: profile.role),
    _diagnostic(
        "created_at", lambda profile: profile.created_at, SensorDeviceClass.TIMESTAMP
    ),
    _diagnostic(
        "last_login_at",
        lambda profile: profile.last_login_at,
        SensorDeviceClass.TIMESTAMP,
    ),
    _diagnostic(
        "last_visit_day", lambda profile: profile.last_visit_day, SensorDeviceClass.DATE
    ),
    _measurement("sharing_ratio", lambda profile: profile.ratio, precision=3),
    _transfer_description("uploaded", lambda profile: profile.uploaded),
    _transfer_description("downloaded", lambda profile: profile.downloaded),
    _transfer_description("downloaded_real", lambda profile: profile.downloaded_real),
    _transfer_description(
        "buffer", lambda profile: profile.buffer, SensorStateClass.MEASUREMENT
    ),
    _measurement("seeding", lambda profile: profile.seeding),
    _measurement("leeching", lambda profile: profile.leeching),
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
    _measurement("level", lambda profile: profile.level),
    _measurement("xp", lambda profile: profile.xp, unit="XP"),
    _measurement("next_level_xp", lambda profile: profile.next_level_xp, unit="XP"),
    _measurement("prestige", lambda profile: profile.prestige),
    _measurement("bonus_points", lambda profile: profile.bonus_points, unit="pts"),
    _measurement(
        "points_per_hour",
        lambda profile: profile.points_per_hour,
        unit="pts/h",
        precision=2,
    ),
    _measurement("freeleech_tokens", lambda profile: profile.freeleech_tokens),
    _measurement("invites_left", lambda profile: profile.invites_left),
    V3xSensorDescription(
        key="freeleech_until",
        translation_key="freeleech_until",
        value_fn=lambda profile: profile.freeleech_until,
        device_class=SensorDeviceClass.TIMESTAMP,
    ),
    V3xSensorDescription(
        key="global_freeleech_until",
        translation_key="global_freeleech_until",
        value_fn=lambda profile: profile.global_freeleech_until,
        device_class=SensorDeviceClass.TIMESTAMP,
    ),
    _threshold("ratio_floor", lambda profile: profile.ratio_floor.floor, precision=3),
    _threshold(
        "ratio_warning", lambda profile: profile.ratio_floor.warn_at, precision=3
    ),
    V3xSensorDescription(
        key="ratio_status",
        translation_key="ratio_status",
        value_fn=lambda profile: profile.ratio_floor.level,
        device_class=SensorDeviceClass.ENUM,
        options=list(RatioStatus),
    ),
    _measurement("warnings", lambda profile: profile.warnings),
    _measurement("hit_and_run", lambda profile: profile.hit_and_run),
    _threshold("hit_and_run_max", lambda profile: profile.hit_and_run_max),
)


async def async_setup_entry(
    _hass: HomeAssistant,
    entry: ConfigEntry[V3xCoordinator],
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors from the account's coordinated profile."""
    async_add_entities(
        V3xSensor(entry.runtime_data, description) for description in _SENSORS
    )


class V3xSensor(V3xEntity, SensorEntity):
    """Expose one profile value on the account device."""

    entity_description: V3xSensorDescription

    @property
    def native_value(self) -> int | float | str | date | datetime | None:
        """Return the profile value, or None for an unknown state."""
        return self.entity_description.value_fn(self.coordinator.data)
