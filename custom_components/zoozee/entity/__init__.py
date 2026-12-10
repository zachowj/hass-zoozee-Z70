"""
Entity package for zoozee.

All platform entities inherit from (PlatformEntity, ZoozeeEntity), platform class first. Entities read
coordinator.data and send commands through coordinator.async_command, never through the client.
"""

from .base import ZoozeeEntity

__all__ = ["ZoozeeEntity"]
