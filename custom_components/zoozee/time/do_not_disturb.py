"""The start and end of the robot's do-not-disturb period."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import time

from custom_components.zoozee.api.protocol import RobotCommand, do_not_disturb
from custom_components.zoozee.const import DOMAIN
from custom_components.zoozee.coordinator import ZoozeeState
from custom_components.zoozee.entity import ZoozeeEntity
from homeassistant.components.time import TimeEntity, TimeEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.exceptions import HomeAssistantError


@dataclass(frozen=True, kw_only=True)
class ZoozeeTimeEntityDescription(TimeEntityDescription):
    """Describes one end of the do-not-disturb period."""

    value_fn: Callable[[ZoozeeState], time | None]
    is_start: bool


ENTITY_DESCRIPTIONS: tuple[ZoozeeTimeEntityDescription, ...] = (
    ZoozeeTimeEntityDescription(
        key="do_not_disturb_start",
        translation_key="do_not_disturb_start",
        entity_category=EntityCategory.CONFIG,
        value_fn=lambda state: state.do_not_disturb_start,
        is_start=True,
    ),
    ZoozeeTimeEntityDescription(
        key="do_not_disturb_end",
        translation_key="do_not_disturb_end",
        entity_category=EntityCategory.CONFIG,
        value_fn=lambda state: state.do_not_disturb_end,
        is_start=False,
    ),
)


class ZoozeeDoNotDisturbTime(TimeEntity, ZoozeeEntity):
    """When the do-not-disturb period starts or ends."""

    entity_description: ZoozeeTimeEntityDescription

    @property
    def native_value(self) -> time | None:
        """Return the time the robot last reported."""
        return self.entity_description.value_fn(self.coordinator.data)

    async def async_set_value(self, value: time) -> None:
        """
        Set this end of the period, keeping the other end and whether the period is on.

        Raises:
            HomeAssistantError: If the robot has not reported its do-not-disturb setting yet.

        """
        state = self.coordinator.data
        start, end = state.do_not_disturb_start, state.do_not_disturb_end
        if state.do_not_disturb is None or start is None or end is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="setting_not_loaded")
        if self.entity_description.is_start:
            start = value
        else:
            end = value
        payload = do_not_disturb(enable=state.do_not_disturb, start=start, end=end)
        await self.coordinator.async_command(RobotCommand.SET_DO_NOT_DISTURB, payload)
        await self.coordinator.async_command(RobotCommand.GET_DO_NOT_DISTURB)
