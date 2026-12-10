"""Draw the robot's map as a PNG: floor coloured by room, walls, virtual walls, the cleaning path, the dock and the robot."""

from collections.abc import Sequence
from dataclasses import dataclass
import io
import math

from PIL import Image, ImageDraw, ImageFont

from custom_components.zoozee.api.map_decoder import MapLayer

_FLOOR_MIN = 20
_WALL_MAX = -20
_MARGIN_CELLS = 4
_TARGET_SIZE = 800
_MAX_SCALE = 8

_UNKNOWN, _FLOOR, _WALL, _FIRST_ROOM = 0, 1, 2, 3
_ROOM_COLOURS = (
    (126, 180, 232),
    (247, 178, 103),
    (140, 207, 145),
    (214, 154, 214),
    (240, 214, 110),
    (124, 207, 207),
    (232, 140, 140),
    (176, 160, 232),
)
_PALETTE = [
    (0, 0, 0),
    (216, 222, 229),
    (60, 70, 80),
    *_ROOM_COLOURS,
]
_TRACK_COLOUR = (255, 255, 255, 255)
_ROUTE_COLOUR = (60, 70, 80, 255)
_DOCK_COLOUR = (48, 164, 108, 255)
_ROBOT_COLOUR = (229, 72, 77, 255)
_OUTLINE_COLOUR = (255, 255, 255, 255)
_LABEL_COLOUR = (60, 70, 80, 255)
_VIRTUAL_WALL_COLOUR = (178, 34, 52, 255)


def _signed(value: int) -> int:
    return value - 256 if value > 127 else value


_CELL_TABLE = bytes(
    _FLOOR if _signed(v) >= _FLOOR_MIN else _WALL if _signed(v) <= _WALL_MAX else _UNKNOWN for v in range(256)
)
_ROOM_TABLE = bytes(_FIRST_ROOM + (v - 1) % len(_ROOM_COLOURS) if v else _FLOOR for v in range(256))


@dataclass(frozen=True, slots=True)
class MapMarkers:
    """
    What is drawn over the floor plan, in map metres.

    `track` is where the robot has been, with None where the trail breaks; `path` is the route it is about to take.
    `labels` are texts drawn centered on a point, such as room numbers. `virtual_walls` are the lines the robot
    will not cross, each from one end to the other.
    """

    track: Sequence[tuple[float, float] | None] = ()
    path: Sequence[tuple[float, float]] = ()
    robot: tuple[float, float, float] | None = None
    dock: tuple[float, float] | None = None
    labels: Sequence[tuple[str, float, float]] = ()
    virtual_walls: Sequence[tuple[tuple[float, float], tuple[float, float]]] = ()


def _aligned(floor: MapLayer, rooms: MapLayer) -> bool:
    return (
        rooms.width == floor.width
        and rooms.height == floor.height
        and math.isclose(rooms.resolution, floor.resolution, rel_tol=1e-3)
        and abs(rooms.origin_x - floor.origin_x) < floor.resolution / 2
        and abs(rooms.origin_y - floor.origin_y) < floor.resolution / 2
    )


def _cells(floor: MapLayer, rooms: MapLayer | None) -> bytes:
    cells = floor.cells.translate(_CELL_TABLE)
    if rooms is None or not _aligned(floor, rooms):
        return cells
    room_cells = rooms.cells.translate(_ROOM_TABLE)
    return bytes(room if cell == _FLOOR else cell for cell, room in zip(cells, room_cells, strict=True))


def _segments(track: Sequence[tuple[float, float] | None]) -> list[list[tuple[float, float]]]:
    segments: list[list[tuple[float, float]]] = [[]]
    for point in track:
        if point is None:
            segments.append([])
        else:
            segments[-1].append(point)
    return [segment for segment in segments if len(segment) > 1]


def render_map(floor: MapLayer, rooms: MapLayer | None, markers: MapMarkers) -> bytes:
    """
    Draw the map, cropped to what the robot has seen and scaled up to a readable size.

    Blocking: run it in the executor.

    Returns:
        The PNG image.

    """
    image = Image.frombytes("P", (floor.width, floor.height), _cells(floor, rooms))
    image.putpalette([channel for colour in _PALETTE for channel in colour])
    image = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    left, top, right, bottom = image.getbbox() or (0, 0, floor.width, floor.height)
    left, top = max(left - _MARGIN_CELLS, 0), max(top - _MARGIN_CELLS, 0)
    right, bottom = min(right + _MARGIN_CELLS, floor.width), min(bottom + _MARGIN_CELLS, floor.height)
    scale = max(1, min(_MAX_SCALE, _TARGET_SIZE // max(right - left, bottom - top)))

    image = image.crop((left, top, right, bottom))
    image = image.resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST)
    image.info["transparency"] = _UNKNOWN
    image = image.convert("RGBA")

    def to_pixel(x: float, y: float) -> tuple[float, float]:
        column = (x - floor.origin_x) / floor.resolution - left
        row = floor.height - (y - floor.origin_y) / floor.resolution - top
        return column * scale, row * scale

    draw = ImageDraw.Draw(image)
    for segment in _segments(markers.track):
        draw.line([to_pixel(x, y) for x, y in segment], fill=_TRACK_COLOUR, width=max(2, scale // 2), joint="curve")
    if len(markers.path) > 1:
        draw.line([to_pixel(x, y) for x, y in markers.path], fill=_ROUTE_COLOUR, width=max(1, scale // 3))
    for start, end in markers.virtual_walls:
        draw.line((to_pixel(*start), to_pixel(*end)), fill=_VIRTUAL_WALL_COLOUR, width=max(5, scale * 2))
    font = ImageFont.load_default(size=max(18, scale * 9))
    for text, x, y in markers.labels:
        draw.text(
            to_pixel(x, y),
            text,
            fill=_LABEL_COLOUR,
            font=font,
            anchor="mm",
            stroke_width=2,
            stroke_fill=_OUTLINE_COLOUR,
        )
    radius = max(3, scale * 3)
    if markers.dock is not None:
        x, y = to_pixel(*markers.dock)
        draw.rectangle((x - radius, y - radius, x + radius, y + radius), fill=_DOCK_COLOUR, outline=_OUTLINE_COLOUR)
    if markers.robot is not None:
        x, y = to_pixel(markers.robot[0], markers.robot[1])
        yaw = markers.robot[2]
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=_ROBOT_COLOUR, outline=_OUTLINE_COLOUR)
        draw.line((x, y, x + math.cos(yaw) * radius, y - math.sin(yaw) * radius), fill=_OUTLINE_COLOUR, width=2)

    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()
