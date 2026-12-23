"""Select entity for mopping water level on a robot vacuum."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import callback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..base_entity import write_state_if_changed
from ..coordinator import NeakasaCoordinator, NeakasaDeviceSnapshot

if TYPE_CHECKING:
    from homeassistant.helpers.device_registry import DeviceInfo

_WATER_OPTIONS = ["off", "low", "medium", "high"]


class NeakasaWaterLevelSelect(CoordinatorEntity[NeakasaCoordinator], SelectEntity):
    """Select entity for robot vacuum mopping water level."""

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_translation_key = "water_level"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:water"
    _attr_options = _WATER_OPTIONS

    def __init__(
        self,
        coordinator: NeakasaCoordinator,
        device_info: DeviceInfo,
        iot_id: str,
    ) -> None:
        """Initialize the select entity."""
        super().__init__(coordinator)
        self._iot_id = iot_id
        self.device_info = device_info
        self._attr_unique_id = f"{iot_id}-water_level"

    @callback
    def _handle_coordinator_update(self) -> None:
        write_state_if_changed(self, self._iot_id)

    async def async_update(self) -> None:
        """Update entity state from coordinator data."""
        if self.entity_id is None:
            return
        self._handle_coordinator_update()

    async def async_added_to_hass(self) -> None:
        """Write initial state once entity_id is assigned."""
        await super().async_added_to_hass()
        self._handle_coordinator_update()

    @property
    def _snap(self) -> NeakasaDeviceSnapshot | None:
        return self.coordinator.device_snapshot(self._iot_id)

    @property
    def current_option(self) -> str | None:
        """Return the current water level option."""
        snap = self._snap
        if snap is None or snap.water_level is None:
            return None
        if 0 <= snap.water_level < len(_WATER_OPTIONS):
            return _WATER_OPTIONS[snap.water_level]
        return None

    async def async_select_option(self, option: str) -> None:
        """Set the water level."""
        if option not in _WATER_OPTIONS:
            msg = f"Invalid water level option: {option}"
            raise ValueError(msg)
        await self.coordinator.set_property(
            self._iot_id, "water_level", _WATER_OPTIONS.index(option)
        )
