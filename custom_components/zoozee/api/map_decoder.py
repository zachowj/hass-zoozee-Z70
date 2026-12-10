"""
Decode the occupancy grids the robot sends: the floor plan, its live tiles and the room map.

A map payload is `{"dimension_x", "dimension_y", "real_x", "real_y", "resolution", "map_data"}`. `map_data` is base64
of `RLE`, an escape byte, an alternate escape byte, the cell count as a little-endian u32, then the run-length body.
Cells run row by row from the map's south-west corner (`real_x`, `real_y`), `resolution` metres apart.
"""

import base64
from dataclasses import dataclass
import math
from typing import Any

_MAGIC = b"RLE"
_HEADER_SIZE = 9


class MapDecodeError(ValueError):
    """The payload is not a map this decoder understands."""


def decode_rle(raw: bytes) -> bytes:
    """
    Expand the robot's run-length encoding.

    After the escape byte comes a count. A count of zero escapes a literal: the escape byte itself, or, when the
    next byte is the alternate escape, a swap of the two escape bytes from then on. Any other count repeats the byte
    after it that many times.

    Returns:
        The decoded cells.

    Raises:
        MapDecodeError: If the header is missing, the body ends early or the cell count does not match.

    """
    if len(raw) < _HEADER_SIZE or raw[:3] != _MAGIC:
        raise MapDecodeError("missing RLE header")
    escape, alternate = raw[3], raw[4]
    size = int.from_bytes(raw[5:_HEADER_SIZE], "little")
    out = bytearray()
    i = _HEADER_SIZE
    try:
        while i < len(raw) and len(out) < size:
            byte = raw[i]
            i += 1
            if byte != escape:
                out.append(byte)
                continue
            count = raw[i]
            i += 1
            if count:
                out += bytes((raw[i],)) * count
                i += 1
            elif raw[i] == alternate:
                escape, alternate = alternate, escape
                i += 1
            else:
                out.append(escape)
                i += 1
    except IndexError as error:
        raise MapDecodeError("RLE body ends inside a run") from error
    if len(out) != size:
        raise MapDecodeError(f"expected {size} cells, decoded {len(out)}")
    return bytes(out)


@dataclass(frozen=True, slots=True)
class MapLayer:
    """One grid of cells, placed in the robot's coordinates (metres)."""

    width: int
    height: int
    origin_x: float
    origin_y: float
    resolution: float
    cells: bytes

    def cell_index(self, x: float, y: float) -> tuple[int, int]:
        """
        Find the column and row that hold a point.

        Returns:
            The column and row, which may lie outside the grid.

        """
        return (
            math.floor((x - self.origin_x) / self.resolution),
            math.floor((y - self.origin_y) / self.resolution),
        )

    def patch(self, tile: MapLayer) -> MapLayer:
        """
        Copy the known cells of a tile into this layer.

        The robot pushes 80 by 80 tiles of the area around it while it cleans; they share the layer's resolution and
        grid, so a tile's corner falls on a whole cell.

        Returns:
            The updated layer, or this one unchanged when the tile does not fit its grid.

        """
        if not math.isclose(tile.resolution, self.resolution, rel_tol=1e-3):
            return self
        col0 = round((tile.origin_x - self.origin_x) / self.resolution)
        row0 = round((tile.origin_y - self.origin_y) / self.resolution)
        cells = bytearray(self.cells)
        for row in range(tile.height):
            target_row = row0 + row
            if not 0 <= target_row < self.height:
                continue
            for col in range(tile.width):
                target_col = col0 + col
                value = tile.cells[row * tile.width + col]
                if value and 0 <= target_col < self.width:
                    cells[target_row * self.width + target_col] = value
        return MapLayer(self.width, self.height, self.origin_x, self.origin_y, self.resolution, bytes(cells))


def parse_map(payload: Any) -> MapLayer:
    """
    Decode a map payload.

    Returns:
        The decoded layer.

    Raises:
        MapDecodeError: If a field is missing or the data does not decode to `dimension_x * dimension_y` cells.

    """
    if not isinstance(payload, dict):
        raise MapDecodeError("map payload is not an object")
    try:
        width = int(payload["dimension_x"])
        height = int(payload["dimension_y"])
        origin_x = float(payload["real_x"])
        origin_y = float(payload["real_y"])
        resolution = float(payload["resolution"])
        raw = base64.b64decode(payload["map_data"], validate=True)
    except (KeyError, TypeError, ValueError) as error:
        raise MapDecodeError("map payload is malformed") from error
    if width <= 0 or height <= 0 or resolution <= 0:
        raise MapDecodeError("map has no area")
    cells = decode_rle(raw)
    if len(cells) != width * height:
        raise MapDecodeError(f"{len(cells)} cells do not fill {width} by {height}")
    return MapLayer(width, height, origin_x, origin_y, resolution, cells)
