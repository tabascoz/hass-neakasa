"""Vacuum entity for Neabot / Neakasa robot vacuum cleaners."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any, ClassVar

from homeassistant.components.vacuum import (
    StateVacuumEntity,
    VacuumActivity,
    VacuumEntityFeature,
)
from homeassistant.core import callback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..base_entity import write_state_if_changed
from ..const import VACUUM_FAN_SPEEDS
from ..coordinator import NeakasaCoordinator, NeakasaDeviceSnapshot

if TYPE_CHECKING:
    from homeassistant.helpers.device_registry import DeviceInfo

_MODE_ACTIVITY: dict[int, VacuumActivity] = {
    0: VacuumActivity.IDLE,
    2: VacuumActivity.CLEANING,
    3: VacuumActivity.DOCKED,
    10: VacuumActivity.PAUSED,
    11: VacuumActivity.ERROR,
    12: VacuumActivity.IDLE,
    13: VacuumActivity.RETURNING,
    14: VacuumActivity.DOCKED,
    15: VacuumActivity.PAUSED,
    16: VacuumActivity.IDLE,
    17: VacuumActivity.CLEANING,
    18: VacuumActivity.CLEANING,
    19: VacuumActivity.DOCKED,
    20: VacuumActivity.CLEANING,
}


class NeakasaVacuum(CoordinatorEntity[NeakasaCoordinator], StateVacuumEntity):
    """Robot vacuum entity for Neabot Q11 devices."""

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_translation_key = "vacuum"
    _attr_supported_features = (
        VacuumEntityFeature.START
        | VacuumEntityFeature.PAUSE
        | VacuumEntityFeature.STOP
        | VacuumEntityFeature.RETURN_HOME
        | VacuumEntityFeature.FAN_SPEED
        | VacuumEntityFeature.STATE
        | VacuumEntityFeature.LOCATE
    )
    _attr_fan_speed_list: ClassVar[list[str]] = list(VACUUM_FAN_SPEEDS)

    def __init__(
        self,
        coordinator: NeakasaCoordinator,
        device_info: DeviceInfo,
        iot_id: str,
    ) -> None:
        """Initialize the vacuum entity."""
        super().__init__(coordinator)
        self._iot_id = iot_id
        self.device_info = device_info
        self._attr_unique_id = f"{iot_id}-vacuum"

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
    def activity(self) -> VacuumActivity | None:
        """Return the current activity of the vacuum."""
        snap = self._snap
        if snap is None:
            return None
        if snap.pause_switch:
            return VacuumActivity.PAUSED
        if snap.work_mode is None:
            return VacuumActivity.IDLE
        return _MODE_ACTIVITY.get(snap.work_mode, VacuumActivity.IDLE)

    @property
    def fan_speed(self) -> str | None:
        """Return the fan speed of the vacuum cleaner."""
        snap = self._snap
        if snap is None:
            return None
        speed = snap.wind_power
        if 0 <= speed < len(self._attr_fan_speed_list):
            return self._attr_fan_speed_list[speed]
        return None

    def _schedule_delayed_refresh(self, delay: float = 4.0) -> None:
        """Schedule a coordinator refresh after the vacuum reports its new state."""
        if self.hass is None:
            return

        async def _refresh() -> None:
            await asyncio.sleep(delay)
            await self.coordinator.async_request_refresh()

        self.hass.async_create_task(_refresh())

    async def async_start(self) -> None:
        """Start or resume cleaning."""
        snap = self._snap
        if snap is not None and snap.work_mode == 0:
            await self.coordinator.invoke_service(self._iot_id, "clean")
        else:
            await self.coordinator.set_property(self._iot_id, "pause_switch", 0)
        self._schedule_delayed_refresh()

    async def async_pause(self) -> None:
        """Pause cleaning."""
        await self.coordinator.set_property(self._iot_id, "pause_switch", 1)
        self._schedule_delayed_refresh()

    async def async_stop(self, **kwargs: Any) -> None:  # noqa: ARG002
        """Stop cleaning and return to base."""
        await self.coordinator.set_property(self._iot_id, "pause_switch", 1)
        await self.coordinator.invoke_service(self._iot_id, "go_home")
        self._schedule_delayed_refresh()

    async def async_return_to_base(self, **kwargs: Any) -> None:  # noqa: ARG002
        """Return the vacuum to its charging base."""
        await self.coordinator.invoke_service(self._iot_id, "go_home")
        self._schedule_delayed_refresh()

    async def async_set_fan_speed(
        self,
        fan_speed: str,
        **kwargs: Any,  # noqa: ARG002
    ) -> None:
        """Set the vacuum fan speed."""
        if fan_speed not in self._attr_fan_speed_list:
            return
        speed_idx = self._attr_fan_speed_list.index(fan_speed)
        await self.coordinator.set_property(self._iot_id, "wind_power", speed_idx)

    async def async_locate(self, **kwargs: Any) -> None:  # noqa: ARG002
        """Play the locate sound on the vacuum."""
        await self.coordinator.invoke_service(self._iot_id, "locate")
