"""The Z70 as a Home Assistant vacuum."""

from typing import Any

from custom_components.zoozee.api.protocol import (
    CLEANING_STATUSES,
    DOCKED_STATUSES,
    PAUSED_STATUSES,
    RETURNING_STATUSES,
    ControlAction,
    FanSpeed,
    RobotCommand,
    point,
)
from custom_components.zoozee.const import DOMAIN
from custom_components.zoozee.entity import ZoozeeEntity
from homeassistant.components.vacuum import (
    StateVacuumEntity,
    StateVacuumEntityDescription,
    VacuumActivity,
    VacuumEntityFeature,
)
from homeassistant.exceptions import ServiceValidationError

ENTITY_DESCRIPTION = StateVacuumEntityDescription(key="vacuum", translation_key="vacuum", name=None)

FAN_SPEEDS = {speed.name.lower(): speed for speed in (FanSpeed.QUIET, FanSpeed.NORMAL, FanSpeed.HIGH, FanSpeed.MAX)}


class ZoozeeVacuum(StateVacuumEntity, ZoozeeEntity):
    """Start, pause, stop and dock the robot, and set its suction."""

    _attr_fan_speed_list = list(FAN_SPEEDS)
    _attr_supported_features = (
        VacuumEntityFeature.STATE
        | VacuumEntityFeature.START
        | VacuumEntityFeature.PAUSE
        | VacuumEntityFeature.STOP
        | VacuumEntityFeature.RETURN_HOME
        | VacuumEntityFeature.FAN_SPEED
        | VacuumEntityFeature.LOCATE
        | VacuumEntityFeature.CLEAN_SPOT
        | VacuumEntityFeature.SEND_COMMAND
    )

    @property
    def activity(self) -> VacuumActivity | None:
        """Map the robot's 29 statuses onto Home Assistant's six activities."""
        status = self.coordinator.data.status
        if status is None:
            return None
        if status in DOCKED_STATUSES:
            return VacuumActivity.DOCKED
        if status in RETURNING_STATUSES:
            return VacuumActivity.RETURNING
        if status in CLEANING_STATUSES:
            return VacuumActivity.CLEANING
        if status in PAUSED_STATUSES:
            return VacuumActivity.PAUSED
        return VacuumActivity.IDLE

    @property
    def fan_speed(self) -> str | None:
        """Return the suction level the robot last reported."""
        speed = self.coordinator.data.fan_speed
        return speed.name.lower() if speed is not None else None

    async def async_start(self) -> None:
        """Resume a paused clean, otherwise start a full clean."""
        if self.activity is VacuumActivity.PAUSED:
            await self.coordinator.async_command(RobotCommand.CONTROL, ControlAction.RESUME)
        else:
            await self.coordinator.async_command(RobotCommand.SWEEP)

    async def async_pause(self) -> None:
        """Pause the current task."""
        await self.coordinator.async_command(RobotCommand.CONTROL, ControlAction.PAUSE)

    async def async_stop(self, **kwargs: Any) -> None:
        """Stop the current task."""
        await self.coordinator.async_command(RobotCommand.CONTROL, ControlAction.STOP)

    async def async_return_to_base(self, **kwargs: Any) -> None:
        """Send the robot back to its dock."""
        await self.coordinator.async_command(RobotCommand.GO_HOME)

    async def async_locate(self, **kwargs: Any) -> None:
        """Make the robot announce itself."""
        await self.coordinator.async_command(RobotCommand.FIND_ME)

    async def async_clean_spot(self, **kwargs: Any) -> None:
        """
        Spot-clean where the robot stands now.

        Raises:
            ServiceValidationError: If the robot has not reported its position yet.

        """
        if (pose := self.coordinator.data.pose) is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="position_unknown")
        await self.coordinator.async_command(RobotCommand.SWEEP_SPOT, point(pose.x, pose.y))

    async def async_set_fan_speed(self, fan_speed: str, **kwargs: Any) -> None:
        """
        Set the suction level, then ask the robot to confirm it.

        Raises:
            ServiceValidationError: If the speed is not one this robot has.

        """
        if (speed := FAN_SPEEDS.get(fan_speed)) is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="invalid_fan_speed",
                translation_placeholders={"fan_speed": fan_speed, "options": ", ".join(FAN_SPEEDS)},
            )
        await self.coordinator.async_command(RobotCommand.SET_FAN_SPEED, speed)
        await self.coordinator.async_command(RobotCommand.GET_FAN_SPEED)

    async def async_send_command(
        self,
        command: str,
        params: dict[str, Any] | list[Any] | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Send a raw protocol command: `command` is the `f` code, `params` the `p` payload.

        Raises:
            ServiceValidationError: If `command` is not a number.

        """
        try:
            code = int(command)
        except ValueError as error:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="invalid_command",
                translation_placeholders={"command": command},
            ) from error
        await self.coordinator.async_command(code, params)

    async def async_go_to(self, x: float, y: float) -> None:
        """Drive the robot to a point on its map, in metres."""
        await self.coordinator.async_command(RobotCommand.MOVE_TO, point(x, y))
