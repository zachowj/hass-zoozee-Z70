"""The coordinator follows what the robot pushes, and notices when it goes away."""

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.zoozee.api.protocol import Message
from custom_components.zoozee.coordinator.base import (
    ACTIVE_INTERVAL,
    FOLLOW_UP_DELAYS,
    IDLE_INTERVAL,
    STALE_AFTER_INTERVALS,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant

from .conftest import FakeZoozeeClient  # noqa: TID251 - The fake robot and captured constants are shared from conftest.

BATTERY = "sensor.zoozee_z70_battery"


async def _tick(hass: HomeAssistant, freezer: FrozenDateTimeFactory, delta: timedelta) -> None:
    freezer.tick(delta)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


@pytest.mark.usefixtures("init_integration")
async def test_push_updates_entities(hass: HomeAssistant, mock_api: FakeZoozeeClient) -> None:
    """A report the robot pushes reaches the entity without waiting for a poll."""
    mock_api.push(Message(code=3, payload=55))
    await hass.async_block_till_done()
    assert hass.states.get(BATTERY).state == "55"


@pytest.mark.usefixtures("init_integration")
async def test_poll_sends_refresh(
    hass: HomeAssistant, mock_api: FakeZoozeeClient, freezer: FrozenDateTimeFactory
) -> None:
    """The timer asks for a refresh, and polls faster while the robot is cleaning."""
    mock_api.sent.clear()
    await _tick(hass, freezer, IDLE_INTERVAL)
    assert (42, {"e_map": False, "s_map": False}) in mock_api.sent

    mock_api.reports = [Message(code=22, payload=6)]
    await _tick(hass, freezer, IDLE_INTERVAL)
    mock_api.sent.clear()
    await _tick(hass, freezer, ACTIVE_INTERVAL)
    assert mock_api.sent == [(42, {"e_map": False, "s_map": False}), (53, 0)]


@pytest.mark.usefixtures("init_integration")
async def test_command_asks_for_status(
    hass: HomeAssistant, mock_api: FakeZoozeeClient, freezer: FrozenDateTimeFactory
) -> None:
    """A command is followed by status requests, so a change the robot does not push still shows."""
    mock_api.sent.clear()
    mock_api.reports = []
    await hass.services.async_call("vacuum", "start", {"entity_id": "vacuum.zoozee_z70"}, blocking=True)
    assert mock_api.sent == [(26, None)]

    mock_api.reports = [Message(code=22, payload=6)]
    await _tick(hass, freezer, timedelta(seconds=FOLLOW_UP_DELAYS[0]))
    assert mock_api.sent[1] == (42, {"e_map": False, "s_map": False})
    assert hass.states.get("vacuum.zoozee_z70").state == "cleaning"

    mock_api.sent.clear()
    await _tick(hass, freezer, timedelta(seconds=FOLLOW_UP_DELAYS[1] - FOLLOW_UP_DELAYS[0]))
    assert (42, {"e_map": False, "s_map": False}) in mock_api.sent


@pytest.mark.usefixtures("init_integration")
async def test_disconnect_and_reconnect(hass: HomeAssistant, mock_api: FakeZoozeeClient) -> None:
    """Entities go unavailable when the connection drops and come back when it returns."""
    mock_api.set_connected(connected=False)
    await hass.async_block_till_done()
    assert hass.states.get(BATTERY).state == STATE_UNAVAILABLE

    mock_api.set_connected(connected=True)
    await hass.async_block_till_done()
    assert hass.states.get(BATTERY).state == "78"


@pytest.mark.usefixtures("init_integration")
async def test_quiet_robot_goes_unavailable(
    hass: HomeAssistant, mock_api: FakeZoozeeClient, freezer: FrozenDateTimeFactory
) -> None:
    """When the robot stops answering refreshes, its entities go unavailable."""
    mock_api.reports = []
    for _ in range(STALE_AFTER_INTERVALS + 1):
        await _tick(hass, freezer, IDLE_INTERVAL)
    assert hass.states.get(BATTERY).state == STATE_UNAVAILABLE


async def test_setup_retries_without_connection(
    hass: HomeAssistant, mock_api: FakeZoozeeClient, config_entry: MockConfigEntry
) -> None:
    """Setup is retried later when the broker cannot be reached."""
    mock_api.connected = False
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_retries_without_reply(
    hass: HomeAssistant, mock_api: FakeZoozeeClient, config_entry: MockConfigEntry
) -> None:
    """Setup is retried later when the broker answers but the robot does not."""
    mock_api.fail_requests = True
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_unload(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """The entry unloads cleanly."""
    await hass.config_entries.async_unload(init_integration.entry_id)
    await hass.async_block_till_done()
    assert init_integration.state is ConfigEntryState.NOT_LOADED
