"""MQTT client for the broker that runs on the Z70 itself."""

import asyncio
from collections.abc import Callable
import contextlib
import logging
import secrets
from typing import Any

import aiomqtt

from .exceptions import ZoozeeApiClientAuthenticationError, ZoozeeApiClientCommunicationError, ZoozeeApiClientError
from .protocol import AppReport, Message, RobotCommand, app_topic, decode, device_id_from_topic, encode, robot_topic

_LOGGER = logging.getLogger(__package__)

CONNECT_TIMEOUT = 10
DISCOVERY_TIMEOUT = 30
RECONNECT_DELAYS = (1, 2, 5, 10, 30)

# CONNACK return codes 4 (bad username or password) and 5 (not authorised).
_AUTH_FAILURE_CODES = frozenset({4, 5})

type MessageCallback = Callable[[Message], None]
type ConnectionCallback = Callable[[bool], None]


def _client(host: str, port: int, username: str, password: str) -> aiomqtt.Client:
    """
    Build an MQTT 3.1.1 client with its own random identifier.

    A fixed identifier would kick the app or Node-RED off the broker, and be kicked in turn.

    Returns:
        The unconnected client.

    """
    return aiomqtt.Client(
        hostname=host,
        port=port,
        username=username,
        password=password,
        identifier=f"ha-zoozee-{secrets.token_hex(4)}",
        protocol=aiomqtt.ProtocolVersion.V311,
        timeout=CONNECT_TIMEOUT,
    )


def _translate(error: aiomqtt.MqttError) -> ZoozeeApiClientError:
    """
    Map an aiomqtt error onto the client's exceptions.

    Returns:
        The exception to raise in its place.

    """
    if isinstance(error, aiomqtt.MqttCodeError) and getattr(error.rc, "value", error.rc) in _AUTH_FAILURE_CODES:
        return ZoozeeApiClientAuthenticationError(str(error))
    return ZoozeeApiClientCommunicationError(str(error))


async def async_discover_device_id(
    host: str,
    port: int,
    username: str,
    password: str,
    timeout: float = DISCOVERY_TIMEOUT,
) -> str | None:
    """
    Connect and wait for the first message that names a device.

    Returns:
        The device ID, or None when nothing arrived in time.

    Raises:
        ZoozeeApiClientError: If the broker cannot be reached or rejects the credentials.

    """
    try:
        async with _client(host, port, username, password) as client:
            await client.subscribe("device/#")
            async with asyncio.timeout(timeout):
                async for message in client.messages:
                    if device_id := device_id_from_topic(message.topic.value):
                        return device_id
    except TimeoutError:
        return None
    except aiomqtt.MqttError as error:
        raise _translate(error) from error
    return None


async def async_get_network_info(
    host: str,
    port: int,
    username: str,
    password: str,
    device_id: str,
    timeout: float = CONNECT_TIMEOUT,
) -> dict[str, Any]:
    """
    Ask one robot for its network details, which proves both directions of the connection work.

    Returns:
        The NETWORK_INFO payload: `ip`, `mac` and `ssid`.

    Raises:
        ZoozeeApiClientCommunicationError: If the broker cannot be reached or the robot does not answer in time.
        ZoozeeApiClientAuthenticationError: If the broker rejects the credentials.

    """
    try:
        async with _client(host, port, username, password) as client:
            await client.subscribe(app_topic(device_id))
            await client.publish(robot_topic(device_id), encode(RobotCommand.NETWORK_INFO))
            async with asyncio.timeout(timeout):
                async for raw in client.messages:
                    if not isinstance(raw.payload, (bytes, str)):
                        continue
                    message = decode(raw.payload)
                    if message and message.code == AppReport.NETWORK_INFO and isinstance(message.payload, dict):
                        return message.payload
    except TimeoutError as error:
        msg = f"Robot {device_id} did not answer"
        raise ZoozeeApiClientCommunicationError(msg) from error
    except aiomqtt.MqttError as error:
        raise _translate(error) from error
    msg = f"Connection to {host} closed"
    raise ZoozeeApiClientCommunicationError(msg)


