"""The entities show what the robot reported."""

import pytest
from pytest_homeassistant.common import MockConfigEntry

from homeassistant.core import HomeAssistant


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_integration")
@pytest.mark.parametrize(
    ("entity_id", "expected"),
    [
        ("vacuum.zoozee_z70", "docked"),
        ("sensor.zoozee_z70_battery", "78"),
        ("sensor.zoozee_z70_status", "charging"),
        ("sensor.zoozee_z70_cleaning_time", "2.06723333333333"),
        ("sensor.zoozee_z70_cleaned_area", "0.534599959850311"),
        ("sensor.zoozee_z70_board_temperature", "30.0"),
        ("sensor.zoozee_z70_ip_address", "192.0.2.10"),
        ("sensor.zoozee_z70_wi_fi_network", "test-network"),
        ("binary_sensor.zoozee_z70_charging", "on"),
        ("binary_sensor.zoozee_z70_water_tank", "off"),
    ],
)
async def test_entity_states(hass: HomeAssistant, entity_id: str, expected: str) -> None:
    """Each entity carries the value from the captured reports."""
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == expected


@pytest.mark.usefixtures("init_integration")
async def test_vacuum_attributes(hass: HomeAssistant) -> None:
    """The vacuum reports its suction level and offers the robot's four."""
    state = hass.states.get("vacuum.zoozee_z70")
    assert state is not None
    assert state.attributes["fan_speed"] == "max"
    assert state.attributes["fan_speed_list"] == ["quiet", "normal", "high", "max"]


async def test_diagnostics_entities_disabled_by_default(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """The diagnostic sensors most users never need start disabled."""
    assert hass.states.get("sensor.zoozee_z70_ip_address") is None
    assert hass.states.get("sensor.zoozee_z70_battery") is not None
