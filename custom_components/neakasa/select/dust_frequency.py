"""Select entity for dust collection frequency on a robot vacuum."""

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

_DUST_FREQ_OPTIONS = [
    "never",
    "every_clean",
    "every_2_cleans",
    "every_3_cleans",
]


class NeakasaDustFrequencySelect(CoordinatorEntity[NeakasaCoordinator], SelectEntity):
    """Select entity for robot vacuum dust collection frequency."""

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_translation_key = "dust_frequency"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:delete-sweep"
    _attr_options = _DUST_FREQ_OPTIONS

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
        self._attr_unique_id = f"{iot_id}-dust_frequency"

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
        """Return the current dust collection frequency option."""
        snap = self._snap
        if snap is None or snap.dust_freq is None:
            return None
        if 0 <= snap.dust_freq < len(_DUST_FREQ_OPTIONS):
            return _DUST_FREQ_OPTIONS[snap.dust_freq]
        return None

    async def async_select_option(self, option: str) -> None:
        """Set the dust collection frequency."""
        if option not in _DUST_FREQ_OPTIONS:
            msg = f"Invalid dust frequency option: {option}"
            raise ValueError(msg)
        await self.coordinator.set_property(
            self._iot_id, "dust_freq", _DUST_FREQ_OPTIONS.index(option)
        )
