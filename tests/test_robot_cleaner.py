"""Tests for the Neabot Q11 (RobotCleaner) integration path."""

from __future__ import annotations

import copy
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.components.vacuum import VacuumActivity, VacuumEntityFeature
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant

from custom_components.neakasa.api import APIConnectionError, NeakasaAPI
from custom_components.neakasa.api_client import NeakasaApiClient
from custom_components.neakasa.binary_sensor import (
    async_setup_entry as binary_sensor_setup_entry,
)
from custom_components.neakasa.button import async_setup_entry as button_setup_entry
from custom_components.neakasa.coordinator import (
    NeakasaCoordinator,
    NeakasaDeviceSnapshot,
    _build_device_snapshot,
    _build_robot_cleaner_snapshot,
)
from custom_components.neakasa.exceptions import (
    NeakasaApiClientCommunicationError,
    NeakasaApiClientSessionExpiredError,
)
from custom_components.neakasa.number import async_setup_entry as number_setup_entry
from custom_components.neakasa.select import async_setup_entry as select_setup_entry
from custom_components.neakasa.sensor import async_setup_entry as sensor_setup_entry
from custom_components.neakasa.sensor.clean_area import NeakasaCleanAreaSensor
from custom_components.neakasa.sensor.clean_time import NeakasaCleanTimeSensor
from custom_components.neakasa.sensor.filter_time import NeakasaFilterTimeSensor
from custom_components.neakasa.sensor.mac_address import NeakasaMacAddressSensor
from custom_components.neakasa.sensor.main_brush_time import NeakasaMainBrushTimeSensor
from custom_components.neakasa.sensor.model import NeakasaModelSensor
from custom_components.neakasa.sensor.nickname import NeakasaNicknameSensor
from custom_components.neakasa.sensor.side_brush_time import NeakasaSideBrushTimeSensor
from custom_components.neakasa.sensor.sweeping_times import NeakasaSweepingTimesSensor
from custom_components.neakasa.sensor.total_clean_areas import (
    NeakasaTotalCleanAreasSensor,
)
from custom_components.neakasa.sensor.total_clean_times import (
    NeakasaTotalCleanTimesSensor,
)
from custom_components.neakasa.switch import async_setup_entry as switch_setup_entry
from custom_components.neakasa.switch.led_switch import NeakasaLedSwitch
from custom_components.neakasa.switch.quiet_mode import NeakasaQuietModeSwitch
from custom_components.neakasa.text import async_setup_entry as text_setup_entry
from custom_components.neakasa.vacuum import async_setup_entry as vacuum_setup_entry
from custom_components.neakasa.vacuum.robot_vacuum import NeakasaVacuum

FAKE_Q11_PROPERTIES: dict = {
    "WorkMode": {"value": 3},
    "PauseSwitch": {"value": 0},
    "WindPower": {"value": 2},
    "BatteryState": {"value": 95},
    "CleanAreas": {"value": 15},
    "CleanRunTime": {"value": 1200},
    "TotalCleanAreas": {"value": 150},
    "TotalCleanTimes": {"value": 24000},
    "RunTimes": {"value": 15},
    "FilterTime": {"value": 600},
    "MainBrushTime": {"value": 1200},
    "SideBrushTime": {"value": 600},
    "LedSwitch": {"value": 1},
    "Quiet": {"value": 0},
    "MACAddress": {"value": "AA:BB:CC:DD:EE:FF"},
    "WiFI_RSSI": {"value": -58},
}

FAKE_DEVICE_INFO = {"identifiers": {("neakasa", "q11-001")}}


def _q11_snapshot(**overrides) -> NeakasaDeviceSnapshot:
    snap = _build_robot_cleaner_snapshot(
        "q11-001",
        "Q11SERIAL001",
        FAKE_Q11_PROPERTIES,
        "a1q11pk",
        "Sweeper",
        nickname="Sweeper",
        model_name="Neabot - Q11",
    )
    for key, value in overrides.items():
        setattr(snap, key, value)
    return snap


def _mock_coord(snap: NeakasaDeviceSnapshot | None = None) -> MagicMock:
    coord = MagicMock()
    coord.device_snapshot.return_value = snap
    coord.set_property = AsyncMock()
    coord.invoke_service = AsyncMock()
    coord.async_request_refresh = AsyncMock()
    coord.state_fingerprint.return_value = "fp-1"
    return coord


