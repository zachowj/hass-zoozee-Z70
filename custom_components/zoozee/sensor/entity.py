"""Sensor entity for zoozee."""

from collections.abc import Callable
from dataclasses import dataclass

from custom_components.zoozee.coordinator import ZoozeeState
from custom_components.zoozee.entity import ZoozeeEntity
from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.helpers.typing import StateType


@dataclass(frozen=True, kw_only=True)
class ZoozeeSensorEntityDescription(SensorEntityDescription):
    """Describes a sensor and how to read it from the robot's state."""

    value_fn: Callable[[ZoozeeState], StateType]


class ZoozeeSensor(SensorEntity, ZoozeeEntity):
    """Sensor backed by one value of the robot's state."""

    entity_description: ZoozeeSensorEntityDescription

    @property
    def native_value(self) -> StateType:
        """Return the value read from the robot's state."""
        return self.entity_description.value_fn(self.coordinator.data)
