"""Config flow for zoozee: find the robot on its own broker, then identify it by MAC address."""

from collections.abc import Awaitable, Callable
from typing import Any

from custom_components.zoozee.api import ZoozeeApiClientAuthenticationError, ZoozeeApiClientError
from custom_components.zoozee.const import CONF_DEVICE_ID, DOMAIN, LOGGER, MANUFACTURER, MODEL
from homeassistant import config_entries

from .schemas import flatten_connection, get_connection_schema, get_device_id_schema
from .validators import async_discover, async_identify

TITLE = f"{MANUFACTURER} {MODEL}"


async def _attempt[T](call: Callable[[], Awaitable[T]], errors: dict[str, str], field: str = "base") -> T | None:
    """
    Run one connection check and record what went wrong in `errors`.

    Returns:
        The check's result, or None when it failed.

    """
    try:
        return await call()
    except ZoozeeApiClientAuthenticationError:
        errors["base"] = "invalid_auth"
    except ZoozeeApiClientError:
        errors[field] = "cannot_connect" if field == "base" else "no_reply"
    except Exception:  # noqa: BLE001 - Anything unexpected still has to reach the form.
        LOGGER.exception("Unexpected exception")
        errors["base"] = "unknown"
    return None


class ZoozeeConfigFlowHandler(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the config flow for zoozee."""

    VERSION = 1

    def __init__(self) -> None:
        """Start with no connection details."""
        self._connection: dict[str, Any] = {}

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """
        Ask for the robot's address, then listen for its device ID.

        Returns:
            The form, the manual device ID step, or the created entry.

        """
        errors: dict[str, str] = {}
        if user_input is not None:
            self._connection = flatten_connection(user_input)
            connection = self._connection
            device_id = await _attempt(lambda: async_discover(connection), errors)
            if not errors:
                if device_id is None:
                    return await self.async_step_device_id()
                return await self._async_create(device_id, errors)

        return self.async_show_form(
            step_id="user",
            data_schema=get_connection_schema(user_input),
            errors=errors,
        )

    async def async_step_device_id(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """
        Ask for the device ID when the robot did not announce it in time.

        Returns:
            The form, or the created entry.

        """
        errors: dict[str, str] = {}
        if user_input is not None:
            result = await self._async_create(user_input[CONF_DEVICE_ID].strip(), errors, field=CONF_DEVICE_ID)
            if not errors:
                return result

        return self.async_show_form(
            step_id="device_id",
            data_schema=self.add_suggested_values_to_schema(get_device_id_schema(), user_input),
            errors=errors,
            description_placeholders={"host": self._connection.get("host", "")},
        )

    async def async_step_reconfigure(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """
        Change the robot's address or broker login, after checking it is still the same robot.

        Returns:
            The form, or the abort that follows the entry update.

        """
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            connection = flatten_connection(user_input)
            device_id = entry.data[CONF_DEVICE_ID]
            mac = await _attempt(lambda: async_identify(connection, device_id), errors)
            if mac is not None:
                await self.async_set_unique_id(mac)
                self._abort_if_unique_id_mismatch(reason="wrong_device")
                return self.async_update_reload_and_abort(entry, data_updates=connection)

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=get_connection_schema(user_input or entry.data),
            errors=errors,
            description_placeholders={"name": entry.title},
        )

    async def _async_create(
        self,
        device_id: str,
        errors: dict[str, str],
        field: str = "base",
    ) -> config_entries.ConfigFlowResult:
        """
        Identify the robot and create its entry, or record why that failed.

        Returns:
            The created entry, or the user form again when the robot did not answer.

        """
        connection = self._connection
        mac = await _attempt(lambda: async_identify(connection, device_id), errors, field)
        if mac is None:
            if field != "base":
                return self.async_show_form(step_id="device_id", data_schema=get_device_id_schema(), errors=errors)
            return self.async_show_form(
                step_id="user",
                data_schema=get_connection_schema(connection),
                errors=errors,
            )
        await self.async_set_unique_id(mac)
        self._abort_if_unique_id_configured(updates={**connection, CONF_DEVICE_ID: device_id})
        return self.async_create_entry(title=TITLE, data={**connection, CONF_DEVICE_ID: device_id})


__all__ = ["ZoozeeConfigFlowHandler"]
