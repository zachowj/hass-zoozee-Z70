"""Vacuum commands reach the robot as the payloads the app sends."""

from typing import Any

import pytest

from custom_components.zoozee.api.protocol import Message
from custom_components.zoozee.const import DOMAIN
from homeassistant.components.vacuum import DOMAIN as VACUUM_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from .conftest import FakeZoozeeClient  # noqa: TID251 - The fake robot and captured constants are shared from conftest.

ENTITY_ID = "vacuum.zoozee_z70"
POSE = {"x": -1.387365102767944, "y": -0.1106646358966827, "z": 0}


async def _call(hass: HomeAssistant, service: str, domain: str = VACUUM_DOMAIN, **data: Any) -> None:
    await hass.services.async_call(domain, service, {ATTR_ENTITY_ID: ENTITY_ID, **data}, blocking=True)


@pytest.mark.usefixtures("init_integration")
@pytest.mark.parametrize(
    ("service", "data", "expected"),
    [
        ("start", {}, [(26, None)]),
        ("pause", {}, [(24, 1)]),
        ("stop", {}, [(24, 0)]),
        ("return_to_base", {}, [(25, None)]),
        ("locate", {}, [(56, None)]),
        ("clean_spot", {}, [(27, POSE)]),
        ("set_fan_speed", {"fan_speed": "quiet"}, [(59, 1), (58, None)]),
        (
            "send_command",
            {"command": "42", "params": {"e_map": True, "s_map": False}},
            [(42, {"e_map": True, "s_map": False})],
        ),
    ],
)
async def test_commands(
    hass: HomeAssistant,
    mock_api: FakeZoozeeClient,
    service: str,
    data: dict[str, Any],
    expected: list[tuple[int, Any]],
) -> None:
    """Each vacuum action sends its protocol command."""
    mock_api.sent.clear()
    mock_api.reports = []
    await _call(hass, service, **data)
    assert mock_api.sent == expected


@pytest.mark.usefixtures("init_integration")
async def test_start_resumes_when_paused(hass: HomeAssistant, mock_api: FakeZoozeeClient) -> None:
    """Start on a paused robot resumes the task instead of starting a new full clean."""
    mock_api.push(Message(code=22, payload=7))
    await hass.async_block_till_done()
    assert hass.states.get(ENTITY_ID).state == "paused"

    mock_api.sent.clear()
    await _call(hass, "start")
    assert mock_api.sent == [(24, 2)]


@pytest.mark.usefixtures("init_integration")
async def test_go_to(hass: HomeAssistant, mock_api: FakeZoozeeClient) -> None:
    """The go_to action drives the robot to the given point."""
    mock_api.sent.clear()
    await _call(hass, "go_to", domain=DOMAIN, x=2.33, y=3.66)
    assert mock_api.sent == [(28, {"x": 2.33, "y": 3.66, "z": 0})]


@pytest.mark.usefixtures("init_integration")
@pytest.mark.parametrize(
    ("service", "data"),
    [
        ("set_fan_speed", {"fan_speed": "turbo"}),
        ("send_command", {"command": "start"}),
    ],
)
async def test_invalid_input(hass: HomeAssistant, service: str, data: dict[str, Any]) -> None:
    """A fan speed or command the robot does not have is rejected before anything is sent."""
    with pytest.raises(ServiceValidationError):
        await _call(hass, service, **data)


@pytest.mark.usefixtures("init_integration")
async def test_command_fails_when_disconnected(hass: HomeAssistant, mock_api: FakeZoozeeClient) -> None:
    """A command without a connection reaches the user as a translated error."""
    mock_api.connected = False
    with pytest.raises(HomeAssistantError) as error:
        await _call(hass, "return_to_base")
    assert error.value.translation_key == "command_failed"


@pytest.mark.parametrize(
    ("status", "activity"),
    [(0, "idle"), (2, "docked"), (5, "returning"), (6, "cleaning"), (13, "paused"), (18, "cleaning"), (25, "idle")],
)
@pytest.mark.usefixtures("init_integration")
async def test_activity(hass: HomeAssistant, mock_api: FakeZoozeeClient, status: int, activity: str) -> None:
    """The robot's statuses map onto Home Assistant's activities."""
    mock_api.push(Message(code=22, payload=status))
    await hass.async_block_till_done()
    assert hass.states.get(ENTITY_ID).state == activity
