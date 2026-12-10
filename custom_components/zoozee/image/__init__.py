"""Image platform for zoozee."""

from typing import TYPE_CHECKING

from .map import ENTITY_DESCRIPTION, ZoozeeMapImage

# Read-only platform: the coordinator already serializes the fetch.
PARALLEL_UPDATES = 0

if TYPE_CHECKING:
    from custom_components.zoozee.data import ZoozeeConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ZoozeeConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the image platform."""
    async_add_entities([ZoozeeMapImage(hass, entry.runtime_data.coordinator, ENTITY_DESCRIPTION)])
