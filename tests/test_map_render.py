"""The renderer draws the floor plan by room, with the markers in the right place."""

import io

from PIL import Image

from custom_components.zoozee.api.map_decoder import MapLayer, parse_map
from custom_components.zoozee.entity_utils.map_render import MapMarkers, render_map

from .conftest import floor_cells, map_payload, room_cells  # noqa: TID251 - The fake robot and captured constants are shared from conftest.

ROBOT = (229, 72, 77, 255)
DOCK = (48, 164, 108, 255)


def _draw(rooms: MapLayer | None, markers: MapMarkers) -> Image.Image:
    png = render_map(parse_map(map_payload(floor_cells())), rooms, markers)
    return Image.open(io.BytesIO(png)).convert("RGBA")


def test_render_crops_and_colours_rooms() -> None:
    """The picture is cropped to the walls, unknown space is transparent and each room has its own colour."""
    image = _draw(parse_map(map_payload(room_cells())), MapMarkers())

    assert image.getpixel((0, 0))[3] == 0
    west = image.getpixel((image.width // 4, image.height // 2))
    east = image.getpixel((image.width * 3 // 4, image.height // 2))
    assert west[3] == east[3] == 255
    assert west != east
    assert image.width > image.height


def test_render_without_rooms() -> None:
    """Without a room map, or one that does not line up, the floor is one colour."""
    misaligned = parse_map(map_payload(room_cells(), origin=(0.0, 0.0)))
    for rooms in (None, misaligned):
        image = _draw(rooms, MapMarkers())
        west = image.getpixel((image.width // 4, image.height // 2))
        east = image.getpixel((image.width * 3 // 4, image.height // 2))
        assert west == east


def test_render_markers() -> None:
    """The robot and the dock are drawn where the robot says they are; north is up."""
    plain = _draw(None, MapMarkers())
    image = _draw(None, MapMarkers(path=[(-1.5, 0.0), (0.0, 0.0)], robot=(-1.0, 0.5, 0.0), dock=(0.5, -0.5)))

    pixels = image.get_flattened_data()
    robot = [index for index, pixel in enumerate(pixels) if pixel == ROBOT]
    dock = [index for index, pixel in enumerate(pixels) if pixel == DOCK]
    assert robot
    assert dock
    robot_x, robot_y = robot[len(robot) // 2] % image.width, robot[len(robot) // 2] // image.width
    dock_x, dock_y = dock[len(dock) // 2] % image.width, dock[len(dock) // 2] // image.width
    assert robot_x < dock_x
    assert robot_y < dock_y
    assert image.size == plain.size


def test_render_trail_with_breaks() -> None:
    """Each unbroken stretch of the trail is drawn; a break leaves a gap and a lone point draws nothing."""
    plain = _draw(None, MapMarkers())
    trail = _draw(None, MapMarkers(track=[None, (-1.5, 0.0), (0.0, 0.0), None, (0.5, 0.5)]))
    white = (255, 255, 255, 255)
    assert white not in plain.get_flattened_data()
    assert white in trail.get_flattened_data()


def test_render_labels() -> None:
    """Room numbers are drawn at their centers."""
    plain = _draw(None, MapMarkers())
    labelled = _draw(None, MapMarkers(labels=[("1", -1.0, 0.0), ("2", 0.5, 0.0)]))
    assert plain.tobytes() != labelled.tobytes()


def test_render_virtual_walls() -> None:
    """Virtual walls are drawn as lines in their own colour."""
    wall = (178, 34, 52, 255)
    plain = _draw(None, MapMarkers())
    walled = _draw(None, MapMarkers(virtual_walls=[((-1.5, 0.0), (0.0, 0.0))]))
    assert wall not in plain.get_flattened_data()
    assert wall in walled.get_flattened_data()