def test_build_robot_cleaner_snapshot() -> None:
    snap = _q11_snapshot()
    assert snap.category_key == "RobotCleaner"
    assert snap.work_mode == 3
    assert snap.pause_switch is False
    assert snap.wind_power == 2
    assert snap.battery_percent == 95
    assert snap.clean_area == 15
    assert snap.clean_time_minutes == 20
    assert snap.total_clean_area == 150
    assert snap.total_clean_time_minutes == 400
    assert snap.sweeping_times == 15
    assert snap.filter_used_minutes == 600
    assert snap.main_brush_used_minutes == 1200
    assert snap.side_brush_used_minutes == 600
    assert snap.led_switch is True
    assert snap.quiet_mode is False
    assert snap.mac_address == "AA:BB:CC:DD:EE:FF"
    assert snap.wifi_rssi == -58
    assert snap.nickname == "Sweeper"
    assert snap.model_name == "Neabot - Q11"


def test_build_robot_cleaner_missing_and_fallback_keys() -> None:
    props = copy.deepcopy(FAKE_Q11_PROPERTIES)
    props.pop("WiFI_RSSI")
    props["NetWorkStatus"] = {"value": {"WiFi_RSSI": -64}}
    props["productModel"] = {"value": "Q11-Wire"}
    props.pop("FilterTime")
    snap = _build_device_snapshot(
        "q11-002",
        "Q11SERIAL002",
        props,
        {},
        0,
        category_key="RobotCleaner",
        product_key="pk",
        label="",
    )
    assert snap.wifi_rssi == -64
    assert snap.model_name == "Q11-Wire"
    assert snap.filter_used_minutes is None
    assert snap.nickname is None


def test_vacuum_activity_mapping() -> None:
    coord = _mock_coord(None)
    vacuum = NeakasaVacuum(coord, FAKE_DEVICE_INFO, "q11-001")
    assert vacuum.activity is None
    assert vacuum.fan_speed is None
    assert vacuum.supported_features & VacuumEntityFeature.LOCATE

    cases = [
        ({"work_mode": 0, "pause_switch": False}, VacuumActivity.IDLE),
        ({"work_mode": 2, "pause_switch": False}, VacuumActivity.CLEANING),
        ({"work_mode": 17, "pause_switch": False}, VacuumActivity.CLEANING),
        ({"work_mode": 18, "pause_switch": False}, VacuumActivity.CLEANING),
        ({"work_mode": 20, "pause_switch": False}, VacuumActivity.CLEANING),
        ({"work_mode": 3, "pause_switch": False}, VacuumActivity.DOCKED),
        ({"work_mode": 14, "pause_switch": False}, VacuumActivity.DOCKED),
        ({"work_mode": 19, "pause_switch": False}, VacuumActivity.DOCKED),
        ({"work_mode": 13, "pause_switch": False}, VacuumActivity.RETURNING),
        ({"work_mode": 10, "pause_switch": False}, VacuumActivity.PAUSED),
        ({"work_mode": 15, "pause_switch": False}, VacuumActivity.PAUSED),
        ({"work_mode": 11, "pause_switch": False}, VacuumActivity.ERROR),
        ({"work_mode": 12, "pause_switch": False}, VacuumActivity.IDLE),
        ({"work_mode": 16, "pause_switch": False}, VacuumActivity.IDLE),
        ({"work_mode": None, "pause_switch": False}, VacuumActivity.IDLE),
        ({"work_mode": 999, "pause_switch": False}, VacuumActivity.IDLE),
        ({"work_mode": 2, "pause_switch": True}, VacuumActivity.PAUSED),
    ]
    for overrides, expected in cases:
        coord.device_snapshot.return_value = _q11_snapshot(**overrides)
        assert vacuum.activity is expected


def test_vacuum_fan_speed() -> None:
    coord = _mock_coord(_q11_snapshot(wind_power=0))
    vacuum = NeakasaVacuum(coord, FAKE_DEVICE_INFO, "q11-001")
    assert vacuum.fan_speed == "Quiet"

    coord.device_snapshot.return_value = _q11_snapshot(wind_power=3)
    assert vacuum.fan_speed == "Super"

    coord.device_snapshot.return_value = _q11_snapshot(wind_power=99)
    assert vacuum.fan_speed is None


