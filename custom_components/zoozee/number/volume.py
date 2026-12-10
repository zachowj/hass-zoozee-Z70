"""The volume of the robot's voice."""

from custom_components.zoozee.api.protocol import RobotCommand, volume
from custom_components.zoozee.entity import ZoozeeEntity
from homeassistant.components.number import NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.const import EntityCategory, UnitOfRatio

ENTITY_DESCRIPTION = NumberEntityDescription(
    key="volume",
    translation_key="volume",
    entity_category=EntityCategory.CONFIG,
    native_min_value=0,
    native_max_value=100,
    native_step=1,
    native_unit_of_measurement=UnitOfRatio.PERCENTAGE,
    mode=NumberMode.SLIDER,
)


class ZoozeeVolume(NumberEntity, ZoozeeEntity):
    """The robot's voice volume, in percent."""

    @property
    def native_value(self) -> int | None:
        """Return the volume the robot last reported."""
        return self.coordinator.data.volume

    async def async_set_native_value(self, value: float) -> None:
        """Set the volume; the robot reports the new value back."""
        await self.coordinator.async_command(RobotCommand.VOICE_VOLUME, volume(round(value)))
