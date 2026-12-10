"""
API package for zoozee.

Exception hierarchy:
    ZoozeeApiClientError (base)
    ├── ZoozeeApiClientCommunicationError (network/timeout)
    │   └── ZoozeeApiClientRateLimitError (429, carries retry_after)
    └── ZoozeeApiClientAuthenticationError (401/403)

The coordinator maps them onto ConfigEntryAuthFailed and UpdateFailed; nothing else
in the integration imports this package.
"""

from .client import (
    FAN_SPEEDS,
    ZoozeeApiClient,
    ZoozeeApiClientAuthenticationError,
    ZoozeeApiClientCommunicationError,
    ZoozeeApiClientError,
    ZoozeeApiClientRateLimitError,
)

__all__ = [
    "FAN_SPEEDS",
    "ZoozeeApiClient",
    "ZoozeeApiClientAuthenticationError",
    "ZoozeeApiClientCommunicationError",
    "ZoozeeApiClientError",
    "ZoozeeApiClientRateLimitError",
]
