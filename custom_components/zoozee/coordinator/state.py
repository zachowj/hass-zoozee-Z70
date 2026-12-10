"""The robot's state as entities read it, assembled from the reports it sends."""

from dataclasses import dataclass, field, fields
from datetime import time
from typing import Any

from custom_components.zoozee.api.map_decoder import MapDecodeError, MapLayer, parse_map
from custom_components.zoozee.api.protocol import TRACK_BREAK, AppReport, FanSpeed, Message, RobotStatus, parse_clock
from custom_components.zoozee.const import LOGGER


def _int(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _float(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _bool(value: Any) -> bool | None:
    return value if isinstance(value, bool) else None


@dataclass(frozen=True, slots=True)
class Area:
    """A part of the map the robot can clean on its own: a smart area (room) or a region the user drew."""

    id: int
    label: str
    center: tuple[float, float] | None = None


def _area(item: Any) -> Area | None:
    if not isinstance(item, dict) or (area_id := _int(item.get("id"))) is None:
        return None
    label = item.get("label")
    x, y = _float(item.get("central_point_x")), _float(item.get("central_point_y"))
    return Area(
        id=area_id,
        label=label if isinstance(label, str) else "",
        center=(x, y) if x is not None and y is not None else None,
    )


def _areas(items: Any) -> tuple[Area, ...] | None:
    if not isinstance(items, list):
        return None
    return tuple(area for item in items if (area := _area(item)) is not None)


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


def _map(value: Any) -> MapLayer | None:
    try:
        return parse_map(value)
    except MapDecodeError as error:
        LOGGER.debug("Ignoring a map the robot sent: %s", error)
        return None


def _point(value: Any) -> tuple[float, float] | None:
    if not isinstance(value, list) or len(value) < 2:
        return None
    x, y = _float(value[0]), _float(value[1])
    if x is None or y is None or x >= TRACK_BREAK or y >= TRACK_BREAK:
        return None
    return (x, y)


def _path(value: Any) -> tuple[tuple[float, float], ...] | None:
    if not isinstance(value, dict) or not isinstance(points := value.get("pt"), list):
        return None
    return tuple(point for item in points if (point := _point(item)) is not None)


def _walls(value: Any) -> tuple[Wall, ...] | None:
    if value is None:
        return ()
    if not isinstance(value, list):
        return None
    ends = ((_point(item[0]), _point(item[1])) for item in value if isinstance(item, list) and len(item) == 2)
    return tuple((start, end) for start, end in ends if start is not None and end is not None)


_NOT_COMPARED = frozenset(
    {"dock_pose", "extra", "floor_map", "path", "pose", "room_map", "track", "track_run", "virtual_walls"}
)

TrackPoint = tuple[float, float] | None
Wall = tuple[tuple[float, float], tuple[float, float]]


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
    child_lock: bool | None = None
    do_not_disturb: bool | None = None
    do_not_disturb_start: time | None = None
    do_not_disturb_end: time | None = None
    volume: int | None = None
    carpet_boost: bool | None = None
    rooms: tuple[Area, ...] | None = None
    regions: tuple[Area, ...] | None = None
    firmware: str | None = None
    ip_address: str | None = None
    mac: str | None = None
    ssid: str | None = None
    pose: Pose | None = None
    dock_pose: Pose | None = None
    floor_map: MapLayer | None = None
    room_map: MapLayer | None = None
    path: tuple[tuple[float, float], ...] = ()
    track: tuple[TrackPoint, ...] = ()
    track_run: int | None = None
    virtual_walls: tuple[Wall, ...] = ()
    map_revision: int = 0
    extra: dict[int, Any] = field(default_factory=dict)

    def apply(self, message: Message) -> bool:
        """
        Fold one report into the state.

        Returns:
            Whether a value entities read has changed. Pose updates arrive several times a second while the robot
            moves, so they are stored without counting as a change. A changed map or path counts through
            `map_revision`.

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
            case AppReport.ENTIRE_EXPLORE_MAP:
                self._set_maps(floor_map=_map(p))
            case AppReport.EXPLORE_MAP:
                if self.floor_map is not None and (tile := _map(p)) is not None:
                    self._set_maps(floor_map=self.floor_map.patch(tile))
            case AppReport.DYEING_MAP if isinstance(p, dict) and p.get("command") == "require":
                self._set_maps(room_map=_map(p.get("data")))
            case AppReport.ROBOTRACK if isinstance(p, dict):
                self._extend_track(p)
            case AppReport.VIRTUAL_WALLS:
                if (walls := _walls(p)) is not None and walls != self.virtual_walls:
                    self.virtual_walls = walls
                    self.map_revision += 1
            case AppReport.CURRENT_ACTION:
                if (path := _path(p)) is not None and path != self.path:
                    self.path = path
                    self.map_revision += 1
            case _ if not self._apply_setting(message.code, p):
                self.extra[message.code] = p
                return False
        return self._snapshot() != before

    def _apply_setting(self, code: int, p: Any) -> bool:
        """
        Fold in a report of one of the robot's settings.

        Returns:
            Whether the report was a setting.

        """
        match code:
            case AppReport.CHILD_SAFETY_LOCK:
                self.child_lock = _bool(p)
            case AppReport.SILENCE_MODE if isinstance(p, dict):
                self.do_not_disturb = _bool(p.get("enable"))
                self.do_not_disturb_start = parse_clock(p.get("s"))
                self.do_not_disturb_end = parse_clock(p.get("e"))
            case AppReport.VOICE_VOLUME if isinstance(p, dict):
                self.volume = _int(p.get("sound_volume_percent"))
            case AppReport.SMART_AREA_MODE if isinstance(p, dict) and p.get("command") == "get":
                data = p.get("data")
                if (rooms := _areas(data.get("smart_areas") if isinstance(data, dict) else None)) is not None:
                    if rooms != self.rooms:
                        self.map_revision += 1
                    self.rooms = rooms
            case AppReport.SWEEP_REGION:
                if (regions := _areas(p)) is not None:
                    self.regions = regions
            case AppReport.SMART_PRESSURIZATION if isinstance(p, dict):
                if p.get("result") is not False and (value := _bool(p.get("value"))) is not None:
                    self.carpet_boost = value
            case _:
                return False
        return True

    def _extend_track(self, payload: dict[str, Any]) -> None:
        """
        Add the trail points the robot sent, starting at index `i` of run `s`.

        A break in the trail is a None entry, so indexes keep counting the robot's own entries. Points that do not
        continue the trail held are dropped; when a new run starts, the trail empties so the next request starts at 0.
        """
        start, run, points = _int(payload.get("i")), _int(payload.get("s")), payload.get("d")
        if start is None:
            return
        track = self.track if run == self.track_run else ()
        new = tuple(_point(item) for item in points) if isinstance(points, list) else ()
        track = track[:start] + new if start <= len(track) else track
        if track != self.track or run != self.track_run:
            self.track, self.track_run = track, run
            self.map_revision += 1

    def _set_maps(self, *, floor_map: MapLayer | None = None, room_map: MapLayer | None = None) -> None:
        if floor_map is not None and floor_map != self.floor_map:
            self.floor_map = floor_map
            self.map_revision += 1
        if room_map is not None and room_map != self.room_map:
            self.room_map = room_map
            self.map_revision += 1

    def _snapshot(self) -> tuple[Any, ...]:
        return tuple(getattr(self, f.name) for f in fields(self) if f.name not in _NOT_COMPARED)
