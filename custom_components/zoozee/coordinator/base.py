"""Data update coordinator for zoozee."""

from datetime import datetime, timedelta
import time
from typing import TYPE_CHECKING, Any

from custom_components.zoozee.api import ZoozeeApiClientAuthenticationError, ZoozeeApiClientError, ZoozeeClient
from custom_components.zoozee.api.protocol import (
    CARPET_BOOST_READ,
    CLEANING_STATUSES,
    MAP_REFRESH_PAYLOAD,
    PAUSED_STATUSES,
    REFRESH_PAYLOAD,
    RETURNING_STATUSES,
    ROOM_MAP_PAYLOAD,
    SMART_AREA_READ,
    AppReport,
    Message,
    RobotCommand,
)
from custom_components.zoozee.const import DOMAIN, LOGGER
from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed, UpdateFailedUnreachable

from .state import ZoozeeState

if TYPE_CHECKING:
    from custom_components.zoozee.data import ZoozeeConfigEntry
    from homeassistant.core import HomeAssistant

ACTIVE_INTERVAL = timedelta(seconds=10)
IDLE_INTERVAL = timedelta(seconds=45)
STALE_AFTER_INTERVALS = 3
FIRST_REPLY_TIMEOUT = 10
FOLLOW_UP_DELAYS = (2, 6)

_ACTIVE_STATUSES = CLEANING_STATUSES | PAUSED_STATUSES | RETURNING_STATUSES


