"""
Message codes and payload shapes of the Z70's on-device MQTT protocol.

Every message is JSON `{"f": <code>, "p": <payload>}`. Commands go to `device/<id>/robot`; the robot reports on
`device/<id>/app`. The two directions use separate code tables.
"""

from dataclasses import dataclass
from datetime import datetime, time
from enum import IntEnum
import json
from typing import Any

DEFAULT_PORT = 19883
DEFAULT_USERNAME = "Lambot"
DEFAULT_PASSWORD = "lambot123"  # betterleaks:allow - Fixed by the firmware, the same on every robot.
REQUEST_ID = "ha"

TOPIC_PREFIX = "device"
APP_TOPIC_SUFFIX = "app"
ROBOT_TOPIC_SUFFIX = "robot"


def app_topic(device_id: str) -> str:
    """
    Build the topic the robot reports on.

    Returns:
        The topic string.

    """
    return f"{TOPIC_PREFIX}/{device_id}/{APP_TOPIC_SUFFIX}"


def robot_topic(device_id: str) -> str:
    """
    Build the topic the robot takes commands on.

    Returns:
        The topic string.

    """
    return f"{TOPIC_PREFIX}/{device_id}/{ROBOT_TOPIC_SUFFIX}"


def device_id_from_topic(topic: str) -> str | None:
    """
    Read the device ID out of a `device/<id>/<suffix>` topic.

    Returns:
        The device ID, or None for any other topic.

    """
    parts = topic.split("/")
    if len(parts) == 3 and parts[0] == TOPIC_PREFIX and parts[1]:
        return parts[1]
    return None


class RobotCommand(IntEnum):
    """Codes sent to the robot."""

    CONTROL = 24
    GO_HOME = 25
    SWEEP = 26
    SWEEP_SPOT = 27
    MOVE_TO = 28
    UPDATE_VIRTUAL_WALL = 29
    FIRMWARE_INFO = 34
    START_MQTT_UPDATE = 40
    HELLO = 41
    REFRESH = 42
    ROBO_TRACK = 53
    FIND_ME = 56
    NETWORK_INFO = 57
    GET_FAN_SPEED = 58
    SET_FAN_SPEED = 59
    GET_CHILD_LOCK = 60
    SET_CHILD_LOCK = 61
    GET_DO_NOT_DISTURB = 62
    SET_DO_NOT_DISTURB = 63
    GET_SWEEP_REGION = 64
    START_SWEEP_REGION = 68
    LOAD_MAP = 72
    SMART_PRESSURIZATION = 83
    VOICE_VOLUME = 86
    DYEING_MAP = 88
    MOP_MODE = 101
    SMART_AREA = 102
    START_AUTO_EXPLORING = 108
    START_EDGE_SWEEPING = 109


class AppReport(IntEnum):
    """Codes the robot reports with."""

    POSE = 1
    CURRENT_ACTION = 2
    BATTERY_PERCENTAGE = 3
    BATTERY_IS_CHARGING = 4
    DC_IS_CONNECTED = 5
    BOARD_TEMPERATURE = 6
    EXPLORE_MAP = 7
    SWEEP_MAP = 8
    VIRTUAL_WALLS = 9
    SWEEP_TIME = 12
    FIRMWARE_PROCESS = 13
    FIRMWARE_INFO = 14
    HELLO = 16
    ENTIRE_EXPLORE_MAP = 17
    ENTIRE_SWEEP_MAP = 18
    ROBOTRACK = 19
    SWEEP_AREA = 20
    DOCK_POSE = 21
    ROBOT_STATUS = 22
    FIRMWARE_UPGRADE_SUCCESS = 23
    NETWORK_INFO = 24
    SWEEP_FAN_MODE = 25
    CHILD_SAFETY_LOCK = 26
    SILENCE_MODE = 27
    SWEEP_REGION = 28
    SWEEPING_REGION = 29
    DRAWING_SWEEP_TRACK = 30
    SET_MAP_RESPONSE = 31
    SWEEP_MOP_MODE = 32
    SYSTEM_EVENT = 50
    SWEEP_DIRECTION = 54
    VOICE_UPGRADE_PROCESS = 55
    VOICE_UPGRADE_SUCCESS = 56
    DEVICE_VOICE_ID = 57
    SMART_PRESSURIZATION = 58
    SENSORS_STATUS = 59
    VOICE_VOLUME = 60
    SWEEP_PARTITION_SIZE = 61
    WATER_BOX_ON = 62
    DYEING_MAP = 66
    DEVICE_EVENTS = 67
    DISCONNECT = 100
    MOP_MODE = 101
    SMART_AREA_MODE = 102
    GOOGLE_HOME_SERVICE = 103


class ControlAction(IntEnum):
    """The `p` of a CONTROL command."""

    STOP = 0
    PAUSE = 1
    RESUME = 2


class RobotStatus(IntEnum):
    """The `p` of a ROBOT_STATUS report."""

    IDLE = 0
    CHARGING = 1
    BATTERY_FULL = 2
    CHARGING_FOR_SWEEP = 3
    BACK_TO_CHARGE = 4
    BACK_HOME = 5
    SWEEPING = 6
    SWEEPING_PAUSED = 7
    RECOVER_LOCALIZATION = 8
    MANUAL_MOVE = 9
    UNKNOWN = 10
    SWEEP_SPOT = 11
    SWEEP_SPOT_PAUSED = 12
    BACK_HOME_PAUSED = 13
    REGION_SWEEP = 14
    REGION_SWEEP_PAUSED = 15
    DRAWING_SWEEP = 16
    DRAWING_SWEEP_PAUSED = 17
    SMART_SWEEP = 18
    SMART_SWEEP_PAUSED = 19
    AUTO_EXPLORING = 20
    AUTO_EXPLORING_PAUSED = 21
    EDGE_SWEEPING = 22
    EDGE_SWEEPING_PAUSED = 23
    ONLINE = 24
    OFFLINE = 25
    FIRMWARE_UPDATING = 26
    SPEECH_UPDATING = 27
    CONNECTING = 28


