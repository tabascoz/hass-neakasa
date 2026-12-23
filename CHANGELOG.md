# Changelog

This integration is released by hand: the tag `v<version>` **is** the release, the tag message is
the record of what shipped, and GitHub publishes the same text as the release notes. Version
numbers are the `manifest.json` version. `release-please-config.json` names this file
(`"changelog-path": "CHANGELOG.md"`) but no release-please workflow runs here, so this file is
the written record of the line — entries must keep matching the tags, newest first.

No `v1.2` was ever cut; the line goes `v1.1` → `v1.3.0`.

## [1.6.0-beta2](https://github.com/tabascoz/hass-neakasa/compare/v1.6.0-beta1...v1.6.0-beta2) (2026-12-23)

### v1.6.0-beta2 - Q11 gains dust collection, water level, dust frequency and voice volume, thanks to @jgmGit

* **Robot Vacuum (Neabot Q11):**
  * A `Collect dust now` button empties the dock's dust centre on demand.
  * A `Water level` selector sets mopping to `Off`, `Low`, `Medium` or `High`.
  * A `Dust collection frequency` selector picks auto-empty at `Never`, `Every clean`, `Every 2 cleans` or `Every 3 cleans`.
  * A `Volume` slider sets the voice prompt level from 0 to 100 percent.
  * The new controls are published for the robot only, and each rejects a value outside what the machine states rather than writing it silently.

## [1.6.0-beta1](https://github.com/tabascoz/hass-neakasa/compare/v1.5.3...v1.6.0-beta1) (2026-12-20)

### v1.6.0-beta1 - new device added: Neabot Q11 robot vacuum joins the home, brighter adoption thanks to @jgmgit

* **Robot Vacuum (Neabot Q11):**
  * A Neabot Q11 on the account appears as a vacuum entity beside the litter boxes and feeders.
  * Start, pause, stop and return-to-base work from the card, and stop parks the machine on its dock.
  * The fan speed picks between `Quiet`, `Standard`, `Strong` and `Super`, and locate makes the machine chime.
  * Status sensors state the current and lifetime clean area, clean time and cycle count, beside battery and Wi-Fi signal.
  * Filter, main brush and side brush each report remaining life in hours and as a percentage of their budget.
  * LED light and quiet mode arrive as switches, MAC address, nickname and model as diagnostic identities.
  * Litter boxes and feeders keep exactly their own controls — a device never receives another category's entities.

* **Feeder Fault Reporting:**
  * A new `Error` sensor names the fault the feeder says it is holding — the app's "Food Jam" arrives as `food_jam` — beside the moment the machine stated it.
  * A new `Problem` binary sensor reduces the same answer to on/off, so an automation can watch for any fault without parsing names.
  * Both read the state report the integration already polls, so neither costs an extra cloud call.
  * Faults are published for the feeder only; the litter box keeps a different list of codes, so nothing is shown there rather than guessed at.

## [1.5.3](https://github.com/tabascoz/hass-neakasa/compare/v1.5.2...v1.5.3) (2026-11-24)

* **Cloud Resilience:**
  * Every cloud call carries a timeout, so a stalled request can no longer hold a scan open.
  * A failed update is retried on the next scheduled scan instead of retrying inside the update until the call stack gives out.
  * An update that retrieved nothing from the devices it knows reports as failed rather than as a successful empty update.

* **Privacy:**
  * A diagnostics download labels each device with the same masked identifier the journal prints, so sharing the file no longer hands over the cloud device id.
  * Cloud failures written to the journal or to a diagnostics download no longer carry the account address or a device name taken from the provider's reply.
  * The unedited provider text is still what the sign-in check reads, so a session that really has expired still asks for new credentials.
  * The product catalogue block is gone from diagnostics; it never returned a row for a feeder and cost a cloud call.

* **Device Naming:**
  * Devices appear under the nickname given to them in the Neakasa app instead of their hardware serial.
  * Existing entity IDs keep their serial prefix, and the wire name used for records and statistics is unchanged.
  * Each device in a diagnostics download says which field named it — the app nickname, the wire name, or the serial fallback — as a field name and a length only.

* **Settings:**
  * The history-window number is gone from the settings form; nothing ever read it, because the record window the integration asks the cloud for is fixed at seven days.
  * Option keys the settings form does not offer are pruned from installed entries at startup, and the config entry version moves to 4.
  * The settings form now names both remaining controls and says what each one does, in every language the integration publishes.
  * The temporary device-write harness that let any command and arguments be typed into the options form is removed.

* **Feeder Controls:**
  * The desiccant reset, the bowl-scale re-zero and the food-scale calibration are confirmed on a real feeder, so a press now does what the button says.
  * Marking the water tank or the food bin clean stores the stamp on the machine, which states it back on later scans.