async def test_vacuum_commands(hass: HomeAssistant) -> None:
    coord = _mock_coord(_q11_snapshot(work_mode=0))
    vacuum = NeakasaVacuum(coord, FAKE_DEVICE_INFO, "q11-001")
    vacuum.hass = hass

    await vacuum.async_start()
    coord.invoke_service.assert_awaited_with("q11-001", "clean")

    coord.device_snapshot.return_value = _q11_snapshot(work_mode=10, pause_switch=True)
    await vacuum.async_start()
    coord.set_property.assert_awaited_with("q11-001", "pause_switch", 0)

    await vacuum.async_pause()
    coord.set_property.assert_awaited_with("q11-001", "pause_switch", 1)

    await vacuum.async_stop()
    coord.set_property.assert_awaited_with("q11-001", "pause_switch", 1)
    coord.invoke_service.assert_awaited_with("q11-001", "go_home")

    await vacuum.async_return_to_base()
    coord.invoke_service.assert_awaited_with("q11-001", "go_home")

    await vacuum.async_set_fan_speed("Strong")
    coord.set_property.assert_awaited_with("q11-001", "wind_power", 2)

    coord.set_property.reset_mock()
    await vacuum.async_set_fan_speed("InvalidSpeed")
    coord.set_property.assert_not_awaited()

    await vacuum.async_locate()
    coord.invoke_service.assert_awaited_with("q11-001", "locate")

    vacuum.entity_id = None
    await vacuum.async_update()
    vacuum.entity_id = "vacuum.sweeper"
    with patch.object(vacuum, "async_write_ha_state"):
        await vacuum.async_update()


def test_robot_cleaner_sensors_and_switches() -> None:
    snap = _q11_snapshot()
    coord = _mock_coord(snap)
    none_coord = _mock_coord(None)

    assert NeakasaCleanAreaSensor(coord, FAKE_DEVICE_INFO, "q11-001").native_value == 15
    assert (
        NeakasaCleanAreaSensor(none_coord, FAKE_DEVICE_INFO, "q11-001").native_value
        is None
    )

    assert NeakasaCleanTimeSensor(coord, FAKE_DEVICE_INFO, "q11-001").native_value == 20
    assert (
        NeakasaCleanTimeSensor(none_coord, FAKE_DEVICE_INFO, "q11-001").native_value
        is None
    )

    assert (
        NeakasaTotalCleanAreasSensor(coord, FAKE_DEVICE_INFO, "q11-001").native_value
        == 150
    )
    assert (
        NeakasaTotalCleanAreasSensor(
            none_coord, FAKE_DEVICE_INFO, "q11-001"
        ).native_value
        is None
    )

    assert (
        NeakasaTotalCleanTimesSensor(coord, FAKE_DEVICE_INFO, "q11-001").native_value
        == 400
    )
    assert (
        NeakasaTotalCleanTimesSensor(
            none_coord, FAKE_DEVICE_INFO, "q11-001"
        ).native_value
        is None
    )

    assert (
        NeakasaSweepingTimesSensor(coord, FAKE_DEVICE_INFO, "q11-001").native_value
        == 15
    )
    assert (
        NeakasaSweepingTimesSensor(none_coord, FAKE_DEVICE_INFO, "q11-001").native_value
        is None
    )

    filter_sensor = NeakasaFilterTimeSensor(coord, FAKE_DEVICE_INFO, "q11-001")
    assert filter_sensor.native_value == 140
    assert filter_sensor.extra_state_attributes == {"percentage": 94}
    filter_none = NeakasaFilterTimeSensor(none_coord, FAKE_DEVICE_INFO, "q11-001")
    assert filter_none.native_value is None
    assert filter_none.extra_state_attributes == {}

    main_brush = NeakasaMainBrushTimeSensor(coord, FAKE_DEVICE_INFO, "q11-001")
    assert main_brush.native_value == 280
    assert main_brush.extra_state_attributes == {"percentage": 94}
    main_none = NeakasaMainBrushTimeSensor(none_coord, FAKE_DEVICE_INFO, "q11-001")
    assert main_none.native_value is None
    assert main_none.extra_state_attributes == {}

    side_brush = NeakasaSideBrushTimeSensor(coord, FAKE_DEVICE_INFO, "q11-001")
    assert side_brush.native_value == 190
    assert side_brush.extra_state_attributes == {"percentage": 95}
    side_none = NeakasaSideBrushTimeSensor(none_coord, FAKE_DEVICE_INFO, "q11-001")
    assert side_none.native_value is None
    assert side_none.extra_state_attributes == {}

    assert (
        NeakasaMacAddressSensor(coord, FAKE_DEVICE_INFO, "q11-001").native_value
        == "AA:BB:CC:DD:EE:FF"
    )
    assert (
        NeakasaMacAddressSensor(none_coord, FAKE_DEVICE_INFO, "q11-001").native_value
        is None
    )

    assert (
        NeakasaNicknameSensor(coord, FAKE_DEVICE_INFO, "q11-001").native_value
        == "Sweeper"
    )
    assert (
        NeakasaNicknameSensor(none_coord, FAKE_DEVICE_INFO, "q11-001").native_value
        is None
    )

    assert (
        NeakasaModelSensor(coord, FAKE_DEVICE_INFO, "q11-001").native_value
        == "Neabot - Q11"
    )
    assert (
        NeakasaModelSensor(none_coord, FAKE_DEVICE_INFO, "q11-001").native_value is None
    )

    led = NeakasaLedSwitch(coord, FAKE_DEVICE_INFO, "q11-001")
    assert led.is_on is True
    assert led.state == STATE_ON
    assert NeakasaLedSwitch(none_coord, FAKE_DEVICE_INFO, "q11-001").is_on is False

    quiet = NeakasaQuietModeSwitch(coord, FAKE_DEVICE_INFO, "q11-001")
    assert quiet.is_on is False
    assert quiet.state == STATE_OFF
    assert (
        NeakasaQuietModeSwitch(none_coord, FAKE_DEVICE_INFO, "q11-001").is_on is False
    )


