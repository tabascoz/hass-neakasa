# Neabot Q11 — robot vacuum wire protocol

Captured from live Neabot Q11 observations in Home Assistant and cross-checked
against the product's displayed readings (`2026-12-18`).

Findings here are written as **observed operation**: what the machine and the
integration report during normal use.

| Tag | Meaning |
|---|---|
| `[this unit]` | Observed live on a Neabot Q11 (`2026-12-18`) and cross-checked against the device's displayed readings |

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
| `BatteryState` `[this unit]` | int / float | Battery percentage (observed `85%` docked) |
| `CleanAreas` `[this unit]` | int | Current/last clean area (observed `0 m²`) |
| `CleanRunTime` `[this unit]` | int | Current/last clean duration in **seconds** (converted to minutes in snapshot; observed `15s` → `0 min`) |
| `TotalCleanAreas` `[this unit]` | int | Lifetime clean area (observed `276 m²`) |
| `TotalCleanTimes` `[this unit]` | int | Lifetime clean duration in **seconds** (converted to minutes in snapshot; observed `264 min`) |
| `RunTimes` `[this unit]` | int | Lifetime clean count (used by the Sweeping times sensor; observed `23`) |
| `FilterTime` `[this unit]` | int | Filter usage in **minutes** against a `9000`-minute (`150 h`) budget (observed `145 h` remaining) |
| `MainBrushTime` `[this unit]` | int | Main brush usage in **minutes** against an `18000`-minute (`300 h`) budget (observed `295 h` remaining) |
| `SideBrushTime` `[this unit]` | int | Side brush usage in **minutes** against a `12000`-minute (`200 h`) budget (observed `195 h` remaining) |
| `WiFI_RSSI` `[this unit]` | int | Top-level property key with exact capitalization `WiFI_RSSI` (observed `-98 dB` in HA, `-100` on device) |
| `WorkMode` `[this unit]` | int enum | Operating state: `0` StandBy, `2` Cleaning, `3` Charging, `10` Pausing, `11` Faulting, `12` Dormant, `13` BackCharging, `14` FullCharge, `15` BackChargePause, `16` ShutDown, `17` RemoteControlling, `18` SelfCleaning, `19` Drying, `20` DustCollecting |

### Controls (writable / services)

| Key / Service | Payload | Notes |
|---|---|---|
| `WindPower` `[this unit]` | int (`0..3`) | Fan speed index (`Quiet`, `Standard`, `Strong`, `Super`) — all 4 modes verified working on live Q11 |
| `Water` `[this unit]` | int (`0..3`) | Mopping water level (`0` Off, `1` Low, `2` Medium, `3` High) |
| `DustFreq` `[this unit]` | int (`0..3`) | Dust collection frequency (`0` Never, `1` Every clean, `2` Every 2 cleans, `3` Every 3 cleans) |
| `StartDustCenter` `[this unit]` | `{}` | Service `/thing/service/invoke` to trigger dust collection on the charging station |
| `Vol` `[this unit]` | int (`0..100`) | Voice prompt volume percentage |
| `PauseSwitch` `[this unit]` | int (`0`/`1`) | Pause / resume toggle |
| `LedSwitch` `[this unit]` | int (`0`/`1`) | LED indicator switch |
| `Quiet` `[this unit]` | int (`0`/`1`) | Quiet / DND mode |
| `WorkMode`, `AppState` `[this unit]` | `{"WorkMode": 13, "AppState": 1}` | Primary return-home write; verified docking on live Q11 (`2026-12-18`). Falls back to `/thing/service/invoke` (`chargeNow`, `goHome`, `startCharge` with `{"bStartCharge": 1}`) |
| `FindRobot` `[this unit]` | `{"FindRobot": 8}` | Primary locate write; verified chiming on live Q11 (`2026-12-18`). Falls back to `findMe` / `locate` service or property |
