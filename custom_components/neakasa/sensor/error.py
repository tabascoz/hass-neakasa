"""Sensor for the fault the feeder says it is holding."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import callback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..base_entity import write_state_if_changed
from ..coordinator import NeakasaCoordinator, NeakasaDeviceSnapshot
from ..feeder_faults import feeder_fault_slug

if TYPE_CHECKING:
    from homeassistant.helpers.device_registry import DeviceInfo


class NeakasaErrorSensor(CoordinatorEntity[NeakasaCoordinator], SensorEntity):
    """
    The fault the feeder states it is holding, named as its definition names it.

    The answer is the code inside the machine's own state key, which it re-pushes
    when its state changes: on 2026-11-28T23:58:17Z a jammed grinder moved that
    key to a held fault carrying code 13, and the same key carried 0 again while
    the unit prepared its next meal. The code is read rather than polled for, so
    this costs no cloud call beyond the scan the entry already makes, and it is
    as fresh as the moment the machine made the claim - which the attributes
    name, because a fault reported at 23:58 is a fault at 23:58.
    """

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_translation_key = "error"
    _attr_icon = "mdi:alert-circle"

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
        self._attr_unique_id = f"{iot_id}-error"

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
    def extra_state_attributes(self) -> dict[str, int | str | None]:
        """The fault the answer comes from, and when the machine stated it."""
        return self.coordinator.error_evidence(self._iot_id)

    @property
    def native_value(self) -> str | int | None:
        """Return the fault the machine states, or None when it states none."""
        snap = self._snap
        if snap is None:
            return None
        return feeder_fault_slug(snap.device_state_param)
