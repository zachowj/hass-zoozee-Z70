"""The Z70 as a Home Assistant vacuum."""

from typing import TYPE_CHECKING, Any

from custom_components.zoozee.api.protocol import (
    CLEANING_STATUSES,
    DOCKED_STATUSES,
    PAUSED_STATUSES,
    RETURNING_STATUSES,
    ControlAction,
    FanSpeed,
    RobotCommand,
    point,
    start_smart_sweep,
    start_sweep_region,
)
from custom_components.zoozee.const import DOMAIN
from custom_components.zoozee.entity import ZoozeeEntity
from homeassistant.components.vacuum import (
    Segment,
    StateVacuumEntity,
    StateVacuumEntityDescription,
    VacuumActivity,
    VacuumEntityFeature,
)
from homeassistant.core import callback
from homeassistant.exceptions import ServiceValidationError

if TYPE_CHECKING:
    from custom_components.zoozee.coordinator import ZoozeeState

ENTITY_DESCRIPTION = StateVacuumEntityDescription(key="vacuum", translation_key="vacuum", name=None)

ROOM_PREFIX = "room_"
REGION_PREFIX = "region_"


def _segments(state: ZoozeeState) -> list[Segment] | None:
    """
    List the rooms and regions the robot can clean, once it has reported both.

    Rooms are the robot's smart areas, which have no names on this robot; regions are the areas the user drew in the
    app, with the names given there.
    """
    if state.rooms is None or state.regions is None:
        return None
    return [
        *(Segment(id=f"{ROOM_PREFIX}{room.id}", name=room.label or f"Room {room.id}") for room in state.rooms),
        *(
            Segment(id=f"{REGION_PREFIX}{region.id}", name=region.label or f"Region {region.id}")
            for region in state.regions
        ),
    ]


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
        | VacuumEntityFeature.CLEAN_AREA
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

    async def async_get_segments(self) -> list[Segment]:
        """Return the rooms and regions the robot can clean."""
        return _segments(self.coordinator.data) or []

    async def async_clean_segments(self, segment_ids: list[str], **kwargs: Any) -> None:
        """
        Clean rooms, or regions, in the order given.

        Raises:
            ServiceValidationError: If rooms and regions are mixed, or an ID is not one the robot has.

        """
        known = {segment.id for segment in _segments(self.coordinator.data) or []}
        if unknown := [segment_id for segment_id in segment_ids if segment_id not in known]:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_segment",
                translation_placeholders={"segment_ids": ", ".join(unknown)},
            )
        rooms = [int(i.removeprefix(ROOM_PREFIX)) for i in segment_ids if i.startswith(ROOM_PREFIX)]
        regions = [int(i.removeprefix(REGION_PREFIX)) for i in segment_ids if i.startswith(REGION_PREFIX)]
        if rooms and regions:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="rooms_and_regions")
        if rooms:
            await self.coordinator.async_command(RobotCommand.DYEING_MAP, start_smart_sweep(rooms))
        elif regions:
            await self.coordinator.async_command(RobotCommand.START_SWEEP_REGION, start_sweep_region(regions))

    @callback
    def _handle_coordinator_update(self) -> None:
        """Raise a repair issue when the robot's rooms or regions no longer match what was mapped to areas."""
        super()._handle_coordinator_update()
        if (current := _segments(self.coordinator.data)) is None or (last_seen := self.last_seen_segments) is None:
            return
        if {segment.id for segment in current} != {segment.id for segment in last_seen}:
            self.async_create_segments_issue()

    async def async_go_to(self, x: float, y: float) -> None:
        """Drive the robot to a point on its map, in metres."""
        await self.coordinator.async_command(RobotCommand.MOVE_TO, point(x, y))
