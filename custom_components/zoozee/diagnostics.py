"""
Diagnostics support for zoozee.

https://contributors.home-assistant.io/core/integrations/diagnostics/
"""

from dataclasses import asdict
from typing import TYPE_CHECKING, Any

from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.redact import async_redact_data

from .const import CONF_DEVICE_ID

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import ZoozeeConfigEntry

TO_REDACT = {
    CONF_DEVICE_ID,
    CONF_HOST,
    CONF_PASSWORD,
    CONF_USERNAME,
    "ip",
    "ip_address",
    "mac",
    "map_data",
    "ssid",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: ZoozeeConfigEntry,
) -> dict[str, Any]:
    """
    Return diagnostics for a config entry.

    Returns:
        The redacted entry, the connection status and everything the robot has reported. Reports the integration does
        not read yet are listed by their code, with map data and network details redacted.

    """
    coordinator = entry.runtime_data.coordinator
    state = asdict(coordinator.state)
    state["extra"] = {str(code): payload for code, payload in state["extra"].items()}

    return {
        "entry": {
            "version": entry.version,
            "minor_version": entry.minor_version,
            "state": str(entry.state),
            "data": async_redact_data(entry.data, TO_REDACT),
        },
        "coordinator": {
            "connected": coordinator.client.connected,
            "last_update_success": coordinator.last_update_success,
            "update_interval": str(coordinator.update_interval),
            "last_exception": str(coordinator.last_exception) if coordinator.last_exception else None,
            "state": async_redact_data(state, TO_REDACT),
        },
    }
