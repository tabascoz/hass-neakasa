"""Binary sensor for whether the feeder says it is holding a fault."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import callback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..base_entity import write_state_if_changed
from ..coordinator import NeakasaCoordinator, NeakasaDeviceSnapshot
from ..feeder_faults import feeder_fault_present

if TYPE_CHECKING:
    from homeassistant.helpers.device_registry import DeviceInfo


class NeakasaProblemBinarySensor(
    CoordinatorEntity[NeakasaCoordinator], BinarySensorEntity
):
    """
    Whether the feeder states it is holding a fault of any kind.

    This is the same report the error sensor reads, reduced to the one thing an
    automation asks: the machine states a fault code, or it states none. It is on
    for any code the machine holds, including a number its own definition never
    spelled, because an unnamed fault is still a fault. The event channel is not
    read for this: it answers the last fault the machine reported rather than the
    one it holds, which on 2026-11-21 left a week-old record standing on a box
    that was working.
    """

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_translation_key = "problem"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(
        self,
        coordinator: NeakasaCoordinator,
        device_info: DeviceInfo,
        iot_id: str,
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator)
        self._iot_id = iot_id
        self.device_info = device_info
        self._attr_unique_id = f"{iot_id}-problem"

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
    def is_on(self) -> bool:
        """Return whether the machine states a fault it is holding."""
        snap = self._snap
        if snap is None:
            return False
        return feeder_fault_present(snap.device_state_param)
