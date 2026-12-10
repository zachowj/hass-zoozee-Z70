"""
API package for zoozee: the MQTT client for the broker that runs on the robot.

Exception hierarchy:
    ZoozeeApiClientError (base)
    ├── ZoozeeApiClientCommunicationError (unreachable, dropped, no reply)
    └── ZoozeeApiClientAuthenticationError (CONNACK 4/5)

The broker has no rate limit, so there is no rate-limit exception. The coordinator maps these onto Home Assistant's
exceptions; nothing else in the integration imports this package.
"""

from .client import ZoozeeClient, async_discover_device_id, async_get_network_info
from .exceptions import ZoozeeApiClientAuthenticationError, ZoozeeApiClientCommunicationError, ZoozeeApiClientError

__all__ = [
    "ZoozeeApiClientAuthenticationError",
    "ZoozeeApiClientCommunicationError",
    "ZoozeeApiClientError",
    "ZoozeeClient",
    "async_discover_device_id",
    "async_get_network_info",
]
