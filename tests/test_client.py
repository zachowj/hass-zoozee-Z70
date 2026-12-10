"""The MQTT client's message handling, without a broker."""

import asyncio
from typing import Any

import pytest

from custom_components.zoozee.api import ZoozeeApiClientCommunicationError, ZoozeeClient
from custom_components.zoozee.api.protocol import Message

from .conftest import DEVICE_ID  # noqa: TID251 - The fake robot and captured constants are shared from conftest.

pytestmark = pytest.mark.unit


class _Publisher:
    def __init__(self) -> None:
        self.published: list[tuple[str, Any]] = []

    async def publish(self, topic: str, payload: Any) -> None:
        self.published.append((topic, payload))


def _client() -> tuple[ZoozeeClient, _Publisher]:
    client = ZoozeeClient(host="192.0.2.10", port=19883, username="u", password="p", device_id=DEVICE_ID)
    publisher = _Publisher()
    client._client = publisher  # type: ignore[assignment] - Stands in for the aiomqtt client.  # noqa: SLF001
    return client, publisher


async def test_send_publishes_to_robot_topic() -> None:
    """Commands go to the robot topic as compact JSON."""
    client, publisher = _client()
    await client.async_send(24, 1)
    assert publisher.published == [(f"device/{DEVICE_ID}/robot", '{"f":24,"p":1}')]


async def test_send_without_connection() -> None:
    """Sending without a connection raises the client's communication error."""
    client = ZoozeeClient(host="192.0.2.10", port=19883, username="u", password="p", device_id=DEVICE_ID)
    with pytest.raises(ZoozeeApiClientCommunicationError):
        await client.async_send(26)


async def test_listeners_and_request() -> None:
    """Reports reach the listeners, and a request resolves with its reply."""
    client, _ = _client()
    received: list[Message] = []
    remove = client.add_message_listener(received.append)

    request = asyncio.ensure_future(client.async_request(57, reply=24, timeout=1))
    await asyncio.sleep(0)
    client._dispatch(b'{"f":3,"p":80}')  # noqa: SLF001
    client._dispatch(b"not json")  # noqa: SLF001
    client._dispatch(b'{"f":24,"p":{"mac":"aa"}}')  # noqa: SLF001

    assert await request == Message(code=24, payload={"mac": "aa"})
    assert [message.code for message in received] == [3, 24]

    remove()
    client._dispatch(b'{"f":3,"p":81}')  # noqa: SLF001
    assert len(received) == 2


async def test_request_times_out() -> None:
    """A request with no reply raises the client's communication error."""
    client, _ = _client()
    with pytest.raises(ZoozeeApiClientCommunicationError):
        await client.async_request(57, reply=24, timeout=0.01)


async def test_connection_listener() -> None:
    """Connection listeners hear about changes, not repeats."""
    client, _ = _client()
    changes: list[bool] = []
    client.add_connection_listener(changes.append)
    client._set_connected(connected=True)  # noqa: SLF001
    client._set_connected(connected=True)  # noqa: SLF001
    client._set_connected(connected=False)  # noqa: SLF001
    assert changes == [True, False]
    assert client.connected is False
