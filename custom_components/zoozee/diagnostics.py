"""
Diagnostics support for zoozee.

https://contributors.home-assistant.io/core/integrations/diagnostics/
"""

from dataclasses import asdict
from typing import TYPE_CHECKING, Any

from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.redact import async_redact_data

from .api.map_decoder import MapLayer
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
        not read yet are listed by their code, with map data and network details redacted. Maps, the trail, the route
        and the virtual walls are summarised, never included: they are the layout of the user's home.

    """
    coordinator = entry.runtime_data.coordinator
    state = asdict(coordinator.state)
    state["extra"] = {str(code): payload for code, payload in state["extra"].items()}
    state["floor_map"] = _describe_map(coordinator.state.floor_map)
    state["room_map"] = _describe_map(coordinator.state.room_map)
    state["path"] = f"{len(coordinator.state.path)} points"
    state["track"] = f"{len(coordinator.state.track)} points"
    state["virtual_walls"] = f"{len(coordinator.state.virtual_walls)} walls"
    for key in ("do_not_disturb_start", "do_not_disturb_end"):
        state[key] = value.isoformat() if (value := state[key]) is not None else None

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


def _describe_map(layer: MapLayer | None) -> dict[str, Any] | None:
    if layer is None:
        return None
    return {
        "width": layer.width,
        "height": layer.height,
        "resolution": layer.resolution,
        "known_cells": sum(1 for cell in layer.cells if cell),
    }
