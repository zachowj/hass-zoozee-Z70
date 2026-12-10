"""Diagnostics carry the robot's state and nothing that identifies the user's network or robot."""

import json

from pytest_homeassistant.common import MockConfigEntry

from custom_components.zoozee.diagnostics import async_get_config_entry_diagnostics
from homeassistant.core import HomeAssistant

from .conftest import DEVICE_ID, HOST  # noqa: TID251 - The fake robot and captured constants are shared from conftest.


async def test_diagnostics_are_redacted(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
) -> None:
    """The host, device ID, login, MAC and Wi-Fi details never appear in the download."""
    diagnostics = await async_get_config_entry_diagnostics(hass, init_integration)

    assert diagnostics["coordinator"]["connected"] is True
    assert diagnostics["coordinator"]["state"]["battery"] == 78
    text = json.dumps(diagnostics)
    for secret in (HOST, DEVICE_ID, "lambot123", "Lambot", "20:4E:F6:00:00:01", "test-network"):
        assert secret not in text