DOCKED_STATUSES = frozenset({RobotStatus.CHARGING, RobotStatus.BATTERY_FULL, RobotStatus.CHARGING_FOR_SWEEP})
RETURNING_STATUSES = frozenset({RobotStatus.BACK_TO_CHARGE, RobotStatus.BACK_HOME})
CLEANING_STATUSES = frozenset(
    {
        RobotStatus.SWEEPING,
        RobotStatus.MANUAL_MOVE,
        RobotStatus.SWEEP_SPOT,
        RobotStatus.REGION_SWEEP,
        RobotStatus.DRAWING_SWEEP,
        RobotStatus.SMART_SWEEP,
        RobotStatus.AUTO_EXPLORING,
        RobotStatus.EDGE_SWEEPING,
    }
)
PAUSED_STATUSES = frozenset(
    {
        RobotStatus.SWEEPING_PAUSED,
        RobotStatus.SWEEP_SPOT_PAUSED,
        RobotStatus.BACK_HOME_PAUSED,
        RobotStatus.REGION_SWEEP_PAUSED,
        RobotStatus.DRAWING_SWEEP_PAUSED,
        RobotStatus.SMART_SWEEP_PAUSED,
        RobotStatus.AUTO_EXPLORING_PAUSED,
        RobotStatus.EDGE_SWEEPING_PAUSED,
    }
)


class FanSpeed(IntEnum):
    """The `p` of SET_FAN_SPEED and SWEEP_FAN_MODE."""

    NORMAL = 0
    QUIET = 1
    HIGH = 2
    MAX = 3


@dataclass(frozen=True, slots=True)
class Message:
    """One decoded `{"f", "p"}` message."""

    code: int
    payload: Any = None


def decode(raw: bytes | str) -> Message | None:
    """
    Decode one MQTT payload.

    Returns:
        The message, or None when the payload is not a JSON object with an integer `f`.

    """
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(data, dict) or not isinstance(code := data.get("f"), int):
        return None
    return Message(code=code, payload=data.get("p"))


def encode(code: int, payload: Any = None) -> str:
    """
    Encode one command.

    Returns:
        The JSON text to publish; `p` is left out when the payload is None.

    """
    body: dict[str, Any] = {"f": int(code)}
    if payload is not None:
        body["p"] = payload
    return json.dumps(body, separators=(",", ":"))


def do_not_disturb(*, enable: bool, start: time, end: time) -> dict[str, Any]:
    """
    Build the payload of SET_DO_NOT_DISTURB; the robot takes all three fields at once.

    Returns:
        The payload, with times as `HH:MM`.

    """
    return {"enable": enable, "s": start.strftime("%H:%M"), "e": end.strftime("%H:%M")}


def parse_clock(value: Any) -> time | None:
    """
    Read an `HH:MM` time the robot reports.

    Returns:
        The time, or None when the value is not one.

    """
    if not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value, "%H:%M").time()
    except ValueError:
        return None


def volume(percent: int) -> dict[str, int]:
    """
    Build the payload of VOICE_VOLUME that sets the volume; without a payload the command reads it.

    Returns:
        The payload.

    """
    return {"sound_volume_percent": percent}


def carpet_boost(*, enable: bool) -> dict[str, Any]:
    """
    Build the payload of SMART_PRESSURIZATION that turns carpet boost on or off.

    Returns:
        The payload; `id` is a request ID the robot echoes back.

    """
    return {"id": REQUEST_ID, "value": enable}


def start_smart_sweep(area_ids: list[int]) -> dict[str, Any]:
    """
    Build the DYEING_MAP payload that cleans smart areas (rooms), in the order given.

    Returns:
        The payload.

    """
    areas = [{"id": area_id, "number": order} for order, area_id in enumerate(area_ids, start=1)]
    return {"id": REQUEST_ID, "command": "start_smart_sweep", "param": {"sweep_areas": areas}}


def start_sweep_region(region_ids: list[int]) -> list[dict[str, int]]:
    """
    Build the START_SWEEP_REGION payload that cleans regions, in the order given.

    Returns:
        The payload.

    """
    return [{"id": region_id, "number": order} for order, region_id in enumerate(region_ids, start=1)]


def point(x: float, y: float) -> dict[str, float]:
    """
    Build the coordinate payload of SWEEP_SPOT and MOVE_TO.

    Returns:
        The payload, in map metres.

    """
    return {"x": x, "y": y, "z": 0}


REFRESH_PAYLOAD: dict[str, bool] = {"e_map": False, "s_map": False}
MAP_REFRESH_PAYLOAD: dict[str, bool] = {"e_map": True, "s_map": False}
ROOM_MAP_PAYLOAD: dict[str, str] = {"id": REQUEST_ID, "command": "require"}
TRACK_BREAK = 88888888.0
CARPET_BOOST_READ: dict[str, str] = {"id": ""}
SMART_AREA_READ: dict[str, str] = {"id": REQUEST_ID, "command": "get"}
