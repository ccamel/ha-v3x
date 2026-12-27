"""Coordinated entities for a V3X account."""

from typing import TYPE_CHECKING

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import V3xCoordinator

if TYPE_CHECKING:
    from homeassistant.helpers.entity import EntityDescription


class V3xEntity(CoordinatorEntity[V3xCoordinator]):
    """Attach an entity to the account device using its stable identifier."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: V3xCoordinator, description: EntityDescription
    ) -> None:
        """Bind the entity to the account's coordinated profile."""
        super().__init__(coordinator)
        self.entity_description = description
        account = coordinator.data
        self._attr_unique_id = f"{account.id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, account.id)},
            name=account.username,
            manufacturer="V3X",
        )