class ZoozeeDataUpdateCoordinator(DataUpdateCoordinator[ZoozeeState]):
    """
    Keep the robot's state from what it pushes, and ask it for the rest on a timer.

    Every report updates the state as it arrives. The timer sends a refresh request (f:42), more often while the robot
    is busy; when nothing has arrived for several intervals, the entities go unavailable.
    """

    config_entry: ZoozeeConfigEntry

    def __init__(self, hass: HomeAssistant, config_entry: ZoozeeConfigEntry, client: ZoozeeClient) -> None:
        """Set up the coordinator for one config entry."""
        super().__init__(
            hass,
            LOGGER,
            name=DOMAIN,
            config_entry=config_entry,
            update_interval=IDLE_INTERVAL,
        )
        self.client = client
        self.state = ZoozeeState()
        self._last_message: float | None = None
        self._auth_failed = False
        self._follow_ups: list[CALLBACK_TYPE] = []

    async def _async_setup(self) -> None:
        """
        Start the connection, and wait for it before the first refresh.

        Raises:
            UpdateFailedUnreachable: If the broker does not accept a connection in time.

        """
        entry = self.config_entry
        entry.async_on_unload(self.client.add_message_listener(self._handle_message))
        entry.async_on_unload(self.client.add_connection_listener(self._handle_connection))
        entry.async_create_background_task(self.hass, self._async_run_client(), f"{DOMAIN}_{entry.entry_id}_mqtt")
        try:
            await self.client.async_wait_connected()
        except ZoozeeApiClientError as error:
            raise UpdateFailedUnreachable(translation_domain=DOMAIN, translation_key="cannot_connect") from error
        for command in (
            RobotCommand.FIRMWARE_INFO,
            RobotCommand.NETWORK_INFO,
            RobotCommand.GET_FAN_SPEED,
            RobotCommand.GET_CHILD_LOCK,
            RobotCommand.GET_DO_NOT_DISTURB,
            RobotCommand.VOICE_VOLUME,
        ):
            await self.client.async_send(command)
        await self.client.async_send(RobotCommand.SMART_PRESSURIZATION, CARPET_BOOST_READ)
        await self._async_request_maps()

    async def _async_request_maps(self) -> None:
        """Ask for the floor plan, the room map, the last trail, the rooms and the regions; none of them arrive unasked."""
        await self.client.async_send(RobotCommand.REFRESH, MAP_REFRESH_PAYLOAD)
        await self.client.async_send(RobotCommand.DYEING_MAP, ROOM_MAP_PAYLOAD)
        await self.client.async_send(RobotCommand.ROBO_TRACK, 0)
        await self.client.async_send(RobotCommand.SMART_AREA, SMART_AREA_READ)
        await self.client.async_send(RobotCommand.GET_SWEEP_REGION)

    async def _async_run_client(self) -> None:
        """Run the client's connection loop until the entry unloads."""
        try:
            await self.client.async_run()
        except ZoozeeApiClientAuthenticationError as error:
            self._auth_failed = True
            self.async_set_update_error(error)

    async def _async_update_data(self) -> ZoozeeState:
        """
        Ask the robot for a refresh and hand out the state it has reported so far.

        Returns:
            The current state.

        Raises:
            UpdateFailed: If the broker rejected the credentials.
            UpdateFailedUnreachable: If there is no connection, or the robot has gone quiet.

        """
        if self._auth_failed:
            raise UpdateFailed(translation_domain=DOMAIN, translation_key="invalid_auth")
        if not self.client.connected:
            raise UpdateFailedUnreachable(translation_domain=DOMAIN, translation_key="cannot_connect")

        first = self.data is None
        try:
            if first:
                await self.client.async_request(
                    RobotCommand.REFRESH,
                    REFRESH_PAYLOAD,
                    reply=AppReport.ROBOT_STATUS,
                    timeout=FIRST_REPLY_TIMEOUT,
                )
            else:
                await self.client.async_send(RobotCommand.REFRESH, REFRESH_PAYLOAD)
                if self.state.status in _ACTIVE_STATUSES:
                    await self.client.async_send(RobotCommand.ROBO_TRACK, len(self.state.track))
        except ZoozeeApiClientError as error:
            raise UpdateFailedUnreachable(translation_domain=DOMAIN, translation_key="no_reply") from error

        if not first and self._is_stale():
            raise UpdateFailedUnreachable(translation_domain=DOMAIN, translation_key="no_reply")

        self.update_interval = ACTIVE_INTERVAL if self.state.status in _ACTIVE_STATUSES else IDLE_INTERVAL
        return self.state

    async def async_command(self, code: int, payload: Any = None) -> None:
        """
        Send one command on behalf of an entity or action.

        Raises:
            HomeAssistantError: If the command cannot be sent.

        """
        try:
            await self.client.async_send(code, payload)
        except ZoozeeApiClientError as error:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="command_failed") from error
        self._schedule_follow_ups()

    @callback
    def _schedule_follow_ups(self) -> None:
        """Ask for the robot's status shortly after a command, because it does not always report the change itself."""
        self._cancel_follow_ups()
        self._follow_ups = [async_call_later(self.hass, delay, self._async_follow_up) for delay in FOLLOW_UP_DELAYS]

    @callback
    def _cancel_follow_ups(self) -> None:
        for cancel in self._follow_ups:
            cancel()
        self._follow_ups = []

    async def _async_follow_up(self, _now: datetime) -> None:
        await self.async_refresh()

    async def async_shutdown(self) -> None:
        """Cancel pending status requests before the coordinator stops."""
        self._cancel_follow_ups()
        await super().async_shutdown()

    def _is_stale(self) -> bool:
        if self._last_message is None or self.update_interval is None:
            return True
        limit = self.update_interval.total_seconds() * STALE_AFTER_INTERVALS
        return time.monotonic() - self._last_message > limit

    @callback
    def _handle_message(self, message: Message) -> None:
        self._last_message = time.monotonic()
        was_active = self.state.status in _ACTIVE_STATUSES
        changed = self.state.apply(message)
        if was_active and self.state.status is not None and self.state.status not in _ACTIVE_STATUSES:
            self.config_entry.async_create_task(self.hass, self._async_request_maps_quietly())
        if changed and self.data is not None:
            self.async_set_updated_data(self.state)

    async def _async_request_maps_quietly(self) -> None:
        try:
            await self._async_request_maps()
        except ZoozeeApiClientError as error:
            LOGGER.debug("Could not ask for the map after cleaning: %s", error)

    @callback
    def _handle_connection(self, connected: bool) -> None:
        if connected:
            if self.data is not None:
                self.config_entry.async_create_task(self.hass, self.async_request_refresh())
            return
        self.async_set_update_error(
            UpdateFailedUnreachable(translation_domain=DOMAIN, translation_key="cannot_connect")
        )