class ZoozeeClient:
    """
    Hold one connection to the robot's broker and keep it alive.

    Reports are handed to the message listeners as they arrive. Reconnecting happens in the background loop that
    `async_run` starts; `connected` says whether it is up right now.
    """

    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        device_id: str,
    ) -> None:
        """Store the connection details; nothing connects until `async_run`."""
        self._host = host
        self._port = port
        self._username = username
        self._password = password
        self._device_id = device_id
        self._client: aiomqtt.Client | None = None
        self._connected = asyncio.Event()
        self._message_listeners: list[MessageCallback] = []
        self._connection_listeners: list[ConnectionCallback] = []
        self._waiters: list[tuple[int, asyncio.Future[Message]]] = []

    @property
    def device_id(self) -> str:
        """The UUID in the robot's topics."""
        return self._device_id

    @property
    def connected(self) -> bool:
        """Whether the broker connection is up."""
        return self._connected.is_set()

    def add_message_listener(self, listener: MessageCallback) -> Callable[[], None]:
        """
        Call `listener` with every report.

        Returns:
            A function that removes the listener again.

        """
        self._message_listeners.append(listener)
        return lambda: self._message_listeners.remove(listener)

    def add_connection_listener(self, listener: ConnectionCallback) -> Callable[[], None]:
        """
        Call `listener` with True or False whenever the connection comes up or drops.

        Returns:
            A function that removes the listener again.

        """
        self._connection_listeners.append(listener)
        return lambda: self._connection_listeners.remove(listener)

    async def async_run(self) -> None:
        """
        Connect, listen, and reconnect with a growing delay until cancelled.

        Raises:
            ZoozeeApiClientAuthenticationError: If the broker rejects the credentials; retrying cannot fix that.

        """
        attempt = 0
        while True:
            try:
                async with _client(self._host, self._port, self._username, self._password) as client:
                    await client.subscribe(app_topic(self._device_id))
                    self._client = client
                    attempt = 0
                    self._set_connected(connected=True)
                    async for message in client.messages:
                        self._dispatch(message.payload)
            except aiomqtt.MqttError as error:
                translated = _translate(error)
                if isinstance(translated, ZoozeeApiClientAuthenticationError):
                    self._set_connected(connected=False)
                    raise translated from error
                _LOGGER.debug("Connection to %s lost: %s", self._host, error)
            finally:
                self._client = None
                self._set_connected(connected=False)
            await asyncio.sleep(RECONNECT_DELAYS[min(attempt, len(RECONNECT_DELAYS) - 1)])
            attempt += 1

    async def async_wait_connected(self, timeout: float = CONNECT_TIMEOUT) -> None:
        """
        Wait until the background loop is connected.

        Raises:
            ZoozeeApiClientCommunicationError: If it is not connected within `timeout`.

        """
        try:
            async with asyncio.timeout(timeout):
                await self._connected.wait()
        except TimeoutError as error:
            msg = f"No connection to {self._host}:{self._port}"
            raise ZoozeeApiClientCommunicationError(msg) from error

    async def async_send(self, code: int, payload: Any = None) -> None:
        """
        Publish one command to the robot.

        Raises:
            ZoozeeApiClientCommunicationError: If there is no connection or the publish fails.

        """
        if (client := self._client) is None:
            msg = "Not connected to the robot"
            raise ZoozeeApiClientCommunicationError(msg)
        body = encode(code, payload)
        _LOGGER.debug("Sending %s", body)
        try:
            await client.publish(robot_topic(self._device_id), body)
        except aiomqtt.MqttError as error:
            raise _translate(error) from error

    async def async_request(
        self,
        code: int,
        payload: Any = None,
        *,
        reply: int,
        timeout: float = CONNECT_TIMEOUT,
    ) -> Message:
        """
        Send a command and wait for the report it is answered with.

        Returns:
            The first report with the code `reply` after the command went out.

        Raises:
            ZoozeeApiClientCommunicationError: If the command cannot be sent or no reply arrives in time.

        """
        future: asyncio.Future[Message] = asyncio.get_running_loop().create_future()
        waiter = (reply, future)
        self._waiters.append(waiter)
        try:
            await self.async_send(code, payload)
            async with asyncio.timeout(timeout):
                return await future
        except TimeoutError as error:
            msg = f"No reply {reply} to command {code}"
            raise ZoozeeApiClientCommunicationError(msg) from error
        finally:
            with contextlib.suppress(ValueError):
                self._waiters.remove(waiter)

    def _dispatch(self, raw: Any) -> None:
        """Decode one payload and hand it to the waiters and listeners."""
        if not isinstance(raw, (bytes, str)) or (message := decode(raw)) is None:
            _LOGGER.debug("Ignoring a payload that is not a report: %r", raw)
            return
        _LOGGER.debug("Received f=%s", message.code)
        for code, future in list(self._waiters):
            if code == message.code and not future.done():
                future.set_result(message)
        for listener in list(self._message_listeners):
            listener(message)

    def _set_connected(self, *, connected: bool) -> None:
        """Record a connection change and tell the listeners when it is one."""
        if connected == self._connected.is_set():
            return
        if connected:
            self._connected.set()
        else:
            self._connected.clear()
        for listener in list(self._connection_listeners):
            listener(connected)
