"""Shared fixtures for the zoozee tests."""

import base64
from collections.abc import Callable, Generator
import json
import logging
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.zoozee.api import ZoozeeApiClientCommunicationError
from custom_components.zoozee.api.protocol import (
    DEFAULT_PASSWORD,
    DEFAULT_PORT,
    DEFAULT_USERNAME,
    Message,
    RobotCommand,
)
from custom_components.zoozee.const import CONF_DEVICE_ID, DOMAIN
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME
from homeassistant.core import HomeAssistant

DEVICE_ID = "f743679b-b27a-86a9-e1d3-41ae24435030"
MAC = "20:4e:f6:00:00:01"
HOST = "192.0.2.10"
ENTRY_DATA = {
    CONF_HOST: HOST,
    CONF_PORT: DEFAULT_PORT,
    CONF_USERNAME: DEFAULT_USERNAME,
    CONF_PASSWORD: DEFAULT_PASSWORD,
    CONF_DEVICE_ID: DEVICE_ID,
}


MAP_WIDTH = 60
MAP_HEIGHT = 40
MAP_ORIGIN = (-2.0, -1.0)
MAP_RESOLUTION = 0.05
FREE = 127
WALL = 129


def encode_rle(cells: bytes, escape: int = 0x81, alternate: int = 0x7F) -> bytes:
    """
    Encode cells the way the robot does, without ever swapping the escape bytes.

    Returns:
        The `RLE` header and body.

    """
    body = bytearray()
    i = 0
    while i < len(cells):
        value = cells[i]
        run = 1
        while i + run < len(cells) and cells[i + run] == value and run < 255:
            run += 1
        if run >= 3 or value == escape:
            body += bytes((escape, run, value))
        else:
            body += bytes((value,)) * run
        i += run
    return b"RLE" + bytes((escape, alternate)) + len(cells).to_bytes(4, "little") + bytes(body)


def map_payload(
    cells: bytes,
    width: int = MAP_WIDTH,
    height: int = MAP_HEIGHT,
    origin: tuple[float, float] = MAP_ORIGIN,
) -> dict[str, Any]:
    """
    Wrap cells in the payload the robot sends for a map.

    Returns:
        A map payload.

    """
    return {
        "dimension_x": width,
        "dimension_y": height,
        "real_x": origin[0],
        "real_y": origin[1],
        "resolution": MAP_RESOLUTION,
        "type": 0,
        "map_data": base64.b64encode(encode_rle(cells)).decode(),
    }


def floor_cells() -> bytes:
    """
    Build a small floor plan: a walled rectangle with unknown space around it.

    Returns:
        The cells, row by row from the south-west corner.

    """
    cells = bytearray(MAP_WIDTH * MAP_HEIGHT)
    for row in range(5, 35):
        for col in range(5, 55):
            edge = row in {5, 34} or col in {5, 54}
            cells[row * MAP_WIDTH + col] = WALL if edge else FREE
    return bytes(cells)


def room_cells() -> bytes:
    """
    Split the floor plan into room 1 (west) and room 2 (east).

    Returns:
        The room map cells.

    """
    return bytes(
        (1 if index % MAP_WIDTH < 30 else 2) if cell == FREE else 0 for index, cell in enumerate(floor_cells())
    )


def load_reports() -> list[Message]:
    """
    Load the reports captured from a real Z70.

    Returns:
        The reports, in the order the fake robot sends them.

    """
    raw = json.loads((Path(__file__).parent / "fixtures" / "reports.json").read_text(encoding="utf-8"))
    return [Message(code=item["f"], payload=item.get("p")) for item in raw]


