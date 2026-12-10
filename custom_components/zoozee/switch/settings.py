"""Switches for the robot's settings: child lock, do not disturb and carpet boost."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from custom_components.zoozee.api.protocol import CARPET_BOOST_READ, RobotCommand, carpet_boost, do_not_disturb
from custom_components.zoozee.const import DOMAIN
from custom_components.zoozee.coordinator import ZoozeeState
from custom_components.zoozee.entity import ZoozeeEntity
from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.exceptions import HomeAssistantError

Command = tuple[int, Any]


def _do_not_disturb(state: ZoozeeState, on: bool) -> tuple[Command, ...]:
    if state.do_not_disturb_start is None or state.do_not_disturb_end is None:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="setting_not_loaded")
    payload = do_not_disturb(enable=on, start=state.do_not_disturb_start, end=state.do_not_disturb_end)
    return ((RobotCommand.SET_DO_NOT_DISTURB, payload), (RobotCommand.GET_DO_NOT_DISTURB, None))


@dataclass(frozen=True, kw_only=True)
class ZoozeeSwitchEntityDescription(SwitchEntityDescription):
    """Describes a setting switch: how to read it, and the commands that set it and read it back."""

    value_fn: Callable[[ZoozeeState], bool | None]
    commands_fn: Callable[[ZoozeeState, bool], tuple[Command, ...]]


ENTITY_DESCRIPTIONS: tuple[ZoozeeSwitchEntityDescription, ...] = (
    ZoozeeSwitchEntityDescription(
        key="child_lock",
        translation_key="child_lock",
        entity_category=EntityCategory.CONFIG,
        value_fn=lambda state: state.child_lock,
        commands_fn=lambda _, on: ((RobotCommand.SET_CHILD_LOCK, on), (RobotCommand.GET_CHILD_LOCK, None)),
    ),
    ZoozeeSwitchEntityDescription(
        key="do_not_disturb",
        translation_key="do_not_disturb",
        entity_category=EntityCategory.CONFIG,
        value_fn=lambda state: state.do_not_disturb,
        commands_fn=_do_not_disturb,
    ),
    ZoozeeSwitchEntityDescription(
        key="carpet_boost",
        translation_key="carpet_boost",
        entity_category=EntityCategory.CONFIG,
        value_fn=lambda state: state.carpet_boost,
        commands_fn=lambda _, on: (
            (RobotCommand.SMART_PRESSURIZATION, carpet_boost(enable=on)),
            (RobotCommand.SMART_PRESSURIZATION, CARPET_BOOST_READ),
        ),
    ),
)


class ZoozeeSwitch(SwitchEntity, ZoozeeEntity):
    """A setting of the robot that is on or off."""

    entity_description: ZoozeeSwitchEntityDescription

    @property
    def is_on(self) -> bool | None:
        """Return the setting as the robot last reported it."""
        return self.entity_description.value_fn(self.coordinator.data)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the setting on."""
        await self._async_set(on=True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the setting off."""
        await self._async_set(on=False)

    async def _async_set(self, *, on: bool) -> None:
        for code, payload in self.entity_description.commands_fn(self.coordinator.data, on):
            await self.coordinator.async_command(code, payload)
