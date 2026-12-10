"""The map decoder expands the robot's run-length encoding and places tiles on the floor plan."""

import base64

import pytest

from custom_components.zoozee.api.map_decoder import MapDecodeError, MapLayer, decode_rle, parse_map

from .conftest import MAP_HEIGHT, MAP_WIDTH, encode_rle, floor_cells, map_payload  # noqa: TID251 - The fake robot and captured constants are shared from conftest.

ESCAPE, ALTERNATE = 0x81, 0x7F


def _raw(size: int, body: bytes) -> bytes:
    return b"RLE" + bytes((ESCAPE, ALTERNATE)) + size.to_bytes(4, "little") + body


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        pytest.param(b"\x01\x02\x03", b"\x01\x02\x03", id="literals"),
        pytest.param(bytes((ESCAPE, 4, 0x7F)), b"\x7f" * 4, id="run"),
        pytest.param(bytes((ESCAPE, 2, ESCAPE)), bytes((ESCAPE, ESCAPE)), id="run-of-escape"),
        pytest.param(bytes((ESCAPE, 0, 0x05)), bytes((ESCAPE,)), id="escaped-literal"),
        pytest.param(
            bytes((ESCAPE, 0, ALTERNATE, ESCAPE, ALTERNATE, 3, 0x09)),
            bytes((ESCAPE,)) + b"\x09" * 3,
            id="swap",
        ),
    ],
)
def test_decode_rle(body: bytes, expected: bytes) -> None:
    """Runs, literals and the escape swap decode as the robot encodes them."""
    assert decode_rle(_raw(len(expected), body)) == expected


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param(b"XYZ" + bytes(6), id="no-header"),
        pytest.param(_raw(4, bytes((ESCAPE, 4))), id="truncated-run"),
        pytest.param(_raw(10, b"\x01\x02"), id="too-few-cells"),
    ],
)
def test_decode_rle_rejects(raw: bytes) -> None:
    """A payload that does not decode cleanly is refused rather than half drawn."""
    with pytest.raises(MapDecodeError):
        decode_rle(raw)


def test_parse_map() -> None:
    """A map payload decodes into a layer placed in the robot's coordinates."""
    layer = parse_map(map_payload(floor_cells()))

    assert (layer.width, layer.height) == (MAP_WIDTH, MAP_HEIGHT)
    assert layer.cells == floor_cells()
    assert layer.cell_index(-2.0, -1.0) == (0, 0)
    assert layer.cell_index(-1.0, -0.5) == (20, 10)


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param(None, id="not-an-object"),
        pytest.param({"dimension_x": 2}, id="missing-fields"),
        pytest.param({**map_payload(b"\x01" * 4, width=2, height=2), "map_data": "%%"}, id="bad-base64"),
        pytest.param(map_payload(b"\x01" * 4, width=3, height=2), id="wrong-size"),
        pytest.param(map_payload(b"", width=0, height=0), id="empty"),
    ],
)
def test_parse_map_rejects(payload: object) -> None:
    """A malformed map payload raises the decoder's own error."""
    with pytest.raises(MapDecodeError):
        parse_map(payload)


def test_patch_copies_known_cells() -> None:
    """A tile overwrites the cells it knows and leaves the unknown ones alone."""
    base = MapLayer(4, 4, 0.0, 0.0, 0.5, bytes(range(1, 17)))
    tile = MapLayer(2, 2, 1.0, 0.5, 0.5, bytes((0, 99, 98, 0)))

    patched = base.patch(tile)

    assert patched.cells[1 * 4 + 2] == base.cells[1 * 4 + 2]
    assert patched.cells[1 * 4 + 3] == 99
    assert patched.cells[2 * 4 + 2] == 98
    assert patched.cells[2 * 4 + 3] == base.cells[2 * 4 + 3]


def test_patch_ignores_other_resolution() -> None:
    """A tile on another grid is not forced onto this one."""
    base = MapLayer(2, 2, 0.0, 0.0, 0.5, bytes(4))
    assert base.patch(MapLayer(1, 1, 0.0, 0.0, 0.25, b"\x05")) is base


def test_encoder_round_trip() -> None:
    """The test encoder stays in step with the decoder, so the other tests exercise real payloads."""
    cells = bytes((ESCAPE, 1, 1, 1, 1, ESCAPE, ESCAPE, 2))
    assert decode_rle(encode_rle(cells)) == cells
    assert base64.b64decode(map_payload(cells, width=8, height=1)["map_data"]) == encode_rle(cells)