async def test_robot_cleaner_switch_actions(hass: HomeAssistant) -> None:
    coord = _mock_coord(_q11_snapshot())
    led = NeakasaLedSwitch(coord, FAKE_DEVICE_INFO, "q11-001")
    led.hass = hass
    await led.async_turn_on()
    coord.set_property.assert_awaited_with("q11-001", "led_switch", 1)
    await led.async_turn_off()
    coord.set_property.assert_awaited_with("q11-001", "led_switch", 0)

    quiet = NeakasaQuietModeSwitch(coord, FAKE_DEVICE_INFO, "q11-001")
    quiet.hass = hass
    await quiet.async_turn_on()
    coord.set_property.assert_awaited_with("q11-001", "quiet_mode", 1)
    await quiet.async_turn_off()
    coord.set_property.assert_awaited_with("q11-001", "quiet_mode", 0)


async def test_platform_routing_for_robot_cleaner(hass: HomeAssistant) -> None:
    snap = _q11_snapshot()
    coord = MagicMock()
    coord.data = {"q11-001": snap}
    coord.async_add_listener = MagicMock(return_value=lambda: None)

    entry = MagicMock()
    entry.entry_id = "entry-q11"
    entry.runtime_data.coordinator = coord
    entry.async_on_unload = MagicMock()

    added_sensors: list = []
    added_switches: list = []
    added_vacuums: list = []
    added_binary: list = []
    added_buttons: list = []
    added_numbers: list = []
    added_selects: list = []
    added_texts: list = []

    await sensor_setup_entry(hass, entry, added_sensors.extend)
    await switch_setup_entry(hass, entry, added_switches.extend)
    await vacuum_setup_entry(hass, entry, added_vacuums.extend)
    await binary_sensor_setup_entry(hass, entry, added_binary.extend)
    await button_setup_entry(hass, entry, added_buttons.extend)
    await number_setup_entry(hass, entry, added_numbers.extend)
    await select_setup_entry(hass, entry, added_selects.extend)
    await text_setup_entry(hass, entry, added_texts.extend)

    # 1 account sensor (cloud_session_status) + 1 label + 16 vacuum sensors
    assert len(added_sensors) == 18
    assert len(added_switches) == 2
    assert len(added_vacuums) == 1
    assert isinstance(added_vacuums[0], NeakasaVacuum)
    assert added_binary == []
    assert len(added_buttons) == 2
    assert len(added_numbers) == 1
    assert len(added_selects) == 2
    assert added_texts == []


