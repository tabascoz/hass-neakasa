"""Number entity for voice prompt volume on a robot vacuum."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import callback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..base_entity import write_state_if_changed
from ..coordinator import NeakasaCoordinator, NeakasaDeviceSnapshot

if TYPE_CHECKING:
    from homeassistant.helpers.device_registry import DeviceInfo


class NeakasaVacuumVolumeNumber(CoordinatorEntity[NeakasaCoordinator], NumberEntity):
    """Voice volume slider (0-100%) for a robot vacuum."""

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_translation_key = "vacuum_volume"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:volume-high"

    def __init__(
        self,
        coordinator: NeakasaCoordinator,
        device_info: DeviceInfo,
        iot_id: str,
    ) -> None:
        """Initialize the number entity."""
        super().__init__(coordinator)
        self._iot_id = iot_id
        self.device_info = device_info
        self._attr_unique_id = f"{iot_id}-vacuum_volume"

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
    def native_value(self) -> float | None:
        """Return the current volume level (0-100)."""
        snap = self._snap
        if snap is None or snap.volume is None:
            return None
        return float(snap.volume)

    async def async_set_native_value(self, value: float) -> None:
        """Set the volume level (0-100)."""
        if (
            not self._attr_native_min_value <= value <= self._attr_native_max_value
            or value != int(value)
        ):
            msg = f"Invalid volume level: {value}"
            raise ValueError(msg)
        await self.coordinator.set_property(self._iot_id, "volume", int(value))
