"""Freeleech status for V3X accounts."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
)

from .entity import V3xEntity

if TYPE_CHECKING:
    from collections.abc import Callable

    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from .api import Profile
    from .coordinator import V3xCoordinator


@dataclass(frozen=True, kw_only=True)
class V3xBinarySensorDescription(BinarySensorEntityDescription):
    """Describe a status reported by the account profile."""

    value_fn: Callable[[Profile], bool]


_BINARY_SENSORS = (
    V3xBinarySensorDescription(
        key="freeleech",
        translation_key="freeleech",
        value_fn=lambda profile: profile.freeleech,
    ),
    V3xBinarySensorDescription(
        key="global_freeleech",
        translation_key="global_freeleech",
        value_fn=lambda profile: profile.global_freeleech,
    ),
)


async def async_setup_entry(
    _hass: HomeAssistant,
    entry: ConfigEntry[V3xCoordinator],
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up freeleech statuses from the account's coordinated profile."""
    async_add_entities(
        V3xBinarySensor(entry.runtime_data, description)
        for description in _BINARY_SENSORS
    )


class V3xBinarySensor(V3xEntity, BinarySensorEntity):
    """Expose a freeleech status independently of its expiration."""

    entity_description: V3xBinarySensorDescription

    @property
    def is_on(self) -> bool:
        """Return the server's status for this period."""
        return self.entity_description.value_fn(self.coordinator.data)
