"""Config flow schemas for the user, device ID and reconfigure steps."""

from collections.abc import Mapping
from typing import Any

import probatio

from custom_components.zoozee.api.protocol import DEFAULT_PASSWORD, DEFAULT_PORT, DEFAULT_USERNAME
from custom_components.zoozee.const import CONF_DEVICE_ID
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector

SECTION_ADVANCED = "advanced"

_TEXT = selector.TextSelector()
_PASSWORD = selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD))
_PORT = selector.NumberSelector(
    selector.NumberSelectorConfig(min=1, max=65535, step=1, mode=selector.NumberSelectorMode.BOX),
)


def get_connection_schema(defaults: Mapping[str, Any] | None = None) -> probatio.Schema:
    """
    Build the schema for the user and reconfigure steps.

    Args:
        defaults: The flat entry data, or a previous submission, used to pre-fill the form.

    Returns:
        The host field, and the broker's port and login in a collapsed section.

    """
    defaults = defaults or {}
    advanced = defaults.get(SECTION_ADVANCED, defaults)
    return probatio.Schema(
        {
            probatio.Required(CONF_HOST, default=defaults.get(CONF_HOST, probatio.UNDEFINED)): _TEXT,
            probatio.Required(SECTION_ADVANCED): section(
                probatio.Schema(
                    {
                        probatio.Required(CONF_PORT, default=advanced.get(CONF_PORT, DEFAULT_PORT)): _PORT,
                        probatio.Required(CONF_USERNAME, default=advanced.get(CONF_USERNAME, DEFAULT_USERNAME)): _TEXT,
                        probatio.Required(
                            probatio.Secret(CONF_PASSWORD), default=advanced.get(CONF_PASSWORD, DEFAULT_PASSWORD)
                        ): _PASSWORD,
                    },
                ),
                {"collapsed": True},
            ),
        },
    )


def get_device_id_schema() -> probatio.Schema:
    """
    Build the schema for entering the device ID by hand.

    Returns:
        The device ID field.

    """
    return probatio.Schema({probatio.Required(CONF_DEVICE_ID): _TEXT})


def flatten_connection(user_input: Mapping[str, Any]) -> dict[str, Any]:
    """
    Turn a submission of the connection form into flat entry data.

    Returns:
        Host, port, username and password at the top level, the port as an integer.

    """
    advanced = user_input[SECTION_ADVANCED]
    return {
        CONF_HOST: user_input[CONF_HOST].strip(),
        CONF_PORT: int(advanced[CONF_PORT]),
        CONF_USERNAME: advanced[CONF_USERNAME],
        CONF_PASSWORD: advanced[CONF_PASSWORD],
    }


__all__ = [
    "SECTION_ADVANCED",
    "flatten_connection",
    "get_connection_schema",
    "get_device_id_schema",
]
