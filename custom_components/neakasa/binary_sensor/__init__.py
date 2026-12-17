"""Binary_Sensor platform for Neakasa."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback  # noqa: TC002

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

    from ..coordinator import NeakasaCoordinator
    from ..data import NeakasaConfigEntry

from ..const import DOMAIN
from .bin_full import NeakasaBinFullBinarySensor
from .bowl_in_place import NeakasaBowlInPlaceBinarySensor
from .cover_absent import NeakasaCoverAbsentBinarySensor
from .problem import NeakasaProblemBinarySensor
from .serving_food import NeakasaServingFoodBinarySensor


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up binary_sensor entities for all discovered devices."""
    entry = cast("NeakasaConfigEntry", config_entry)
    coordinator: NeakasaCoordinator = entry.runtime_data.coordinator

    _seen_iot_ids: set[str] = set()

    @callback
    def _discover() -> None:
        entities: list = []
        for iot_id, snap in coordinator.data.items():
            if iot_id in _seen_iot_ids:
                continue
            _seen_iot_ids.add(iot_id)
            device_info = DeviceInfo(
                name=snap.display_name,
                model=snap.product_key or None,
                manufacturer="Neakasa",
                identifiers={(DOMAIN, iot_id)},
            )
            if snap.category_key == "petFeeder":
                entities.extend(
                    [
                        NeakasaCoverAbsentBinarySensor(
                            coordinator, device_info, iot_id
                        ),
                        NeakasaBowlInPlaceBinarySensor(
                            coordinator, device_info, iot_id
                        ),
                        NeakasaServingFoodBinarySensor(
                            coordinator, device_info, iot_id
                        ),
                        NeakasaProblemBinarySensor(coordinator, device_info, iot_id),
                    ]
                )
                continue
            if snap.category_key == "RobotCleaner":
                continue
            entities.append(
                NeakasaBinFullBinarySensor(coordinator, device_info, iot_id),
            )
        async_add_entities(entities)

    _discover()
    config_entry.async_on_unload(coordinator.async_add_listener(_discover))
