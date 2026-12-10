"""Config flow: find the robot, identify it by MAC, and keep it unique."""

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.zoozee.api import ZoozeeApiClientAuthenticationError, ZoozeeApiClientCommunicationError
from custom_components.zoozee.api.protocol import DEFAULT_PASSWORD, DEFAULT_PORT, DEFAULT_USERNAME
from custom_components.zoozee.const import CONF_DEVICE_ID, DOMAIN
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from .conftest import DEVICE_ID, ENTRY_DATA, HOST, MAC  # noqa: TID251 - The fake robot and captured constants are shared from conftest.

VALIDATORS = "custom_components.zoozee.config_flow_handler.validators.connection"
USER_INPUT = {
    CONF_HOST: HOST,
    "advanced": {CONF_PORT: DEFAULT_PORT, CONF_USERNAME: DEFAULT_USERNAME, CONF_PASSWORD: DEFAULT_PASSWORD},
}
NETWORK_INFO = {"ip": HOST, "mac": "20:4E:F6:00:00:01", "ssid": "test-network"}


@pytest.fixture
def mock_discover() -> Generator[AsyncMock]:
    """Make the robot announce its device ID."""
    with patch(f"{VALIDATORS}.async_discover_device_id", return_value=DEVICE_ID) as mock:
        yield mock


@pytest.fixture
def mock_identify() -> Generator[AsyncMock]:
    """Make the robot answer the network info request."""
    with patch(f"{VALIDATORS}.async_get_network_info", return_value=NETWORK_INFO) as mock:
        yield mock


@pytest.fixture(autouse=True)
def mock_setup_entry() -> Generator[AsyncMock]:
    """Keep the created entry from connecting anywhere."""
    with patch("custom_components.zoozee.async_setup_entry", return_value=None) as mock:
        yield mock


async def _start(hass: HomeAssistant) -> dict[str, Any]:
    return await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})


@pytest.mark.usefixtures("mock_discover", "mock_identify")
async def test_discovered(hass: HomeAssistant) -> None:
    """The robot announces its ID and the entry is created with the MAC as unique ID."""
    result = await _start(hass)
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Zoozee Z70"
    assert result["data"] == ENTRY_DATA
    assert result["result"].unique_id == MAC


@pytest.mark.usefixtures("mock_identify")
async def test_manual_device_id(hass: HomeAssistant) -> None:
    """When the robot stays quiet, the device ID is entered by hand."""
    with patch(f"{VALIDATORS}.async_discover_device_id", return_value=None):
        result = await _start(hass)
        result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "device_id"

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_DEVICE_ID: f" {DEVICE_ID} "})

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_DEVICE_ID] == DEVICE_ID


async def test_manual_device_id_wrong(hass: HomeAssistant) -> None:
    """A device ID nothing answers to is reported on its field."""
    with (
        patch(f"{VALIDATORS}.async_discover_device_id", return_value=None),
        patch(f"{VALIDATORS}.async_get_network_info", side_effect=ZoozeeApiClientCommunicationError),
    ):
        result = await _start(hass)
        result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_DEVICE_ID: "nope"})

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "device_id"
    assert result["errors"] == {CONF_DEVICE_ID: "no_reply"}


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (ZoozeeApiClientCommunicationError, "cannot_connect"),
        (ZoozeeApiClientAuthenticationError, "invalid_auth"),
        (RuntimeError, "unknown"),
    ],
)
@pytest.mark.usefixtures("mock_identify")
async def test_discovery_errors(hass: HomeAssistant, error: type[Exception], expected: str) -> None:
    """Broker failures are shown on the form, and the flow recovers once they are fixed."""
    result = await _start(hass)
    with patch(f"{VALIDATORS}.async_discover_device_id", side_effect=error):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": expected}

    with patch(f"{VALIDATORS}.async_discover_device_id", return_value=DEVICE_ID):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.usefixtures("mock_discover")
async def test_identify_error(hass: HomeAssistant) -> None:
    """A robot that is announced but does not answer is reported on the user form."""
    with patch(f"{VALIDATORS}.async_get_network_info", side_effect=ZoozeeApiClientCommunicationError):
        result = await _start(hass)
        result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {"base": "cannot_connect"}


@pytest.mark.usefixtures("mock_discover", "mock_identify")
async def test_already_configured(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    """The same robot cannot be added twice; its stored address is updated instead."""
    config_entry.add_to_hass(hass)
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {**USER_INPUT, CONF_HOST: "192.0.2.20"})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert config_entry.data[CONF_HOST] == "192.0.2.20"


@pytest.mark.usefixtures("mock_identify")
async def test_reconfigure(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    """The robot's address can be changed when it is still the same robot."""
    config_entry.add_to_hass(hass)
    result = await config_entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {**USER_INPUT, CONF_HOST: "192.0.2.30"})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert config_entry.data[CONF_HOST] == "192.0.2.30"


async def test_reconfigure_wrong_device(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    """An address that answers with another robot's MAC is refused."""
    config_entry.add_to_hass(hass)
    result = await config_entry.start_reconfigure_flow(hass)
    with patch(f"{VALIDATORS}.async_get_network_info", return_value={**NETWORK_INFO, "mac": "20:4E:F6:00:00:09"}):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "wrong_device"
    assert config_entry.data[CONF_HOST] == HOST
