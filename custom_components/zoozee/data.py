"""
Runtime data types for zoozee.

Access pattern: entry.runtime_data.client / entry.runtime_data.coordinator
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.loader import Integration

    from .api import ZoozeeApiClient
    from .coordinator import ZoozeeDataUpdateCoordinator


type ZoozeeConfigEntry = ConfigEntry[ZoozeeData]


@dataclass
class ZoozeeData:
    """Runtime data stored on the config entry after a successful setup."""

    client: ZoozeeApiClient
    coordinator: ZoozeeDataUpdateCoordinator
    integration: Integration
