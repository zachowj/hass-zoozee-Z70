"""The robot's state as entities read it, assembled from the reports it sends."""

from dataclasses import dataclass, field, fields
from typing import Any

from custom_components.zoozee.api.protocol import AppReport, FanSpeed, Message, RobotStatus


def _int(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _float(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _bool(value: Any) -> bool | None:
    return value if isinstance(value, bool) else None


@dataclass(frozen=True, slots=True)
class Pose:
    """A position on the map, in metres, with its heading in radians."""

    x: float
    y: float
    yaw: float


def _pose(value: Any) -> Pose | None:
    if not isinstance(value, dict):
        return None
    x, y, yaw = _float(value.get("x")), _float(value.get("y")), _float(value.get("yaw"))
    if x is None or y is None:
        return None
    return Pose(x=x, y=y, yaw=yaw or 0.0)


@dataclass(slots=True)
class ZoozeeState:
    """
    Everything the robot has reported so far.

    A field stays None until its report has arrived at least once.
    """

    status: RobotStatus | None = None
    battery: int | None = None
    charging: bool | None = None
    dc_connected: bool | None = None
    board_temperature: float | None = None
    sweep_time_ms: int | None = None
    sweep_area: float | None = None
    fan_speed: FanSpeed | None = None
    water_box: bool | None = None
    firmware: str | None = None
    ip_address: str | None = None
    mac: str | None = None
    ssid: str | None = None
    pose: Pose | None = None
    dock_pose: Pose | None = None
    extra: dict[int, Any] = field(default_factory=dict)

    def apply(self, message: Message) -> bool:
        """
        Fold one report into the state.

        Returns:
            Whether a value entities read has changed. Pose updates arrive several times a second while the robot
            moves, so they are stored without counting as a change.

        """
        before = self._snapshot()
        p = message.payload
        match message.code:
            case AppReport.ROBOT_STATUS:
                self.status = RobotStatus(p) if _int(p) in RobotStatus else self.status
            case AppReport.BATTERY_PERCENTAGE:
                self.battery = _int(p)
            case AppReport.BATTERY_IS_CHARGING:
                self.charging = _bool(p)
            case AppReport.DC_IS_CONNECTED:
                self.dc_connected = _bool(p)
            case AppReport.BOARD_TEMPERATURE:
                self.board_temperature = _float(p)
            case AppReport.SWEEP_TIME:
                self.sweep_time_ms = _int(p)
            case AppReport.SWEEP_AREA:
                self.sweep_area = _float(p)
            case AppReport.SWEEP_FAN_MODE:
                self.fan_speed = FanSpeed(p) if _int(p) in FanSpeed else self.fan_speed
            case AppReport.WATER_BOX_ON:
                self.water_box = _bool(p)
            case AppReport.FIRMWARE_INFO if isinstance(p, dict):
                self.firmware = p.get("v") if isinstance(p.get("v"), str) else self.firmware
            case AppReport.NETWORK_INFO if isinstance(p, dict):
                self.ip_address = p.get("ip")
                self.mac = p.get("mac")
                self.ssid = p.get("ssid")
            case AppReport.POSE:
                self.pose = _pose(p) or self.pose
            case AppReport.DOCK_POSE:
                self.dock_pose = _pose(p) or self.dock_pose
            case _:
                self.extra[message.code] = p
                return False
        return self._snapshot() != before

    def _snapshot(self) -> tuple[Any, ...]:
        return tuple(getattr(self, f.name) for f in fields(self) if f.name not in {"pose", "dock_pose", "extra"})
