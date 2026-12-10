"""Binary sensors for zoozee: charging and the water tank."""

from collections.abc import Callable
from dataclasses import dataclass

from custom_components.zoozee.coordinator import ZoozeeState
from custom_components.zoozee.entity import ZoozeeEntity
from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)


@dataclass(frozen=True, kw_only=True)
class ZoozeeBinarySensorEntityDescription(BinarySensorEntityDescription):
    """Describes a binary sensor and how to read it from the robot's state."""

    value_fn: Callable[[ZoozeeState], bool | None]


ENTITY_DESCRIPTIONS: tuple[ZoozeeBinarySensorEntityDescription, ...] = (
    ZoozeeBinarySensorEntityDescription(
        key="charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=lambda state: state.charging,
    ),
    ZoozeeBinarySensorEntityDescription(
        key="water_tank",
        translation_key="water_tank",
        value_fn=lambda state: state.water_box,
    ),
)


class ZoozeeBinarySensor(BinarySensorEntity, ZoozeeEntity):
    """Binary sensor backed by one flag of the robot's state."""

    entity_description: ZoozeeBinarySensorEntityDescription

    @property
    def is_on(self) -> bool | None:
        """Return the flag read from the robot's state."""
        return self.entity_description.value_fn(self.coordinator.data)
