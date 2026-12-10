"""Service action registration for zoozee."""

from typing import TYPE_CHECKING

import probatio

from custom_components.zoozee.const import DOMAIN
from homeassistant.components.vacuum import DOMAIN as VACUUM_DOMAIN
from homeassistant.core import callback
from homeassistant.helpers import service

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

SERVICE_GO_TO = "go_to"
ATTR_X = "x"
ATTR_Y = "y"


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the integration's service actions once, at component level."""
    service.async_register_platform_entity_service(
        hass,
        DOMAIN,
        SERVICE_GO_TO,
        entity_domain=VACUUM_DOMAIN,
        schema={
            probatio.Required(ATTR_X): probatio.Coerce(float),
            probatio.Required(ATTR_Y): probatio.Coerce(float),
        },
        func="async_go_to",
    )
