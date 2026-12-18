# Neabot Q11 — robot vacuum wire protocol

Captured from the Neakasa Android app (`Neakasa_2.3.6.apk`, 2026-12-18),
live Q11 observations in Home Assistant, and the Neakasa app UI.

Every key and command below is tagged by provenance:

| Tag | Meaning |
|---|---|
| `[this unit]` | Observed live on a Neabot Q11 (`2026-12-18`) and cross-checked against the Neakasa app |
| `[apk]` | Verified directly in `Neakasa_2.3.6.apk` (`IotProperty.java`, `ConsumeMaterialActivity.java`, `RemoteCmd.java`) on 2026-12-18 |

## Identity

| Field | Value |
|---|---|
| `categoryKey` | `RobotCleaner` |
| `netType` | `NET_WIFI` |
| `deviceName` (wire) | Machine serial |
| `nickName` | User-facing device label |

## Property set (`/thing/properties/get`)

Every property is wrapped as `{"time": <ms>, "value": …}`.

### Read-only / status

| Key | Shape | Notes |
|---|---|---|
| `BatteryState` `[this unit]` `[apk]` | int / float | Battery percentage (observed `85%` docked) |
| `CleanAreas` `[this unit]` `[apk]` | int | Current/last clean area (observed `0 m²`) |
| `CleanRunTime` `[this unit]` `[apk]` | int | Current/last clean duration in **seconds** (converted to minutes in snapshot; observed `15s` → `0 min`) |
| `TotalCleanAreas` `[this unit]` `[apk]` | int | Lifetime clean area (observed `276 m²`) |
| `TotalCleanTimes` `[this unit]` `[apk]` | int | Lifetime clean count (observed `23`) |
| `FilterTime` `[this unit]` `[apk]` | int | Filter usage in **minutes**. `ConsumeMaterialActivity.java` computes remaining hours as `(9000 - FilterTime) / 60` (`VACUUM_FILTER_LIFE_MINUTES = 9000`; observed `145 h` remaining in both HA and app) |
| `MainBrushTime` `[this unit]` `[apk]` | int | Main brush usage in **minutes**. `ConsumeMaterialActivity.java` computes remaining hours as `(18000 - MainBrushTime) / 60` (`VACUUM_MAIN_BRUSH_LIFE_MINUTES = 18000`; observed `295 h` remaining in both HA and app) |
| `SideBrushTime` `[this unit]` `[apk]` | int | Side brush usage in **minutes**. `ConsumeMaterialActivity.java` computes remaining hours as `(12000 - SideBrushTime) / 60` (`VACUUM_SIDE_BRUSH_LIFE_MINUTES = 12000`; observed `195 h` remaining in both HA and app) |
| `WiFI_RSSI` `[this unit]` `[apk]` | int | Top-level property key with exact capitalization `WiFI_RSSI` in `IotProperty.java` (observed `-98 dB` in HA, `-100` in app) |
| `WorkMode` `[this unit]` `[apk]` | int enum | `WorkState.java` enum: `0` StandBy, `2` Cleaning, `3` Charging, `10` Pausing, `11` Faulting, `12` Dormant, `13` BackCharging, `14` FullCharge, `15` BackChargePause, `16` ShutDown, `17` RemoteControlling, `18` SelfCleaning, `19` Drying, `20` DustCollecting |

### Controls (writable / services)

| Key / Service | Payload | Notes |
|---|---|---|
| `WindPower` `[this unit]` `[apk]` | int (`0..3`) | Fan speed index (`Quiet`, `Standard`, `Strong`, `Super`) — all 4 modes verified working on live Q11 |
| `PauseSwitch` `[apk]` | int (`0`/`1`) | Pause / resume toggle |
| `LedSwitch` `[apk]` | int (`0`/`1`) | LED indicator switch |
| `Quiet` `[apk]` | int (`0`/`1`) | Quiet / DND mode |
| `WorkMode`, `AppState` `[this unit]` | `{"WorkMode": 13, "AppState": 1}` | Primary return-home write; verified docking on live Q11 (`2026-12-18`). Falls back to `/thing/service/invoke` (`chargeNow`, `goHome`, `startCharge` with `{"bStartCharge": 1}`) |
| `FindRobot` `[this unit]` | `{"FindRobot": 8}` | Primary locate write; verified chiming on live Q11 (`2026-12-18`). Falls back to `findMe` / `locate` service or property |
