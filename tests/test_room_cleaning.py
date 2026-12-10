"""Cleaning rooms and regions through Home Assistant's areas."""

from typing import Any

import pytest

from custom_components.zoozee.api.protocol import Message
from homeassistant.components.vacuum import DATA_COMPONENT, DOMAIN as VACUUM_DOMAIN, Segment
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er, issue_registry as ir

from .conftest import FakeZoozeeClient  # noqa: TID251 - The fake robot and captured constants are shared from conftest.

ENTITY_ID = "vacuum.zoozee_z70"
SEGMENTS = [
    {"id": "room_1", "name": "Room 1", "group": None},
    {"id": "room_2", "name": "Room 2", "group": None},
    {"id": "region_1697398288", "name": "office", "group": None},
]
AREA_MAPPING = {
    "kitchen": ["room_2"],
    "living_room": ["room_1"],
    "office": ["region_1697398288"],
}


def _map_areas(hass: HomeAssistant, mapping: dict[str, list[str]] = AREA_MAPPING) -> None:
    er.async_get(hass).async_update_entity_options(
        ENTITY_ID, VACUUM_DOMAIN, {"area_mapping": mapping, "last_seen_segments": SEGMENTS}
    )


async def _clean_area(hass: HomeAssistant, *areas: str) -> None:
    await hass.services.async_call(
        VACUUM_DOMAIN, "clean_area", {ATTR_ENTITY_ID: ENTITY_ID, "cleaning_area_id": list(areas)}, blocking=True
    )


@pytest.mark.usefixtures("init_integration")
async def test_segments(hass: HomeAssistant, mock_api: FakeZoozeeClient) -> None:
    """The robot's rooms and named regions are offered as segments, asked for at setup."""
    assert (102, {"id": "ha", "command": "get"}) in mock_api.sent
    assert (64, None) in mock_api.sent

    entity = hass.data[DATA_COMPONENT].get_entity(ENTITY_ID)
    assert entity is not None
    assert await entity.async_get_segments() == [Segment(**segment) for segment in SEGMENTS]


@pytest.mark.usefixtures("init_integration")
@pytest.mark.parametrize(
    ("areas", "expected"),
    [
        (
            ("living_room", "kitchen"),
            (
                88,
                {
                    "id": "ha",
                    "command": "start_smart_sweep",
                    "param": {"sweep_areas": [{"id": 1, "number": 1}, {"id": 2, "number": 2}]},
                },
            ),
        ),
        (("office",), (68, [{"id": 1697398288, "number": 1}])),
    ],
)
async def test_clean_area(
    hass: HomeAssistant, mock_api: FakeZoozeeClient, areas: tuple[str, ...], expected: tuple[int, Any]
) -> None:
    """Rooms start a smart sweep and regions a region clean, in the order the areas were given."""
    _map_areas(hass)
    mock_api.sent.clear()
    await _clean_area(hass, *areas)
    assert mock_api.sent == [expected]


@pytest.mark.usefixtures("init_integration")
async def test_rooms_and_regions_are_not_mixed(hass: HomeAssistant, mock_api: FakeZoozeeClient) -> None:
    """The robot cannot clean rooms and regions in one go, so the request is refused."""
    _map_areas(hass)
    mock_api.sent.clear()
    with pytest.raises(ServiceValidationError):
        await _clean_area(hass, "living_room", "office")
    assert mock_api.sent == []


@pytest.mark.usefixtures("init_integration")
async def test_unknown_segment(hass: HomeAssistant, mock_api: FakeZoozeeClient) -> None:
    """An area mapped to a room the robot no longer has is refused."""
    _map_areas(hass, {"hall": ["room_9"]})
    mock_api.sent.clear()
    with pytest.raises(ServiceValidationError):
        await _clean_area(hass, "hall")
    assert mock_api.sent == []


@pytest.mark.usefixtures("init_integration")
async def test_changed_rooms_raise_a_repair(hass: HomeAssistant, mock_api: FakeZoozeeClient) -> None:
    """When the robot's rooms change after the areas were mapped, the user is asked to map them again."""
    _map_areas(hass)
    issues = ir.async_get(hass)
    mock_api.push(Message(code=3, payload=55))
    await hass.async_block_till_done()
    assert not issues.issues

    mock_api.push(Message(code=102, payload={"command": "get", "data": {"smart_areas": [{"id": 1, "label": ""}]}}))
    await hass.async_block_till_done()
    assert any(issue.startswith("segments_changed") for _, issue in issues.issues)


async def test_room_centers(hass: HomeAssistant, init_integration: Any) -> None:
    """Each room keeps the center the robot reports, where the map draws its number."""
    rooms = init_integration.runtime_data.coordinator.state.rooms
    assert [(room.id, room.center) for room in rooms] == [(1, (0.6, 3.72)), (2, (0.36, -0.84))]