## [1.5.3-beta3](https://github.com/tabascoz/hass-neakasa/compare/v1.5.3-beta2...v1.5.3-beta3) (2026-11-24)

* **Settings:**
  * The history-window number is gone from the settings form — nothing ever read it, because the record window the integration asks the cloud for is fixed at seven days.
  * The config entry version moves to 4, so an installed entry loses that stale key at startup; the update interval and the feeder-default switch keep their values.

* **Translations:**
  * The settings form now names both controls and says what each one does, in every language the integration publishes.

* **Logging:**
  * Cloud failures written to the journal or to a diagnostics download no longer carry the account address or a device name from the provider's reply.
  * The unedited text is still what the sign-in check reads, so a session that really has expired still asks for new credentials.

## [1.5.3-beta2](https://github.com/tabascoz/hass-neakasa/compare/v1.5.3-beta1...v1.5.3-beta2) (2026-11-23)

* **Device Naming:**
  * Devices now appear under the nickname given to them in the Neakasa app instead of their hardware serial.
  * The wire `deviceName` is unchanged, so record and statistics calls and the device serial sensor still use the serial.
  * Existing entity IDs keep their serial prefix; only the displayed device name changes.

* **Configuration:**
  * Option keys no longer offered by the settings form are pruned from installed entries during startup.
  * The valid option keys are defined once and shared by the settings form and the migration.
  * The config entry version moves to 3.

* **Logging:**
  * Entity ID redaction accounts for a device named by its app label as well as by its serial.

* **Diagnostics:**
  * Each device entry now says which field named it: the app nickname, the wire name, or the serial fallback.
  * That is the field's name and the length of the nickname only — no nickname, serial or account value is written to the file.
  * The name Home Assistant shows and the source in the download come from one resolution path, so they cannot drift apart.

* **Protocol Documentation:**
  * The split between the app nickname and the wire serial is recorded, including the entity ID limitation.

## [1.5.3-beta1](https://github.com/tabascoz/hass-neakasa/compare/v1.5.2...v1.5.3-beta1) (2026-11-23)

* **Cloud Resilience:**
  * Every cloud call now carries a client timeout so a stalled request cannot hold the scan open.
  * An update that retrieved nothing is reported as failed rather than silently succeeding.
  * A failed update is retried on the next scheduled scan instead of exhausting its recovery budget in one pass.

* **Diagnostics:**
  * Device entries in the diagnostics download are labelled with the same masked identifier the journal uses.
  * The product catalogue block is removed — it never returned a row for a feeder and added an unnecessary cloud call.

* **Protocol Documentation:**
  * The desiccant reset, bowl-scale re-zero, food-scale calibration, and both clean-stamp buttons were pressed on the unit and their answers recorded.
  * The machine's clock source was traced to the stored timezone rather than a DST flag or a wrong epoch.
  * The meal-sound enum and the filing gap after a feeding press are documented.
  * Evidence tags now state what each tag covers and when it was measured.

* **Housekeeping:**
  * The temporary device-write harness in the options flow is removed.
  * Commit bodies are written as prose paragraphs rather than labelled sections.

## [1.5.2](https://github.com/tabascoz/hass-neakasa/compare/v1.5.1...v1.5.2) (2026-10-30)

* **Food Served Today Tracking:**
  * Fixed an issue where "Food Served Today" displayed as `Unknown` on feeder devices (previously querying litter box API endpoints).
  * Now calculates and groups daily served meals based on Home Assistant's local day boundary instead of UTC.
  * Shows total food served by default, with optional split sensors for solid and liquid food disabled by default.
  * Added last-updated timestamps and meal-breakdown metadata to the total entity state.
  * Implemented 1-hour caching for meal record requests to minimize API calls; instant updates remain available via the **Refresh data** button.

* **Log Cleanups & Privacy:**
  * Replaced full hardware serial numbers in debug logs with masked device hash identifiers to align with existing logging standards.
  * Reduces log noise while preserving device traceability without affecting Entity IDs, Unique IDs, or registry structures.

## [1.5.1](https://github.com/tabascoz/hass-neakasa/compare/v1.5.0...v1.5.1) (2026-10-29)

### Fixes

* **The integration sets up again on Home Assistant 2026.11** — one label that marks the
  settings and diagnostics controls is no longer where it was read from, so the entry failed
  and the devices showed with none of their controls (seen on the unit on 2026-10-29). It is
  now taken from where Home Assistant defines it; controls, names, ids and reports are
  unchanged, no cloud call is added, and older versions keep working.

## [1.5.0](https://github.com/tabascoz/hass-neakasa/compare/v1.4.2...v1.5.0) (2026-10-27)

### Features

* **Riko (wet meal feeder) is supported by default** — the whole `v1.5.0-beta1` … `v1.5.0-beta6`
  line, every part of it proved against a real machine, is carried into the first stable release
  of that line, so HACS hands Riko to users without opting in.
* **The bowl reports what it holds** — `0 g` is never presented as an empty bowl (`v1.5.0-beta6`),
  and the published value is the bowl's contents rather than the scale's raw reading.
* **Cloud session status** sensor says whether Home Assistant still holds the account session;
  a refused call cannot tell the mobile app holding the session from the session ageing out,
  so the sensor reports only what can be proved.

## [1.4.2](https://github.com/tabascoz/hass-neakasa/compare/v1.4.1...v1.4.2) (2026-10-21)

### Fixes

* **Configure / options flow opens again (#10)** — `OptionsFlow.config_entry` is read-only, so the
  flow no longer assigns it; `scan_interval` (10–300 s) and `stats_lookback_days` (1–30 d) change
  and the entry reloads with them.
* **Clean / Level buttons work again** — a blank `identityId` from the Aliyun gateway means the
  `iotToken` aged out; the request now refreshes the token and retries once, wire format unchanged.
* **Cat weight reports unknown** instead of a stale value when there is no recent record (#8).
* **French translation** (`fr.json`) added and made valid (#7, #9); journal output redacts the
  account email and device ids.
* CI pinned to Python 3.14 with `uv.lock` committed; the coverage gate moved 100% → 90% while a
  separate test run reached 100% and was enforced.

## [1.4.1](https://github.com/tabascoz/hass-neakasa/compare/v1.4.0...v1.4.1) (2026-09-12)

### Fixes

* **WiFi RSSI reported 0 dBm** — the v1.4.0 uplift renamed the wire key `WiFi_RSSI` → `WiFiRSSI`,
  which the cloud never returns. Reverted in `coordinator.py` and the test fixtures. Affected v1.4.0
  only.

## [1.4.0](https://github.com/tabascoz/hass-neakasa/compare/v1.3.1...v1.4.0) (2026-09-12)

The stable release of the modernization line. The line was cut in steps, each step tagged
`v1.4.0-betaN`; the tag messages name the wave numbers, and that is the authoritative record of
the order.

### Features

* **Modernization: the Aliyun SDKs are gone** — `alibabacloud_iot_api_gateway` and
  `alibabacloud_tea_util`, plus the 296-line vendored `client.py`, replaced by an async-native
  `iot_gateway.py` client (plain `aiohttp`, manual HMAC-SHA256 signing).
* **Typed exception hierarchy** — `NeakasaApiClientAuthenticationError`,
  `NeakasaApiClientSessionExpiredError`, `NeakasaApiClientCommunicationError` and
  `NeakasaApiClientDeviceBusyError`, one file each under `exceptions/`.
* **Multi-device, one entry per account** — `NeakasaPayload` (`dict[iot_id, snapshot]`) fetched
  concurrently replaces the single-device `NeakasaAPIData`; config flow is single-step; options
  flow offers `scan_interval` and `stats_lookback_days`; entities are discovered dynamically.
* **One class per entity, platform packages** — `sensor/`, `switch/`, `button/`,
  `binary_sensor/`, `number/`, `select/`, `text/` per `CODE_STYLE.md`.
* **Reauth and reconfigure flows**, exponential backoff on transient communication errors.
* **`entry.runtime_data`** replaces `hass.data`; `data/` package for the typed shapes;
  `diagnostics.py` and `quality_scale.yaml` for the HA code-quality checklist.
* **Test suite and quality gates** — ruff format/check and mypy in `pre-commit` and CI, pytest on
  every push, statement coverage of `custom_components/neakasa` enforced.
* **Fixes carried in this line** — `self.config_entry` was `None` at runtime (`DataUpdateCoordinator`
  now gets `config_entry=`), the WiFi wire key, the `value_cacher` typo, the auto-clean switch crash,
  and silent session-expiry recovery inside the same poll cycle.

### Inspiration and related projects

* **The shape of this line was modelled on
  [roquerodrigo/ha-neakasa-litterbox](https://github.com/roquerodrigo/ha-neakasa-litterbox)** — an
  independent Neakasa M1 integration maintained by [@roquerodrigo](https://github.com/roquerodrigo)
  and built on its companion [neakasa-litterbox-sdk](https://pypi.org/project/neakasa-litterbox-sdk/).
  That project had already settled on the structure this integration was heading for — one entry per
  account with devices discovered at runtime, one class per entity inside platform packages, a
  `data/` package, `entry.runtime_data`, reauth/reconfigure flows and an `exceptions/` package of
  one-file-per-error — and its tree is where the wave order came from. The file names that reading
  produced are still shared between the two trees (`exceptions/api_client_*.py`, `data/config.py`,
  `data/json_types.py`, `data/runtime.py`, `sensor/sand_percent.py`, `switch/auto_clean.py`, …).
* **Nothing was copied.** No file, class, string or commit of theirs is in this integration; the two
  repositories share no git history; that project drives a published SDK and an MQTT push stream while
  this one keeps its own `aiohttp` gateway client; `manifest.json` declares `"requirements": []`, so
  nothing of theirs is installed, imported or needed at runtime. The reference is one-way and is a
  credit for design inspiration, not a dependency. See
  [Credits and Related Projects](./README.md#credits-and-related-projects) in the README.

### The steps that cut this line

| wave | what it moved | shipped in |
|---|---|---|
| wave 0 | project tooling, `exceptions/` package, `quality_scale.yaml` | `v1.4.0-beta1` |
| wave 1 | `data/` package, `entry.runtime_data`, `diagnostics.py` | `v1.4.0-beta2` |
| wave 2 | `NeakasaApiClient` facade, typed error hierarchy | `v1.4.0-beta2` |
| wave 3 | multi-device coordinator, single-step config flow, options flow | `v1.4.0-beta3` |
| wave 4 | one class per entity, platform packages | `v1.4.0-beta4` |
| wave 5 | reauth flow, reconfigure flow, exponential backoff | `v1.4.0-beta4` |
| final step | async-native IoT gateway, zero Aliyun SDK dependencies | `v1.4.0-beta5` |

Waves 0, 3, 4 and 5 carry the `waveN` scope in their commit subject; waves 1 and 2 do not, which is
why the tag notes on `v1.4.0-beta1` … `v1.4.0-beta5` are the record of the order. None of this work
went through a pull request: it was pushed straight to `main`.

## [1.4.0-beta7](https://github.com/tabascoz/hass-neakasa/compare/v1.4.0-beta6...v1.4.0-beta7) (2026-09-04)

* Diagnostic logging for IoT cloud errors.

## [1.4.0-beta6](https://github.com/tabascoz/hass-neakasa/compare/v1.4.0-beta5...v1.4.0-beta6) (2026-08-27)

* Missing `x-ca-signature-headers` fixed; error logging improved.

## [1.4.0-beta5](https://github.com/tabascoz/hass-neakasa/compare/v1.4.0-beta4...v1.4.0-beta5) (2026-08-27)

* Zero Aliyun SDK dependencies; async-native IoT gateway client; zero ruff errors.

## [1.4.0-beta4](https://github.com/tabascoz/hass-neakasa/compare/v1.4.0-beta3...v1.4.0-beta4) (2026-08-27)

* Waves 4 and 5 — one class per entity and platform packages; reauth, reconfigure and exponential
  backoff; zero ruff errors, `DTZ006` fix.

## [1.4.0-beta3](https://github.com/tabascoz/hass-neakasa/compare/v1.4.0-beta2...v1.4.0-beta3) (2026-08-27)

* Wave 3 — multi-device coordinator, single-step config flow, options flow.

## [1.4.0-beta2](https://github.com/tabascoz/hass-neakasa/compare/v1.4.0-beta1...v1.4.0-beta2) (2026-08-26)

* Waves 1 and 2 — `data/` package, `entry.runtime_data`, diagnostics, `NeakasaApiClient` facade
  with typed errors.

## [1.4.0-beta1](https://github.com/tabascoz/hass-neakasa/compare/v1.3.1...v1.4.0-beta1) (2026-08-26)

* Wave 0 — project tooling, `exceptions/` package, quality tracking.

## [1.3.1](https://github.com/tabascoz/hass-neakasa/compare/v1.3.0...v1.3.1) (2026-08-26)

### Fixes

* **Crashes when Neakasa omits properties** (`cleanCfg`, `catLeft`, …) — handled instead of failing
  the whole coordinator refresh; fixes #2 and the gap in #3.
* **`last_usage` reports unavailable** rather than the Unix epoch (1970) when no cat has entered yet.

## [1.3.0](https://github.com/tabascoz/hass-neakasa/compare/v1.1...v1.3.0) (2026-07-14)

### Fixes

* Compatibility with recent `pyOpenSSL` versions.

## [v1.1](https://github.com/tabascoz/hass-neakasa/releases/tag/v1.1) (2026-06-23)

### Features

* The code of the original integration, cloned. History merged in from the `madmartin` fork of
  [@timniklas](https://github.com/timniklas)'s repository — it had disappeared — so the whole
  upstream history is still here: `Initial commit` on 2024-12-03, the `sliwma` translations and
  configuration pull requests, and the `quality_scale`/HACS scaffolding. The release notes say
  "This release is the same from Timniklas' old repository".


