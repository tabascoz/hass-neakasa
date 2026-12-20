"""Sensor for remaining filter life on a robot vacuum."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import callback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..base_entity import write_state_if_changed
from ..const import VACUUM_FILTER_LIFE_MINUTES
from ..coordinator import NeakasaCoordinator, NeakasaDeviceSnapshot

if TYPE_CHECKING:
    from homeassistant.helpers.device_registry import DeviceInfo


class NeakasaFilterTimeSensor(CoordinatorEntity[NeakasaCoordinator], SensorEntity):
    """Remaining hours of filter life for a robot vacuum."""

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_translation_key = "filter_time"
    _attr_native_unit_of_measurement = UnitOfTime.HOURS
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:air-filter"

    def __init__(
        self,
        coordinator: NeakasaCoordinator,
        device_info: DeviceInfo,
        iot_id: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._iot_id = iot_id
        self.device_info = device_info
        self._attr_unique_id = f"{iot_id}-filter_time"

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
    def native_value(self) -> int | None:
        """Return remaining filter life in hours."""
        snap = self._snap
        if snap is None or snap.filter_used_minutes is None:
            return None
        return max(0, (VACUUM_FILTER_LIFE_MINUTES - snap.filter_used_minutes) // 60)

    @property
    def extra_state_attributes(self) -> dict[str, int]:
        """Return remaining filter life percentage."""
        snap = self._snap
        if snap is None or snap.filter_used_minutes is None:
            return {}
        pct = max(
            0, 100 - int((snap.filter_used_minutes * 100) / VACUUM_FILTER_LIFE_MINUTES)
        )
        return {"percentage": pct}
