"""Exceptions raised by the zoozee API client."""


class ZoozeeApiClientError(Exception):
    """Base exception of the API client."""


class ZoozeeApiClientCommunicationError(ZoozeeApiClientError):
    """The broker cannot be reached, the connection dropped, or the robot did not answer."""


class ZoozeeApiClientAuthenticationError(ZoozeeApiClientError):
    """The broker rejected the username or password."""
