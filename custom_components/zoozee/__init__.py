"""
Custom integration to control a Zoozee Z70 robot vacuum locally, through the MQTT broker that runs on the robot.

For more details about this integration, please refer to:
https://github.com/zachowj/hass-zoozee-Z70
"""

from typing import TYPE_CHECKING

from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME, Platform
import homeassistant.helpers.config_validation as cv
from homeassistant.loader import async_get_loaded_integration

from .api import ZoozeeClient
from .const import CONF_DEVICE_ID, DOMAIN
from .coordinator import ZoozeeDataUpdateCoordinator
from .data import ZoozeeData
from .service_actions import async_setup_services

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import ZoozeeConfigEntry

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.IMAGE,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TIME,
    Platform.VACUUM,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """
    Register the service actions.

    Returns:
        True once the actions are registered.

    """
    async_setup_services(hass)
    return True


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ZoozeeConfigEntry,
) -> None:
    """Connect to the robot, wait for its first report, then forward every platform."""
    client = ZoozeeClient(
        host=entry.data[CONF_HOST],
        port=entry.data[CONF_PORT],
        username=entry.data[CONF_USERNAME],
        password=entry.data[CONF_PASSWORD],
        device_id=entry.data[CONF_DEVICE_ID],
    )
    coordinator = ZoozeeDataUpdateCoordinator(hass, entry, client)

    entry.runtime_data = ZoozeeData(
        integration=async_get_loaded_integration(hass, entry.domain),
        coordinator=coordinator,
    )

    await coordinator.async_config_entry_first_refresh()

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)


async def async_unload_entry(
    hass: HomeAssistant,
    entry: ZoozeeConfigEntry,
) -> None:
    """Unload a config entry; the connection loop is cancelled with the entry's background tasks."""
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)