async def test_coordinator_robot_cleaner_lifecycle(
    hass: HomeAssistant,
    mock_config_entry: MagicMock,
) -> None:
    client = MagicMock()
    client.get_devices = AsyncMock(
        return_value=[
            {
                "iotId": "q11-001",
                "deviceName": "Q11SERIAL001",
                "categoryKey": "RobotCleaner",
                "productKey": "a1q11pk",
                "nickName": "Sweeper",
                "productName": "Neabot - Q11",
            }
        ]
    )
    client.get_device_properties = AsyncMock(return_value=FAKE_Q11_PROPERTIES)
    client.get_records = AsyncMock()
    client.get_feeder_records = AsyncMock()
    client.clean_now = AsyncMock()
    client.go_home = AsyncMock()
    client.find_me = AsyncMock()

    with patch(
        "custom_components.neakasa.coordinator.get_shared_api",
        AsyncMock(return_value=client),
    ):
        coordinator = NeakasaCoordinator(hass, mock_config_entry)
        payload = await coordinator.async_update_data()
        coordinator.data = payload

        assert "q11-001" in payload
        snap = payload["q11-001"]
        assert snap.category_key == "RobotCleaner"
        assert snap.model_name == "Neabot - Q11"
        client.get_records.assert_not_awaited()
        client.get_feeder_records.assert_not_awaited()

        await coordinator.invoke_service("q11-001", "clean")
        client.clean_now.assert_awaited_once_with("q11-001")

        await coordinator.invoke_service("q11-001", "go_home")
        client.go_home.assert_awaited_once_with("q11-001")

        await coordinator.invoke_service("q11-001", "locate")
        client.find_me.assert_awaited_once_with("q11-001")

        schema = await coordinator.async_get_device_schema()
        assert len(schema["devices"]) == 1
        entry = next(iter(schema["devices"].values()))
        assert entry["category_key"] == "RobotCleaner"
        assert entry["missing_expected_keys"] == []


async def test_api_go_home_and_find_me() -> None:
    session = MagicMock()
    api = NeakasaAPI(session)
    api.connected = True

    api.set_device_properties = AsyncMock()  # type: ignore[method-assign]
    api._invoke_service = AsyncMock()  # type: ignore[method-assign]

    await api.go_home("q11-001")
    api.set_device_properties.assert_awaited_with(
        "q11-001", {"WorkMode": 13, "AppState": 1}
    )

    api.set_device_properties = AsyncMock(  # type: ignore[method-assign]
        side_effect=APIConnectionError("unsupported property")
    )
    await api.go_home("q11-001")
    api._invoke_service.assert_awaited_with("q11-001", "chargeNow", {"bStartCharge": 1})

    api._invoke_service = AsyncMock(  # type: ignore[method-assign]
        side_effect=APIConnectionError("unsupported service")
    )
    with pytest.raises(APIConnectionError, match="Return to Charging Base"):
        await api.go_home("q11-001")

    api.set_device_properties = AsyncMock()  # type: ignore[method-assign]
    await api.find_me("q11-001")
    api.set_device_properties.assert_awaited_with("q11-001", {"FindRobot": 8})

    api.set_device_properties = AsyncMock(  # type: ignore[method-assign]
        side_effect=APIConnectionError("unsupported property")
    )
    api._invoke_service = AsyncMock()  # type: ignore[method-assign]
    await api.find_me("q11-001")
    api._invoke_service.assert_awaited_with("q11-001", "findMe", {})

    api._invoke_service = AsyncMock(  # type: ignore[method-assign]
        side_effect=APIConnectionError("unsupported service")
    )
    with pytest.raises(APIConnectionError, match="Locate"):
        await api.find_me("q11-001")


async def test_api_client_translates_vacuum_errors() -> None:
    raw = MagicMock()
    raw.go_home = AsyncMock(side_effect=APIConnectionError("request auth error"))
    raw.find_me = AsyncMock(side_effect=APIConnectionError("network down"))
    client = NeakasaApiClient(raw)

    with pytest.raises(NeakasaApiClientSessionExpiredError):
        await client.go_home("q11-001")

    with pytest.raises(NeakasaApiClientCommunicationError):
        await client.find_me("q11-001")


def test_consumable_life_percent_sensors() -> None:
    from custom_components.neakasa.sensor.filter_life_percent import (
        NeakasaFilterLifePercentSensor,
    )
    from custom_components.neakasa.sensor.main_brush_life_percent import (
        NeakasaMainBrushLifePercentSensor,
    )
    from custom_components.neakasa.sensor.side_brush_life_percent import (
        NeakasaSideBrushLifePercentSensor,
    )

    coord = _mock_coord(
        _q11_snapshot(
            filter_used_minutes=300,
            main_brush_used_minutes=300,
            side_brush_used_minutes=300,
        )
    )
    flt = NeakasaFilterLifePercentSensor(coord, FAKE_DEVICE_INFO, "q11-001")
    main_b = NeakasaMainBrushLifePercentSensor(coord, FAKE_DEVICE_INFO, "q11-001")
    side_b = NeakasaSideBrushLifePercentSensor(coord, FAKE_DEVICE_INFO, "q11-001")

    assert flt.native_value == 97
    assert main_b.native_value == 99
    assert side_b.native_value == 98

    coord.device_snapshot.return_value = None
    assert flt.native_value is None
    assert main_b.native_value is None
    assert side_b.native_value is None


