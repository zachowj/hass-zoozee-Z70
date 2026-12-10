"""The robot's settings: child lock, do not disturb, carpet boost and volume."""

from datetime import time
from typing import Any

import pytest

from custom_components.zoozee.api.protocol import Message
from homeassistant.const import ATTR_ENTITY_ID, STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .conftest import FakeZoozeeClient  # noqa: TID251 - The fake robot and captured constants are shared from conftest.

CHILD_LOCK = "switch.zoozee_z70_child_lock"
DO_NOT_DISTURB = "switch.zoozee_z70_do_not_disturb"
CARPET_BOOST = "switch.zoozee_z70_carpet_boost"
VOLUME = "number.zoozee_z70_volume"
DND_START = "time.zoozee_z70_do_not_disturb_start"
DND_END = "time.zoozee_z70_do_not_disturb_end"


async def _call(hass: HomeAssistant, domain: str, service: str, entity_id: str, **data: Any) -> None:
    await hass.services.async_call(domain, service, {ATTR_ENTITY_ID: entity_id, **data}, blocking=True)


@pytest.mark.usefixtures("init_integration")
async def test_settings_are_read_at_setup(hass: HomeAssistant, mock_api: FakeZoozeeClient) -> None:
    """Every setting is asked for at setup and shown as the robot reports it."""
    for request in [(60, None), (62, None), (86, None), (83, {"id": ""})]:
        assert request in mock_api.sent
    assert hass.states.get(CHILD_LOCK).state == STATE_OFF
    assert hass.states.get(DO_NOT_DISTURB).state == STATE_ON
    assert hass.states.get(CARPET_BOOST).state == STATE_ON
    assert hass.states.get(VOLUME).state == "53"
    assert hass.states.get(DND_START).state == "22:00:00"
    assert hass.states.get(DND_END).state == "07:00:00"


@pytest.mark.usefixtures("init_integration")
@pytest.mark.parametrize(
    ("entity_id", "service", "expected"),
    [
        (CHILD_LOCK, "turn_on", [(61, True), (60, None)]),
        (CHILD_LOCK, "turn_off", [(61, False), (60, None)]),
        (DO_NOT_DISTURB, "turn_off", [(63, {"enable": False, "s": "22:00", "e": "07:00"}), (62, None)]),
        (CARPET_BOOST, "turn_off", [(83, {"id": "ha", "value": False}), (83, {"id": ""})]),
    ],
)
async def test_switches(
    hass: HomeAssistant, mock_api: FakeZoozeeClient, entity_id: str, service: str, expected: list[tuple[int, Any]]
) -> None:
    """A switch sends the setting the way the app does, then reads it back."""
    mock_api.sent.clear()
    await _call(hass, "switch", service, entity_id)
    assert mock_api.sent == expected


@pytest.mark.usefixtures("init_integration")
async def test_volume(hass: HomeAssistant, mock_api: FakeZoozeeClient) -> None:
    """The volume is sent as a whole percentage, and the robot's report updates the entity."""
    mock_api.sent.clear()
    await _call(hass, "number", "set_value", VOLUME, value=40.4)
    assert mock_api.sent == [(86, {"sound_volume_percent": 40})]

    mock_api.push(Message(code=60, payload={"sound_volume_percent": 40}))
    await hass.async_block_till_done()
    assert hass.states.get(VOLUME).state == "40"


@pytest.mark.usefixtures("init_integration")
async def test_do_not_disturb_times(hass: HomeAssistant, mock_api: FakeZoozeeClient) -> None:
    """Changing one end of the period keeps the other end and whether it is on."""
    mock_api.sent.clear()
    await _call(hass, "time", "set_value", DND_START, time=time(21, 30))
    assert mock_api.sent == [(63, {"enable": True, "s": "21:30", "e": "07:00"}), (62, None)]

    mock_api.push(Message(code=27, payload={"e": "07:00", "enable": True, "s": "21:30"}))
    await hass.async_block_till_done()
    assert hass.states.get(DND_START).state == "21:30:00"


async def test_do_not_disturb_needs_the_current_setting(
    hass: HomeAssistant, mock_api: FakeZoozeeClient, config_entry: Any
) -> None:
    """Without the robot's current period, nothing is sent that could overwrite it."""
    mock_api.reports = [report for report in mock_api.reports if report.code != 27]
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    mock_api.sent.clear()

    with pytest.raises(HomeAssistantError):
        await _call(hass, "switch", "turn_on", DO_NOT_DISTURB)
    with pytest.raises(HomeAssistantError):
        await _call(hass, "time", "set_value", DND_END, time=time(6, 0))
    assert mock_api.sent == []


@pytest.mark.usefixtures("init_integration")
async def test_failed_carpet_boost_reply_is_ignored(hass: HomeAssistant, mock_api: FakeZoozeeClient) -> None:
    """A reply that reports the change failed does not move the switch."""
    mock_api.push(Message(code=58, payload={"id": "ha", "result": False, "value": False}))
    await hass.async_block_till_done()
    assert hass.states.get(CARPET_BOOST).state == STATE_ON
