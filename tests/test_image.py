"""The map image follows the robot's map, path and position."""

from datetime import timedelta
import io

from freezegun.api import FrozenDateTimeFactory
from PIL import Image
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.zoozee.api.protocol import Message
from homeassistant.components.image import async_get_image
from homeassistant.const import STATE_UNKNOWN
from homeassistant.core import HomeAssistant

from .conftest import FakeZoozeeClient, map_payload  # noqa: TID251 - The fake robot and captured constants are shared from conftest.

MAP = "image.zoozee_z70_map"


@pytest.mark.usefixtures("init_integration")
async def test_map_image(hass: HomeAssistant, mock_api: FakeZoozeeClient) -> None:
    """The robot's map is requested at setup and served as a PNG."""
    assert (42, {"e_map": True, "s_map": False}) in mock_api.sent
    assert (88, {"id": "ha", "command": "require"}) in mock_api.sent
    assert hass.states.get(MAP).state != STATE_UNKNOWN

    image = await async_get_image(hass, MAP)

    assert image.content_type == "image/png"
    assert Image.open(io.BytesIO(image.content)).format == "PNG"


async def test_map_changes(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    mock_api: FakeZoozeeClient,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A new tile changes the picture; a repeated report does not."""
    before = hass.states.get(MAP).state

    freezer.tick(timedelta(seconds=5))
    mock_api.push(Message(code=7, payload=map_payload(bytes((127,)) * 4, width=2, height=2, origin=(-1.95, -0.95))))
    await hass.async_block_till_done()
    after = hass.states.get(MAP).state
    assert after != before

    freezer.tick(timedelta(seconds=5))
    mock_api.push(Message(code=7, payload=map_payload(bytes((127,)) * 4, width=2, height=2, origin=(-1.95, -0.95))))
    await hass.async_block_till_done()
    assert hass.states.get(MAP).state == after

    freezer.tick(timedelta(seconds=5))
    mock_api.push(Message(code=2, payload={"an": 4, "ms": [[0, 0]], "pt": [[-1.0, 0.0], [0.0, 0.0]], "st": 1}))
    await hass.async_block_till_done()
    assert hass.states.get(MAP).state != after
    assert init_integration.runtime_data.coordinator.state.path == ((-1.0, 0.0), (0.0, 0.0))


async def test_no_map_yet(hass: HomeAssistant, mock_api: FakeZoozeeClient, config_entry: MockConfigEntry) -> None:
    """Until the robot sends a map, the image has no picture and its state is unknown."""
    mock_api.map_reports = []
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get(MAP).state == STATE_UNKNOWN


@pytest.mark.usefixtures("init_integration")
async def test_map_requested_after_cleaning(hass: HomeAssistant, mock_api: FakeZoozeeClient) -> None:
    """When a clean ends, the whole map and the rooms are asked for again."""
    mock_api.push(Message(code=22, payload=6))
    await hass.async_block_till_done()
    mock_api.sent.clear()

    mock_api.push(Message(code=22, payload=1))
    await hass.async_block_till_done()

    assert (42, {"e_map": True, "s_map": False}) in mock_api.sent
    assert (88, {"id": "ha", "command": "require"}) in mock_api.sent


@pytest.mark.usefixtures("init_integration")
async def test_bad_map_is_ignored(hass: HomeAssistant, mock_api: FakeZoozeeClient) -> None:
    """A map that does not decode leaves the last good one in place."""
    before = hass.states.get(MAP).state
    mock_api.push(Message(code=17, payload={"dimension_x": 1}))
    await hass.async_block_till_done()
    assert hass.states.get(MAP).state == before


async def test_trail(hass: HomeAssistant, init_integration: MockConfigEntry, mock_api: FakeZoozeeClient) -> None:
    """The trail is asked for while cleaning, grows from where it left off and starts over with a new run."""
    state = init_integration.runtime_data.coordinator.state
    assert (53, 0) in mock_api.sent

    mock_api.push(Message(code=19, payload={"d": [[88888888.0, 88888888.0], [-1.0, 0.0], [-0.9, 0.0]], "i": 0, "s": 7}))
    mock_api.push(Message(code=19, payload={"d": [[-0.8, 0.1]], "i": 3, "s": 7}))
    mock_api.push(Message(code=19, payload={"d": [[5.0, 5.0]], "i": 9, "s": 7}))
    await hass.async_block_till_done()
    assert state.track == (None, (-1.0, 0.0), (-0.9, 0.0), (-0.8, 0.1))

    image = await async_get_image(hass, MAP)
    assert Image.open(io.BytesIO(image.content)).format == "PNG"

    mock_api.reports = [Message(code=22, payload=6)]
    mock_api.push(Message(code=22, payload=6))
    mock_api.sent.clear()
    await init_integration.runtime_data.coordinator.async_refresh()
    assert (53, 4) in mock_api.sent

    mock_api.push(Message(code=19, payload={"d": [[1.0, 1.0]], "i": 4, "s": 8}))
    assert state.track == ()
    assert state.track_run == 8
