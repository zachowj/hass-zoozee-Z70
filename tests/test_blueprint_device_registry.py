"""Tests for Home Assistant 2026.8 config-entry-scoped device ownership."""

from pytest_homeassistant.common import MockConfigEntry

from custom_components.zoozee.const import DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from .conftest import ENTRY_DATA, MAC, FakeZoozeeClient  # noqa: TID251 - The fake robot and captured constants are shared from conftest.


async def test_entry_owns_its_own_device(init_integration: MockConfigEntry, hass: HomeAssistant) -> None:
    """A loaded entry registers exactly one device, owned by that entry and identified by the robot's MAC."""
    assert init_integration.state is ConfigEntryState.LOADED

    devices = dr.async_entries_for_config_entry(dr.async_get(hass), init_integration.entry_id)

    assert len(devices) == 1
    assert devices[0].config_entry_id == init_integration.entry_id
    assert devices[0].identifiers == {(DOMAIN, MAC)}
    assert devices[0].model == "Z70"
    assert devices[0].sw_version == "4.0.0_1867_dev-sdp_vre-20220215"


async def test_two_entries_get_separate_devices(
    hass: HomeAssistant,
    mock_api: FakeZoozeeClient,
    init_integration: MockConfigEntry,
) -> None:
    """Two robots never share a device, and entry-scoped lookups keep them apart."""
    second_mac = "20:4e:f6:00:00:02"
    second_entry = MockConfigEntry(domain=DOMAIN, title="Second", unique_id=second_mac, data=ENTRY_DATA)
    second_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(second_entry.entry_id)
    await hass.async_block_till_done()

    device_registry = dr.async_get(hass)
    first_device = device_registry.async_get_device_by_identifier((DOMAIN, MAC), init_integration.entry_id)
    second_device = device_registry.async_get_device_by_identifier((DOMAIN, second_mac), second_entry.entry_id)

    assert first_device is not None
    assert second_device is not None
    assert first_device.id != second_device.id