class FakeZoozeeClient:
    """
    Stand-in for ZoozeeClient: it connects at once and answers a refresh with the captured reports.

    `sent` records every command as `(code, payload)`.
    """

    def __init__(self, **kwargs: Any) -> None:
        """Accept the real client's arguments."""
        self.kwargs = kwargs
        self.connected = True
        self.reports = load_reports()
        self.sent: list[tuple[int, Any]] = []
        self.map_reports = [Message(code=17, payload=map_payload(floor_cells()))]
        self.room_reports = [
            Message(code=66, payload={"command": "require", "id": "ha", "data": map_payload(room_cells())})
        ]
        self.fail_requests = False
        self._message_listeners: list[Callable[[Message], None]] = []
        self._connection_listeners: list[Callable[[bool], None]] = []

    @property
    def device_id(self) -> str:
        """The configured device ID."""
        return self.kwargs["device_id"]

    def add_message_listener(self, listener: Callable[[Message], None]) -> Callable[[], None]:
        """Register a report listener."""
        self._message_listeners.append(listener)
        return lambda: self._message_listeners.remove(listener)

    def add_connection_listener(self, listener: Callable[[bool], None]) -> Callable[[], None]:
        """Register a connection listener."""
        self._connection_listeners.append(listener)
        return lambda: self._connection_listeners.remove(listener)

    async def async_run(self) -> None:
        """Stay connected until cancelled; reports arrive through `push`."""

    async def async_wait_connected(self, timeout: float = 10) -> None:
        """Fail like the real client when the fake is set to disconnected."""
        if not self.connected:
            msg = "not connected"
            raise ZoozeeApiClientCommunicationError(msg)

    async def async_send(self, code: int, payload: Any = None) -> None:
        """Record the command; a refresh makes the fake robot report everything, and maps when asked for."""
        if not self.connected:
            msg = "not connected"
            raise ZoozeeApiClientCommunicationError(msg)
        self.sent.append((code, payload))
        if code == RobotCommand.REFRESH:
            for report in self.reports:
                self.push(report)
            if isinstance(payload, dict) and payload.get("e_map"):
                for report in self.map_reports:
                    self.push(report)
        if code == RobotCommand.DYEING_MAP:
            for report in self.room_reports:
                self.push(report)

    async def async_request(self, code: int, payload: Any = None, *, reply: int, timeout: float = 10) -> Message:
        """
        Send, then return the matching captured report.

        Returns:
            The first captured report with the code `reply`.

        """
        if self.fail_requests:
            msg = "no reply"
            raise ZoozeeApiClientCommunicationError(msg)
        await self.async_send(code, payload)
        return next(report for report in self.reports if report.code == reply)

    def push(self, message: Message) -> None:
        """Deliver one report as if the robot had sent it."""
        for listener in list(self._message_listeners):
            listener(message)

    def set_connected(self, *, connected: bool) -> None:
        """Simulate the connection coming up or dropping."""
        self.connected = connected
        for listener in list(self._connection_listeners):
            listener(connected)


@pytest.fixture(autouse=True)
def fail_on_deprecation_report(caplog: pytest.LogCaptureFixture) -> Generator[None]:
    """Fail a test when Home Assistant logs a deprecation this integration caused."""
    yield
    reports = [
        message
        for record in [*caplog.get_records("setup"), *caplog.get_records("call")]
        if record.levelno >= logging.WARNING
        and DOMAIN in (message := record.getMessage())
        and message.startswith(("Detected that custom integration", "The deprecated"))
    ]
    assert not reports, "\n".join(reports)


@pytest.fixture
def mock_api() -> Generator[FakeZoozeeClient]:
    """Replace the MQTT client with a fake robot that answers from the captured reports."""
    client = FakeZoozeeClient()
    with patch("custom_components.zoozee.ZoozeeClient", side_effect=lambda **kwargs: _bind(client, kwargs)):
        yield client


def _bind(client: FakeZoozeeClient, kwargs: dict[str, Any]) -> FakeZoozeeClient:
    client.kwargs = kwargs
    return client


@pytest.fixture
def config_entry() -> MockConfigEntry:
    """Return a config entry for this integration, not yet added to hass."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Zoozee Z70",
        unique_id=MAC,
        data=ENTRY_DATA,
    )


@pytest.fixture
async def init_integration(
    hass: HomeAssistant,
    mock_api: FakeZoozeeClient,
    config_entry: MockConfigEntry,
) -> MockConfigEntry:
    """
    Set up the integration from a config entry.

    Returns:
        The config entry, now loaded.

    """
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry
