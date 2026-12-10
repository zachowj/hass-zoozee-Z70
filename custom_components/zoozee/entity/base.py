"""Base entity class for zoozee."""

from typing import TYPE_CHECKING

from custom_components.zoozee.const import DOMAIN, MANUFACTURER, MODEL
from custom_components.zoozee.coordinator import ZoozeeDataUpdateCoordinator
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

if TYPE_CHECKING:
    from homeassistant.helpers.entity import EntityDescription


class ZoozeeEntity(CoordinatorEntity[ZoozeeDataUpdateCoordinator]):
    """Base entity: one device per robot, unique IDs built from the robot's MAC address."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ZoozeeDataUpdateCoordinator,
        entity_description: EntityDescription,
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        if TYPE_CHECKING:
            assert entry.unique_id is not None
        self.entity_description = entity_description
        self._attr_unique_id = f"{entry.unique_id}_{entity_description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id)},
            connections={(CONNECTION_NETWORK_MAC, entry.unique_id)},
            name=entry.title,
            manufacturer=MANUFACTURER,
            model=MODEL,
            sw_version=coordinator.data.firmware,
        )