async def test_dust_and_water_entities() -> None:
    from custom_components.neakasa.button.collect_dust import NeakasaCollectDustButton
    from custom_components.neakasa.select.dust_frequency import (
        NeakasaDustFrequencySelect,
    )
    from custom_components.neakasa.select.water_level import NeakasaWaterLevelSelect

    coord = _mock_coord(_q11_snapshot(water_level=2, dust_freq=0))
    btn = NeakasaCollectDustButton(coord, FAKE_DEVICE_INFO, "q11-001")
    water = NeakasaWaterLevelSelect(coord, FAKE_DEVICE_INFO, "q11-001")
    dust = NeakasaDustFrequencySelect(coord, FAKE_DEVICE_INFO, "q11-001")

    await btn.async_press()
    coord.invoke_service.assert_awaited_with("q11-001", "collect_dust")

    assert water.current_option == "medium"
    await water.async_select_option("high")
    coord.set_property.assert_awaited_with("q11-001", "water_level", 3)

    assert dust.current_option == "never"
    await dust.async_select_option("every_clean")
    coord.set_property.assert_awaited_with("q11-001", "dust_freq", 1)

    from custom_components.neakasa.number.vacuum_volume import NeakasaVacuumVolumeNumber

    coord.device_snapshot.return_value = _q11_snapshot(volume=65)
    vol = NeakasaVacuumVolumeNumber(coord, FAKE_DEVICE_INFO, "q11-001")
    assert vol.native_value == 65.0
    await vol.async_set_native_value(80.0)
    coord.set_property.assert_awaited_with("q11-001", "volume", 80)


async def test_collect_dust_wire_path_and_edge_cases() -> None:
    from custom_components.neakasa.api import APIConnectionError, NeakasaAPI
    from custom_components.neakasa.number.vacuum_volume import NeakasaVacuumVolumeNumber
    from custom_components.neakasa.select.dust_frequency import (
        NeakasaDustFrequencySelect,
    )
    from custom_components.neakasa.select.water_level import NeakasaWaterLevelSelect

    # 1. NeakasaAPI.collect_dust -> _invoke_service(iot_id, "StartDustCenter", {})
    api = NeakasaAPI(MagicMock())
    api._invoke_service = AsyncMock()  # type: ignore[method-assign]
    await api.collect_dust("q11-001")
    api._invoke_service.assert_awaited_once_with("q11-001", "StartDustCenter", {})

    # 2. NeakasaApiClient.collect_dust translates errors
    raw = MagicMock()
    raw.collect_dust = AsyncMock(side_effect=APIConnectionError("network down"))
    client = NeakasaApiClient(raw)
    with pytest.raises(NeakasaApiClientCommunicationError):
        await client.collect_dust("q11-001")

    # 3. Coordinator dispatch & property mappings
    assert (
        NeakasaCoordinator._SERVICE_DISPATCH["RobotCleaner"]["collect_dust"]
        == "StartDustCenter"
    )
    assert NeakasaCoordinator._SNAP_TO_WIRE["water_level"] == "Water"
    assert NeakasaCoordinator._SNAP_TO_WIRE["dust_freq"] == "DustFreq"
    assert NeakasaCoordinator._SNAP_TO_WIRE["volume"] == "Vol"

    # 4. Invalid select options, missing snapshots, and volume bounds
    coord = _mock_coord(None)
    water = NeakasaWaterLevelSelect(coord, FAKE_DEVICE_INFO, "q11-001")
    dust = NeakasaDustFrequencySelect(coord, FAKE_DEVICE_INFO, "q11-001")
    vol = NeakasaVacuumVolumeNumber(coord, FAKE_DEVICE_INFO, "q11-001")

    assert water.current_option is None
    assert dust.current_option is None
    assert vol.native_value is None

    with pytest.raises(ValueError, match="Invalid water level"):
        await water.async_select_option("invalid")

    with pytest.raises(ValueError, match="Invalid dust frequency"):
        await dust.async_select_option("invalid")

    with pytest.raises(ValueError, match="Invalid volume"):
        await vol.async_set_native_value(101.0)

    with pytest.raises(ValueError, match="Invalid volume"):
        await vol.async_set_native_value(-1.0)

    with pytest.raises(ValueError, match="Invalid volume"):
        await vol.async_set_native_value(50.5)
