"""Decoding the robot's messages and folding them into state."""

from datetime import time

import pytest

from custom_components.zoozee.api.protocol import (
    FanSpeed,
    Message,
    RobotStatus,
    carpet_boost,
    decode,
    device_id_from_topic,
    do_not_disturb,
    encode,
    parse_clock,
    volume,
)
from custom_components.zoozee.coordinator import Pose, ZoozeeState

from .conftest import load_reports  # noqa: TID251 - The fake robot and captured constants are shared from conftest.

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (b'{"f":22,"p":6}', Message(code=22, payload=6)),
        ('{"f":26}', Message(code=26)),
        (b"debug: pong", None),
        (b'{"p":1}', None),
        (b'{"f":"22"}', None),
        (b"[1,2]", None),
    ],
)
def test_decode(raw: bytes | str, expected: Message | None) -> None:
    """Only JSON objects with an integer code are messages."""
    assert decode(raw) == expected


def test_encode() -> None:
    """Commands are compact JSON; a missing payload leaves `p` out."""
    assert encode(26) == '{"f":26}'
    assert encode(24, 1) == '{"f":24,"p":1}'


@pytest.mark.parametrize(
    ("topic", "expected"),
    [
        ("device/abc/app", "abc"),
        ("device/abc/robot", "abc"),
        ("device//app", None),
        ("other/abc/app", None),
        ("device/abc", None),
    ],
)
def test_device_id_from_topic(topic: str, expected: str | None) -> None:
    """The device ID is the middle part of a three-part device topic."""
    assert device_id_from_topic(topic) == expected


def test_state_from_captured_reports() -> None:
    """The captured reports fill every field the entities read."""
    state = ZoozeeState()
    for report in load_reports():
        state.apply(report)

    assert state.status is RobotStatus.CHARGING
    assert state.battery == 78
    assert state.charging is True
    assert state.dc_connected is True
    assert state.fan_speed is FanSpeed.MAX
    assert state.firmware == "4.0.0_1867_dev-sdp_vre-20220215"
    assert state.mac == "20:4E:F6:00:00:01"
    assert state.pose == Pose(x=-1.387365102767944, y=-0.1106646358966827, yaw=-0.07316287606954575)
    assert state.child_lock is False
    assert state.volume == 53
    assert state.carpet_boost is True
    assert state.extra == {}


def test_apply_reports_changes_only() -> None:
    """Only a changed value counts as a change, and pose updates never do."""
    state = ZoozeeState()
    assert state.apply(Message(code=3, payload=50)) is True
    assert state.apply(Message(code=3, payload=50)) is False
    assert state.apply(Message(code=1, payload={"x": 1.0, "y": 2.0, "yaw": 0.0})) is False
    assert state.apply(Message(code=99, payload="x")) is False


@pytest.mark.parametrize(
    "message",
    [Message(code=22, payload=99), Message(code=22, payload=True), Message(code=25, payload=7), Message(code=1)],
)
def test_apply_ignores_unexpected_payloads(message: Message) -> None:
    """A payload outside the known values keeps the previous state."""
    state = ZoozeeState(status=RobotStatus.IDLE, fan_speed=FanSpeed.QUIET)
    state.apply(message)
    assert state.status is RobotStatus.IDLE
    assert state.fan_speed is FanSpeed.QUIET
    assert state.pose is None


def test_setting_payloads() -> None:
    """Settings are built in the shapes the app sends, and times read back from the robot's `HH:MM`."""
    assert do_not_disturb(enable=True, start=time(22, 0), end=time(7, 5)) == {
        "enable": True,
        "s": "22:00",
        "e": "07:05",
    }
    assert volume(53) == {"sound_volume_percent": 53}
    assert carpet_boost(enable=False) == {"id": "ha", "value": False}
    assert parse_clock("07:05") == time(7, 5)
    assert parse_clock("25:00") is None
    assert parse_clock(None) is None


def test_virtual_walls() -> None:
    """Virtual walls are kept as start and end points; none set clears them, and malformed entries are skipped."""
    state = ZoozeeState()
    walls = [[[0.75, -2.85], [3.3, -2.85]], [[0.75, -2.85], [0.75, -4.0]], [[1.0]], "wall"]
    assert state.apply(Message(code=9, payload=walls)) is True
    assert state.virtual_walls == (((0.75, -2.85), (3.3, -2.85)), ((0.75, -2.85), (0.75, -4.0)))
    assert state.map_revision == 1

    state.apply(Message(code=9, payload=walls))
    assert state.map_revision == 1

    state.apply(Message(code=9, payload=None))
    assert state.virtual_walls == ()
    assert state.map_revision == 2

    state.apply(Message(code=9, payload="unexpected"))
    assert state.virtual_walls == ()
    assert 9 not in state.extra
