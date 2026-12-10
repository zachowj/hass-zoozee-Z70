"""The map the robot has built, drawn with the rooms, the virtual walls, its path, the dock and the robot."""

from typing import TYPE_CHECKING

from custom_components.zoozee.entity import ZoozeeEntity
from custom_components.zoozee.entity_utils.map_render import MapMarkers, render_map
from homeassistant.components.image import ImageEntity, ImageEntityDescription
from homeassistant.core import callback
import homeassistant.util.dt as dt_util

if TYPE_CHECKING:
    from custom_components.zoozee.coordinator import Pose, ZoozeeDataUpdateCoordinator
    from homeassistant.core import HomeAssistant

ENTITY_DESCRIPTION = ImageEntityDescription(key="map", translation_key="map")

_POSE_PRECISION = 1


def _rounded(pose: Pose | None) -> tuple[float, float] | None:
    return None if pose is None else (round(pose.x, _POSE_PRECISION), round(pose.y, _POSE_PRECISION))


class ZoozeeMapImage(ImageEntity, ZoozeeEntity):
    """
    The robot's map as a PNG.

    The picture changes when the map, the trail, the route ahead or the robot's position (to the nearest 10 cm)
    changes, and is drawn on the first request after that.
    """

    _attr_content_type = "image/png"

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: ZoozeeDataUpdateCoordinator,
        entity_description: ImageEntityDescription,
    ) -> None:
        """Initialize the map image."""
        ZoozeeEntity.__init__(self, coordinator, entity_description)
        ImageEntity.__init__(self, hass)
        self._drawn: tuple[object, ...] | None = None
        self._png: bytes | None = None
        self._update_picture()

    def _picture_key(self) -> tuple[object, ...]:
        state = self.coordinator.data
        return (state.map_revision, _rounded(state.pose), _rounded(state.dock_pose))

    def _update_picture(self) -> None:
        if self.coordinator.data.floor_map is None:
            return
        key = self._picture_key()
        if key != self._drawn:
            self._drawn = key
            self._png = None
            self._attr_image_last_updated = dt_util.utcnow()

    @callback
    def _handle_coordinator_update(self) -> None:
        self._update_picture()
        super()._handle_coordinator_update()

    async def async_image(self) -> bytes | None:
        """
        Draw the map, or hand out the picture already drawn for this state.

        Returns:
            The PNG, or None until the robot has sent a map.

        """
        state = self.coordinator.data
        if state.floor_map is None:
            return None
        if self._png is None:
            pose, dock = state.pose, state.dock_pose
            markers = MapMarkers(
                track=state.track,
                path=state.path,
                robot=None if pose is None else (pose.x, pose.y, pose.yaw),
                dock=None if dock is None else (dock.x, dock.y),
                labels=[(str(room.id), *room.center) for room in state.rooms or () if room.center is not None],
                virtual_walls=state.virtual_walls,
            )
            self._png = await self.hass.async_add_executor_job(render_map, state.floor_map, state.room_map, markers)
        return self._png
