"""Connection checks for the config flow: find the robot's device ID, then confirm it answers."""

from collections.abc import Mapping
from typing import Any

from custom_components.zoozee.api import async_discover_device_id, async_get_network_info
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME
from homeassistant.helpers.device_registry import format_mac


async def async_discover(connection: Mapping[str, Any]) -> str | None:
    """
    Listen on the broker for the first topic that names a robot.

    Returns:
        The device ID, or None when the robot stayed quiet.

    Raises:
        ZoozeeApiClientError: If the broker cannot be reached or rejects the login.

    """
    return await async_discover_device_id(
        connection[CONF_HOST],
        connection[CONF_PORT],
        connection[CONF_USERNAME],
        connection[CONF_PASSWORD],
    )


async def async_identify(connection: Mapping[str, Any], device_id: str) -> str:
    """
    Ask the robot for its MAC address, which proves commands reach it and reports come back.

    Returns:
        The MAC, normalised with `format_mac`.

    Raises:
        ZoozeeApiClientError: If the broker cannot be reached, rejects the login, or the robot does not answer.
        ValueError: If the robot's answer carries no MAC.

    """
    info = await async_get_network_info(
        connection[CONF_HOST],
        connection[CONF_PORT],
        connection[CONF_USERNAME],
        connection[CONF_PASSWORD],
        device_id,
    )
    if not isinstance(mac := info.get("mac"), str) or not mac:
        msg = "The robot reported no MAC address"
        raise ValueError(msg)
    return format_mac(mac)
