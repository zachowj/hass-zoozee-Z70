"""Primary sensor descriptions for zoozee: battery, status and the current clean."""

from custom_components.zoozee.api.protocol import RobotStatus
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import UnitOfArea, UnitOfRatio, UnitOfTime

from .entity import ZoozeeSensorEntityDescription

STATUS_OPTIONS = [status.name.lower() for status in RobotStatus]

ENTITY_DESCRIPTIONS: tuple[ZoozeeSensorEntityDescription, ...] = (
    ZoozeeSensorEntityDescription(
        key="battery",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=UnitOfRatio.PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda state: state.battery,
    ),
    ZoozeeSensorEntityDescription(
        key="status",
        translation_key="status",
        device_class=SensorDeviceClass.ENUM,
        options=STATUS_OPTIONS,
        value_fn=lambda state: state.status.name.lower() if state.status is not None else None,
    ),
    ZoozeeSensorEntityDescription(
        key="cleaning_time",
        translation_key="cleaning_time",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        suggested_unit_of_measurement=UnitOfTime.MINUTES,
        suggested_display_precision=0,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda state: state.sweep_time_ms,
    ),
    ZoozeeSensorEntityDescription(
        key="cleaned_area",
        translation_key="cleaned_area",
        device_class=SensorDeviceClass.AREA,
        native_unit_of_measurement=UnitOfArea.SQUARE_METERS,
        suggested_display_precision=1,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda state: state.sweep_area,
    ),
)
