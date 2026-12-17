"""Sensor platform for Neakasa."""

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
from .battery import NeakasaBatterySensor
from .battery_state import NeakasaBatteryStateSensor
from .bin_state import NeakasaBinStateSensor
from .bowl_weight import NeakasaBowlWeightSensor
from .bucket_status import NeakasaBucketStatusSensor
from .cat_weight import NeakasaCatWeightSensor
from .clean_area import NeakasaCleanAreaSensor
from .clean_time import NeakasaCleanTimeSensor
from .cloud_session import NeakasaCloudSessionStatusSensor
from .deep_clean_state import NeakasaDeepCleanStateSensor
from .desiccant_days_left import NeakasaDesiccantDaysLeftSensor
from .device_serial import NeakasaDeviceSerialSensor
from .device_status import NeakasaDeviceStatusSensor
from .error import NeakasaErrorSensor
from .filter_life_percent import NeakasaFilterLifePercentSensor
from .filter_time import NeakasaFilterTimeSensor
from .firmware_version import NeakasaFirmwareVersionSensor
from .food_intake_today import NeakasaFoodIntakeTodaySensor
from .food_intake_today_liquid import NeakasaFoodIntakeTodayLiquidSensor
from .food_intake_today_solids import NeakasaFoodIntakeTodaySolidsSensor
from .food_level import NeakasaFoodLevelSensor
from .label import NeakasaLabelSensor
from .last_bin_clean_food import NeakasaFoodBinCleanSensor
from .last_bin_clean_water import NeakasaWaterBinCleanSensor
from .last_usage import NeakasaLastUsageSensor
from .mac_address import NeakasaMacAddressSensor
from .main_brush_life_percent import NeakasaMainBrushLifePercentSensor
from .main_brush_time import NeakasaMainBrushTimeSensor
from .model import NeakasaModelSensor
from .nickname import NeakasaNicknameSensor
from .sand_level_state import NeakasaSandLevelStateSensor
from .sand_percent import NeakasaSandPercentSensor
from .side_brush_life_percent import NeakasaSideBrushLifePercentSensor
from .side_brush_time import NeakasaSideBrushTimeSensor
from .stay_time import NeakasaStayTimeSensor
from .sweeping_times import NeakasaSweepingTimesSensor
from .total_clean_areas import NeakasaTotalCleanAreasSensor
from .total_clean_times import NeakasaTotalCleanTimesSensor
from .water_level import NeakasaWaterLevelSensor
from .wifi_rssi import NeakasaWifiRssiSensor


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensor entities for all discovered devices."""
    entry = cast("NeakasaConfigEntry", config_entry)
    coordinator: NeakasaCoordinator = entry.runtime_data.coordinator

    # One name for the account device, shared by the platforms that add
    # the account-level entities. It follows the config entry, not the
    # credentials, so reconfiguring to another account keeps this device.
    account_id = f"account:{config_entry.entry_id}"

    _seen_iot_ids: set[str] = set()
    _account_added = False

    @callback
    def _discover() -> None:
        nonlocal _account_added
        entities: list = []
        if not _account_added:
            # The account-level entities exist once per config entry, not once
            # per device: what they describe is the account, not a machine.
            _account_added = True
            entities.append(
                NeakasaCloudSessionStatusSensor(
                    coordinator,
                    DeviceInfo(
                        name="Neakasa account",
                        manufacturer="Neakasa",
                        identifiers={(DOMAIN, account_id)},
                    ),
                    account_id,
                ),
            )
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
            entities.append(NeakasaLabelSensor(coordinator, device_info, iot_id))
            if snap.category_key == "petFeeder":
                entities.extend(
                    [
                        NeakasaFoodLevelSensor(coordinator, device_info, iot_id),
                        NeakasaWaterLevelSensor(coordinator, device_info, iot_id),
                        NeakasaBatterySensor(coordinator, device_info, iot_id),
                        NeakasaBatteryStateSensor(coordinator, device_info, iot_id),
                        NeakasaWifiRssiSensor(coordinator, device_info, iot_id),
                        NeakasaDeviceStatusSensor(coordinator, device_info, iot_id),
                        NeakasaErrorSensor(coordinator, device_info, iot_id),
                        NeakasaBowlWeightSensor(coordinator, device_info, iot_id),
                        NeakasaDeepCleanStateSensor(coordinator, device_info, iot_id),
                        NeakasaDesiccantDaysLeftSensor(
                            coordinator, device_info, iot_id
                        ),
                        NeakasaDeviceSerialSensor(coordinator, device_info, iot_id),
                        NeakasaFirmwareVersionSensor(coordinator, device_info, iot_id),
                        NeakasaFoodIntakeTodaySensor(coordinator, device_info, iot_id),
                        NeakasaFoodIntakeTodaySolidsSensor(
                            coordinator, device_info, iot_id
                        ),
                        NeakasaFoodIntakeTodayLiquidSensor(
                            coordinator, device_info, iot_id
                        ),
                        NeakasaWaterBinCleanSensor(coordinator, device_info, iot_id),
                        NeakasaFoodBinCleanSensor(coordinator, device_info, iot_id),
                    ]
                )
                continue
            if snap.category_key == "RobotCleaner":
                entities.extend(
                    [
                        NeakasaBatterySensor(coordinator, device_info, iot_id),
                        NeakasaCleanAreaSensor(coordinator, device_info, iot_id),
                        NeakasaCleanTimeSensor(coordinator, device_info, iot_id),
                        NeakasaTotalCleanAreasSensor(coordinator, device_info, iot_id),
                        NeakasaTotalCleanTimesSensor(coordinator, device_info, iot_id),
                        NeakasaSweepingTimesSensor(coordinator, device_info, iot_id),
                        NeakasaFilterTimeSensor(coordinator, device_info, iot_id),
                        NeakasaFilterLifePercentSensor(
                            coordinator, device_info, iot_id
                        ),
                        NeakasaMainBrushTimeSensor(coordinator, device_info, iot_id),
                        NeakasaMainBrushLifePercentSensor(
                            coordinator, device_info, iot_id
                        ),
                        NeakasaSideBrushTimeSensor(coordinator, device_info, iot_id),
                        NeakasaSideBrushLifePercentSensor(
                            coordinator, device_info, iot_id
                        ),
                        NeakasaMacAddressSensor(coordinator, device_info, iot_id),
                        NeakasaNicknameSensor(coordinator, device_info, iot_id),
                        NeakasaModelSensor(coordinator, device_info, iot_id),
                        NeakasaWifiRssiSensor(coordinator, device_info, iot_id),
                    ]
                )
                continue
            entities.extend(
                [
                    NeakasaSandPercentSensor(coordinator, device_info, iot_id),
                    NeakasaWifiRssiSensor(coordinator, device_info, iot_id),
                    NeakasaStayTimeSensor(coordinator, device_info, iot_id),
                    NeakasaLastUsageSensor(coordinator, device_info, iot_id),
                    NeakasaBucketStatusSensor(coordinator, device_info, iot_id),
                    NeakasaSandLevelStateSensor(coordinator, device_info, iot_id),
                    NeakasaBinStateSensor(coordinator, device_info, iot_id),
                ]
            )
            entities.extend(
                NeakasaCatWeightSensor(
                    coordinator,
                    device_info,
                    iot_id,
                    cat_name=cat["name"],
                    cat_id=cat["id"],
                )
                for cat in snap.cat_list
            )
        async_add_entities(entities)

    _discover()
    config_entry.async_on_unload(coordinator.async_add_listener(_discover))
