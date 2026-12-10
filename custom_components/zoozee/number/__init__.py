"""Number platform for zoozee."""

from typing import TYPE_CHECKING

from .volume import ENTITY_DESCRIPTION, ZoozeeVolume

# Settings go to one robot over one connection; send them one at a time.
PARALLEL_UPDATES = 1

if TYPE_CHECKING:
    from custom_components.zoozee.data import ZoozeeConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ZoozeeConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the number platform."""
    async_add_entities([ZoozeeVolume(entry.runtime_data.coordinator, ENTITY_DESCRIPTION)])
