# Neakasa Riko — wet meal feeder wire protocol

Captured live from a personal account on branch `riko-wet-feeder` (identifiers below are anonymized).
Source of truth: `/uc/listBindingByAccount` and `/thing/properties/get` over the
Aliyun IoT gateway (`app_key=32715650`). `/thing/productInfo/getByAppKey` is named
no more — see §Product catalogue for what it answers instead.

The Riko is bound to the **same** account, app key and gateway transport as the
M1 litter box — only its `categoryKey`, `productKey` and property set differ.

Findings here are written as **observed operation**: what the machine and the gateway
do when we call them. The product's own software is not quoted, named or referenced.

## Identity

| Field | Value |
|---|---|
| `categoryKey` | `petFeeder` (note: lowercase `p`, not `CatFoodFeeder`) |
| `categoryName` | 宠物喂食机 ("pet feeder machine") |
| `productName` | `Riko` |
| `productKey` | `a1ccEqBcaUD` |
| `netType` | `NET_WIFI` (same IoT gateway pattern as CatLitter) |
| `deviceName` (wire) | `WL…SERIAL` — machine serial, **not** user-facing |
| `nickName` | `PETLABEL` — the user-facing label lives here, not in `deviceName` |

> Contrast: the M1's wire `deviceName` is a machine serial with its own `nickName`.
> Both products behave the same way here: the wire `deviceName` is the serial and the
> label the owner set lives in `nickName`. `_get_device_name()` keeps reading
> `deviceName` because the record and statistics endpoints key on it; the label is
> what names the device in HA. See §Naming.

## Property set (`/thing/properties/get`)

Every property is wrapped as `{"time": <ms>, "value": …}` like CatLitter.

### Read-only / status

Every key below is labelled by where the shape came from:

| Tag | Meaning |
|---|---|
| `[this unit]` | answered by this machine when we asked it — read over `/thing/properties/get` on 2026-10-26, or invoked over `/thing/service/invoke` on 2026-10-27 and 2026-11-23 |
| `[definition]` | the gateway's own product definition for `a1ccEqBcaUD`, which `/thing/tsl/get` answers with types and ranges |
| `[unverified]` | named by the definition and never answered by this unit, so its behaviour here is not observed |

| Key | Shape | Notes |
|---|---|---|
| `foodLvl` | int enum (observed `2`) `[this unit]` | food hopper level state; the codes the machine uses are empty=0, lacking=1, full=2 — not a percent |
| `waterLvl` | int enum (observed `3`) `[this unit]` | water tank level state; empty=0, lacking=1, low=2, middle=3, full=4 |
| `pwrStatus` | `{batPercentage, batLevel, batVoltage, batTemp, pwrType, batStatus, batMsg}` | battery; observed `batPercentage`=90, `batLevel`=4, `batVoltage`=12159 mV, `batTemp`=25.0 °C, `batStatus`=2. The definition allows percentage 0–110 %, voltage 0–16000 mV, temperature −30…120 °C, and spells `batStatus` as an enum 不在位=0 battery not fitted, 充电中=1 being charged, 使用中=2 in use — only 2 has been answered here, so the other two names are the definition's; the key's own stamp (2026-10-27T00:56:40Z on this unit) is carried as `battery_as_of` and `battery_age_minutes` |
| `bowlStatus` | `{bowlGram, curWeight, bBowlIn}` | the bowl on the scale: `curWeight` is **the weight the scale reports with the bowl on it** (observed 67; the definition allows −3000…3000), `bowlGram` is the bowl's own tare (observed 68; 0…500 g), `bBowlIn`=1 bowl present (the definition names 0 不在位 not in place and 1 在位 in place). What the bowl holds is `curWeight − bowlGram` clamped at zero (67 g on the scale against a 68 g tare is an empty bowl), which is what the sensor publishes; the raw reading, the tare and whether the bowl is in place travel with it as `scale_reading_g`, `bowl_tare_g` and `bowl_in_place`, and the bowl's presence is a control of its own. The wrapper's `time` is the moment the machine last reported this key, and that report repeats what the machine had stored rather than re-reading the scale: seven reads across 2026-10-27 show the stamp moving to 2026-10-27T00:56:40Z — the same stamp as `pwrStatus`, `foodLvl`, `waterLvl`, `NetWorkStatus`, `bCoverAbsent`, `childLockOnOff`, `leftDrierDays` and `deviceState`, one whole-property-set report — while the value stayed 67 g on the scale against a 68 g tare with about 22 g of food in the bowl and the app showing 22–23 g. Asking this key never refreshes the number: `get` is answered with "service not found" and the `/sys/…/thing/…` forms the product's definition names are 404 on this gateway. What does state a current weighing is the machine's own read command, `iotRead` with `readType` 2 (§Commands) — it replied 89.08 g and, fourteen seconds later, 89.1 g above a 68 g tare on the same day — and that reply is kept apart from this copy as `scale_live_g`, `scale_live_tare_g` and `scale_live_as_of`, so Home Assistant never passes a replay off as the present and never dresses the two answers up as one |
| `bCoverAbsent` | int 0/1 | cover/lid state — **inverted**: `1` = in place, `0` = absent (verified against the device with its cover in place) |
| `deviceState` | `{state, param}` | operating state machine (observed 0/0 on this unit through 2026-10-26 and 2026-10-27, and 3/13 under a held jam on 2026-11-28); the state codes and their names are the definition's enum — 空闲中=0 idle, 备餐中=1 preparing a meal, 出餐中=2 dispensing a meal, 挂起中=3 paused, 故障中=4 fault, 休眠中=5 sleeping, 新鲜度保护中=6 freshness protection, 深度清洁中=7 deep cleaning — and `param` is an int −100000…100000 named 参数 (a parameter), which this unit stated as 0 until 2026-11-28, when it began carrying the fault code: at 2026-11-28T23:58:17Z the machine posted `ModuleErr` `errCode` 13 (a jammed grinder, its own text `FdStuck`) and stamped this key `{"param": 13, "state": 3}` 97 ms later, holding that pair across reads at 00:06:14Z and 00:07:36Z with the stamp unmoved. `param` came back to 0 by itself — the scan at 00:13:10Z stated `{"param": 0, "state": 1}` while the machine prepared its next meal — so the number states the fault held at that key's own moment and is not a latch of the last fault ever reported. Note the state it was carried under: 3 (paused), not 4 (fault). Unlike `bowlStatus`, this key **is re-pushed as the machine works**: this unit's copies were stamped 2026-10-26T11:05:05Z, then 2026-10-27T00:40:17Z, 2026-10-27T00:56:40Z and 2026-10-27T09:44:57Z in four reads of the same key, so the value is as fresh as the machine's last report of it — and Home Assistant carries that moment as `state_as_of` and `state_age_minutes` rather than presenting it as the present |
| `drierEffeDays` | int (observed 40) | desiccant pack's effective days; the definition allows 1…60 |
| `leftDrierDays` | int (observed 38) | desiccant days left; the definition allows 0…120 |
| `drierResetTs` | str unix-seconds (observed `1792757949`) | the last desiccant change the machine recorded |
| `lastWaterBinCleanTime` `[this unit]` | text ≤100 | when the water tank was last marked clean — answered on 2026-11-23, from the first press of the button that writes it: the machine kept the stamp it was handed and stated it back unchanged through the scans after, so the figure is what a press recorded rather than a cleaning the machine noticed on its own |
| `lastFoodBinCleanTime` `[this unit]` | text ≤100 | when the food bin was last marked clean — answered on 2026-11-23, from the first press of the button that writes it: the machine kept the stamp it was handed and stated it back unchanged through the scans after, the same behaviour as the water tank key beside it |
| `NetWorkStatus` | `{WiFi_RSSI, WiFi_Name, IP_Addr, MAC_Addr}` | same key as CatLitter → the existing RSSI sensor covers it |
| `DeviceVer` | `{FW_Version, HW_Version, type, bRegionLock}` | observed `FW_Version`=`1.0.0-0033`, `HW_Version`=`1.00.01` on 2026-10-23 and read again as `1.0.1-0007` against the same hardware on 2026-11-29, so the firmware has moved under this unit mid-investigation; the definition caps each version string at 16 characters. `/thing/info/get` repeats the firmware under `firmwareVersion` |
| `disconn` | `{lockCnt, rssi, disconnReason, reconnFailed, ts}` | connectivity record (observed `disconnReason`=200, `rssi`=-62) |
| `timestamp` | str ms | device clock |
| `timeZoneMsg` `[this unit]` | `{timeZoneID text ≤20, zone int −20…20, dst, year, dstStartTimeOne, dstEndTimeOne}` | the hour the panel draws: the zone handed over by the account and the summer rule that goes with it. Answered here as Madrid on 2026-11-23 and as Lisbon after that choice was made again; the definition carries it among the inputs of `set`, though nothing here has written it, and its `dst` is second-hand — see §The machine's own hour |
| `userOpenId`, `regionBaseurl`, `region`, `GenHighSvcEnv`, `httpData`, `catPermit`, `newbieProgress` `[definition]` | account/routing metadata and the onboarding walk-through |
| `unit_pref`, `weightUnit` `[definition]` | the unit the front display and the app print food and water in; this unit has not answered either |
| `is12HourFormat`, `battSavingMode`, `showDisplayAtIdle`, `pwrMode`, `scannerCfg` `[definition]` | clock format, long-battery mode, the display-while-idle switch as the definition spells it, power mode, the multi-pet recognition config |

### Controls (settable — writable through the `set` command of the definition)

| Key | Shape | What it controls |
|---|---|---|
| `defFdCfg` | `{food, water, mixMin}` | the machine's default meal. `food` 0…60 g, **`water` is an amount of water in grams** 0…600 g (never the ratio index: sending the index on 2026-10-25 made the machine keep adding water until it reported clogged water sprays), `mixMin` 0…30 **minutes** — the definition names it as the rehydration time of the wet meal, and this unit reports 3 |
| `feedAudCfg` | `{audIdx, volume}` | the sound the machine plays with a meal: `audIdx` is the definition's enum 默认出餐音效=0 the default meal sound, 自定义出餐音效1…3=1…3 the clips recorded through the mobile app, 无出餐音效=-1 no meal sound; `volume` is 0…200 in the definition, where 0 is silence. This unit answered `{audIdx: 0, volume: 100}` on all three reads (2026-10-23, 2026-10-27 and 2026-11-03) and no other value. Its own stamp is the moment the setting last changed, not a report stamp like the whole-property-set group, so it moves when the app or a write of ours edits it |
| `freshMgrCfg` | `{bOnOff, monitorTime, leftOverTTH}` | the freshness manager: `bOnOff` starts or stops it, `monitorTime` is how long it watches the bowl in **hours** (definition 1…4, observed 4), `leftOverTTH` is the leftover threshold in **grams** (definition 0…300, observed 20) |
| `leftover` | `{bOnOff, detGramTTh}` `[definition]` | a separate leftover detection switch with a 0…30 g threshold — this unit has never answered it |
| `deepCleanCfg` | `{bOnOff, cleanState}` | the bowl wash: on/off and the state the wash is in (observed 0/0 on this unit). The wash states are the definition's enum: 0 初始状态 not washing, 1 水路清洁中 washing the water channel, 2 水路清洁完成 water channel washed, 3 水路冲洗中 rinsing the water channel — only 0 has been answered here, so the other three are read from the definition and their appearance is untested |
| `displayCfg` | `{displayType, displayParam, bDisplayIfIdle}` | the front display: the kind is the definition's enum `{"0": "time", "1": "graphics", "2": "custom"}` (labelled 时间/图形/自定义 there), the text shown (`displayParam`, ≤50 characters in the definition and stored verbatim by this unit, though the panel draws no lower-case glyphs) and whether the display is up while the machine is idle (`bDisplayIfIdle`, observed 1) |
| `DND_Mode` | `{active, startTime, endTime, weekRept, bAudioDND, bDisplayDND}` | `[definition]` do-not-disturb: on/off, start and end as seconds of the day (0…86400), which days repeat as a 7-bit mask (0…127), and separately whether the silence applies to the sound and to the display |
| `smartPlanCfg` | `{catId, drierFoodId}` | `[definition]` the plan bound to a pet and a desiccant brand (both 0…100000000) |
| `fdPlanStr` | text ≤1024 | `[definition]` the feeding plan as one encoded string |
| `childLockOnOff` | int 0/1 | child lock — same key as CatLitter, and this unit reports it for the feeder too (observed 0) |
| `drierEffeDays`, `leftDrierDays` | int days | writing them is how the desiccant change is recorded; the reset is a command, see below |
| `showDisplayAtIdle`, `unit_pref`, `weightUnit`, `is12HourFormat`, `battSavingMode` | see above | `[definition]` writable in the definition, not answered by this unit; `lastWaterBinCleanTime` and `lastFoodBinCleanTime` stood in this group until presses wrote them on 2026-11-23 |


## Commands (`/thing/service/invoke`)

The definition answers with the commands the machine accepts and their arguments.
Every name below comes from the definition; six carry `[this unit]` because this machine
answered them: the meal `feedOnce` (see §Feeding), the two resets `resetDrierTime` and
`resetScaleZero` (pressed and read back on 2026-11-23), the two read commands
`getVoltage` and `iotRead`, and `updateTime` - which accepted both of its enum values on
2026-11-23 without an observable change, so its acceptance is recorded and no effect is
claimed for it.

| Command | Arguments | What it does |
|---|---|---|
| `set` | any of the 39 writable keys above | the write path the integration uses for every setting |
| `get` | — | ask the machine to read its state back — this unit answers `/thing/service/invoke` `get` with "service not found", so the name is not a service on this gateway |
| `feedOnce` `[this unit]` | `{food 0…60 g, water 0…600 g, bSaveAsDef bool}` | deliver one meal; the flag keeps the amounts as the defaults |
| `feedCtrl` | `{ctrlType enum}` | the auto-feeding control; asked with meal amounts it times out, so it is not one-meal feeding |
| `bowlCtrl` | `{ctrlType enum}` | act on the bowl |
| `resetScaleZero` `[this unit]` | `{bowlGram int 0…200 g}` | re-zero the scale against a known bowl weight — the bowl-weight calibration; pressed on 2026-11-23 with the machine's own stored tare, and the empty-scale offset it was carrying came out of the next reading |
| `fdCalbration` `[this unit]` | `{kVal 0…100, kX100 0…200, objVal/bkgVal/diffVal 0…2000}` | recalibrate the food-bin level sensor; pressed on 2026-11-23 with empty args after filling food to the sensor level as the app instructs, and the machine acknowledged with a beep — the coefficients the definition names are what the machine sets itself, not what the caller supplies |
| `resetDrierTime` `[this unit]` | `{drierEffeDays 1…60}` | record a desiccant change and re-count from the new budget; pressed on 2026-11-23 and the countdown came back at the budget it was handed |
| `deepWashing` | `{type enum}` | start the bowl wash |
| `ledScreenDisplay` | `{animeType int 0…24}` | put an animation on the front display |
| `foodProvide`, `waterProvide` | `{bOnOff bool}` | start or stop providing food / water |
| `updateTime` `[this unit]` | `{type enum 0 从后台获取 / 1 从阿里云获取}` | ask the machine to fetch its own time; both values were accepted here on 2026-11-23 and neither moved the stated hour, because its epoch was already right — see §The machine's own hour |
| `errorBan` | `{errCode 0…1000, bCleanBan bool}` | mute or unmute a fault the machine keeps reporting |
| `errPostDebug` | `{errCode 0…100, module ≤20, error ≤32, param 0…1000}` | report a fault on demand |
| `getVoltage` | `{chanIdx enum, val 0…10000}` | read one of the machine's own measurements — `[this unit]` answered `chanIdx` 0 with `{"val": 12097}` and `12095` on 2026-10-27, the same order the battery's `batVoltage` states in mV, so the value moves with the ask |
| `iotRead` `[this unit]` | `{readType enum 0 设备时间 / 1 设备唤醒时间 / **2 称重** / 3 电源状态 / 4 粮仓状态 / 5 水位状态}` | ask the machine to read state back, and it answers: `readType` 2 replied `{"type": "scale", "str": {"bowlGram": 68, "gram": 89.08}}` and, fourteen seconds later, `89.1` — 21 g above the tare its own answer states, against the 67 g the cloud's copy of `bowlStatus` held all day. `3` replied `{"bat": {"vol": 12094, "lv": 4, "state": "Using", "percent": 85}, "pwr": "DC"}` (the live percent against the stored 90), `4` replied `{"curLv": 2, "curVal": 312, "displayLv": 2}`, `5` replied `{"vol": 1677, "lv": 3}` and `0` replied `{"time": "2026-10-27 14:44:07", "dst": 0}`, all with `ReturnCode` 0 and a `messageId` but no timestamp of their own. The reply does not refresh the property set — it is a separate answer, kept separately; `readType` 0 asked again on 2026-11-23 labelled its answer `type: "localTime"` |
| `cfgRead`, `cfgWrite` | `{cfgFile ≤1024, cfgMsg ≤1024}` / `{cfgFile, cfgValStr, bCreate bool}` | read or write one of the machine's config files |
| `fileSrv` | `{keepAliveSec 0…1000, bSW enum, bEncryption enum}` | the file service the machine talks to |
| `udpCmd` | `{bOnOff bool}` | a raw machine command |
| `updateBaseurl` | `{baseURL ≤64}` | re-fetch the regional endpoint |
| `RmReboot` | — | restart the machine |

Two events are defined as well: `post` — whose method is
`thing.event.property.post` and whose output list is the whole property set
above, which is the channel the device reports live state over — and
`ModuleErr{module, error, param, errCode}`. What that channel answers is the
**latest** fault rather than the one being held, and not a history either: it
returned a single `ModuleErr` row on 2026-10-27 (`module: grinder`, `error: CoverLost`,
`errCode: 12`) and a single row on 2026-11-29 (`module: grinder`, `error: FdStuck`,
`errCode: 13`), the same one row whether asked bare or with a seven-day window and
paging, and `/thing/event/get` with `identifier: ModuleErr` answers that row as
`{eventCode, eventName, eventBody, eventType, timestamp}`. `/thing/event/ModuleErr/get`
is 404 and `/thing/properties/query` is 404 on this gateway, and the extended-property
endpoint asks for a `dataKey` we have no name for. The distinction is not academic: on
2026-11-29 the litter box's own `Error` event answered a record stamped 2026-11-21 while
the box was working normally. What states a **held** fault is `deviceState.param`. What does answer on request is
the machine's own read command (`§Commands`, `iotRead`), whose reply is a
separate claim from the property set — and it is the channel the mobile app's
own code reads, whose model classes for the feeder are `data/model/food_machine/…`
fed by `data/model/topic/{IotPropertyTopic,EventTopic,StatusTopic,InvokeServiceReply}`.
The job list the machine numbers cleaning and consumables with is
litter-box clean=0, trash-can clean=1, trash-can wash=2, buy litter=3,
**water-tank clean=4**, **food-bin clean=5**, **desiccant replacement=6**; meal
records are typed meal=0, eating=1, plan=2.

## What the definition says and this unit answers

Measured on 2026-10-26 through this integration's own client: `/thing/properties/get`
for the feeder returns **23 keys**; the definition names **42**. Every reported key is
defined (none is undocumented); **17 are defined and never answered**:
`BatteryPercentage`, `DND_Mode`, `GenHighSvcEnv`, `bRegionLock`,
`battSavingMode`, `catPermit`, `fdPlanStr`, `httpData`, `is12HourFormat`,
`leftover`,
`newbieProgress`, `pwrMode`, `scannerCfg`, `showDisplayAtIdle`,
`smartPlanCfg`, `unit_pref`, `weightUnit`.

The reason matters for the controls being added: a key the machine has no value
for is not a key the machine rejects. Writing it is how this firmware's answer is
found out, so the integration reads these when present, shows nothing when not,
and never claims one works before this unit has answered it. Two of the nineteen
left the list on 2026-11-23 the way that paragraph expects: `lastWaterBinCleanTime`
and `lastFoodBinCleanTime` each appeared the moment the button that writes it had
been pressed, and stayed through the scans after it.



`/thing/service/invoke`, **identifier `feedOnce`**, args
`{food: <g of food>, water: <g of water>, bSaveAsDef: 0|1}`.

- **`water` is an amount of water in grams**, never the ratio index. Observed operation
  shows the amount follows the chosen ratio: `water = food × ratio`, and editing the water
  amount instead gives `food = water / ratio`. Over the product UI ranges (3–15 g of food,
  ratio 1–5) `water` spans 3–75 g. A real machine has been seen holding
  `defFdCfg = {food:5, water:15, mixMin:1}` — 5 g of food with 15 g of water, a ratio of 3.
  That is the machine's own starting point, read from the device; it is not a fallback.
- **`bSaveAsDef`** says whether the amounts just used become the machine's defaults: `1`
  stores them, `0` leaves `defFdCfg` untouched. Omitting the key behaves like `1` (the call
  below rewrote `defFdCfg`), so the integration always sends the flag explicitly.
- `food = 0` is accepted — the machine waters without grinding (observed:
  `{food:0, water:10, bSaveAsDef:0}`).
- Verified: `feedOnce {food:5, water:2}` → gateway OK; `defFdCfg` became
  `{food:5,water:2,mixMin:1}` and `bowlStatus.curWeight` rose 67→139 g (a meal was
  dispensed).
- **A press is not the end of a meal (measured 2026-11-03).** The six presses this
  integration made between 2026-10-25 and 2026-10-28 are each filed by the machine
  **4 m 07 s to 6 m 47 s after the request** — the rehydration step the machine was
  set to (3 min) plus the grinding and the sprays — carrying the solid amount as
  asked and the water 1 g to 2 g under it. `status` 1 marks a meal that ran,
  `status` 2 one that did not and its `fail_reason` states the codes as
  `{"reason": N, "resParam": M}`; `way` says whether the row is a press (`manual`)
  or the machine's own water refresh (`reflesh`). The 26 rows of the 12 days to
  2026-11-03 carry **12 fields** — `day_sec`, `fail_reason`, `feed_time`,
  `feed_weight`, `left_water_weight`, `left_weight`, `plan_feed_weight`,
  `plan_water_weight`, `record_id`, `status`, `water_weight`, `way` — and none of
  them names a sound; the 20 rows this integration cannot account for are filed the
  same way. A serve from the app and a press from here are one kind of meal on the
  wire, so whether a tone was heard is an observation at the feeder and not a field
  to read — and a meal's own moment is the end of the cycle, minutes after a press.
- **v1.5.0-beta1 regression:** beta1 sent `water` as the ratio index (1–5). Observed on the
  machine: it ground the food and then kept adding water until it reported an error of
  **clogged water sprays**. Sending the water amount in grams is what the official app does
  and clears it.
- Ranges per product UI: **food 3–15 g**, **water ratio 1–5** (1:1–1:5 food to water).
- Not real commands: `feedNow`, `doFeed`, `startFeed`, `manualFeed` → "service not found".
  `feedCtrl` exists but is a different auto-feed control and times out with these args —
  it is not used for feeding one meal.

## How the integration feeds (v1.5.0-beta2)

The Food quantity and Water ratio numbers are **staged locally**: they choose the amounts for
the next Feed now and never write the machine by themselves. `coordinator.feed_once` resolves
the effective amounts (staged → the machine's `defFdCfg` → the documented fallbacks), turns
the ratio into grams of water and invokes `feedOnce {food, water: food × ratio, bSaveAsDef}`.

The **Save feed as default** switch on each Riko decides what happens to the
machine's defaults:

- off → `bSaveAsDef: 0`; nothing is stored, and after the feed the numbers show the
  machine's previous defaults again;
- on → `bSaveAsDef: 1`, and `defFdCfg` is also written through
  `coordinator.set_feed_config` (read-modify-write preserving `mixMin`). Confirmed on a live
  device that writing `{"defFdCfg": {food, water, mixMin}}` through `/thing/properties/set`
  updates the value; writing it makes the storage unambiguous even if a firmware ignores the
  flag.

The switch state lives in the coordinator, so a restart returns it to the account option
`feed_keep_as_new_defaults`, which only seeds that default. Amounts a feed stored on the
machine survive a restart because they are stored there.

Reading is the inverse: `feed_config` divides `defFdCfg.value.water` grams by `food` to get
the ratio. When the machine reports no configured defaults — `defFdCfg` is `{food: 0, water: 0}`,
which is a state and not a ratio of 0/0 — the integration uses its own documented fallback: 5 g
of food at ratio 1, the smallest water amount on offer. The machine's stored values above always
win when they exist; the fallback only covers the never-configured case.

`coordinator.async_get_device_schema` reports, per device, the raw `defFdCfg`, the parsed
`default_food_g` and `default_water_ratio`, the staged `pending_feed`, `keep_as_new_defaults`
and `last_feed` (the exact args the last `feedOnce` used and whether it stored them). Each device
is keyed by `log_redact.device_label` — the same `dev-…` word the journal prints — and never by
its iotId: the diagnostics download is meant to be shared, and `async_redact_data` replaces the
value behind a key it recognises but copies every key out unchanged, so an iotId used as a key
would go to whoever the file is handed to. Each feed also logs `Riko feedOnce <label>: {…}` at
debug level, and when storing, `Riko stored defaults <label>: food N g, water M g` — so a press
can be read either in the Diagnostics view or in the Home Assistant log with
`custom_components.neakasa: debug`, under one word for the machine.

## Product catalogue — `/thing/productInfo/getByAppKey` (measured 2026-11-19)

This endpoint is **not** a source of truth for either Neakasa machine, and the
diagnostics schema no longer asks it anything. One sign-in, five reads, every answer
identical:

| Parameters sent | Rows back | This account's products among them |
|---|---|---|
| `productStatusEnv=release` | 5 | none |
| no filter at all | 5 | none |
| `release` + `pageSize=100` + `currentPage=1` | 5 | none |
| `release` + `pageSize=100` + `pageNo=1` | 5 | none |
| `pageSize=100` only | 5 | none |

The five are all `categoryKey: RobotCleaner` — Neabot N1Plus, N2, Q11, Q11 and
N2 Lite — and the envelope is `{code, data, id}` with `data` a bare list and **no
page counter anywhere in it**, so the identical answers are not a page boundary: the
`appKey` behind these credentials (`32715650`) publishes the robot-vacuum line, and a
Neakasa feeder or litter box can never appear in what it lists. The device rows this
file does describe come from `/uc/listBindingByAccount`, which carries each bound
machine's own `productKey`, and that is the same field name the catalogue uses — the
two simply speak of different products.

What the schema's products block would have added, `categoryKey` and `productName`,
was already visible per device as `category_key` and `product_key`; nothing is lost by
its going, and a diagnostics download now makes one cloud call fewer. If a real
capability listing is ever wanted, the door is the thing's TSL, not this catalogue.

## Per-device entity registration

Every platform module branches on `snap.category_key`, so a device never receives another
category's controls. Registration runs on each coordinator update behind a `_seen_iot_ids`
guard: a device that appears later gets its entities without restarting Home Assistant.
Unique ids are `{iot_id}-{control}`.

| Platform | Both categories | `petFeeder` (Riko) | `CatLitter` (M1) |
|----------|-----------------|--------------------|------------------|
| sensor | `label` | `food_level`, `water_level`, `battery`, `battery_state`, `device_status`, `error`, `deep_clean_state`, `wifi_rssi`, `bowl_weight`, `bowl_in_place` as a binary sensor, `desiccant_days_left`, `device_serial`, `firmware_version`, `food_intake_today`, `food_intake_today_solids`, `food_intake_today_liquid`, `last_bin_clean_water`, `last_bin_clean_food` | `sand_percent`, `wifi_rssi`, `stay_time`, `last_usage`, `bucket_status`, `sand_level_state`, `bin_state`, `cat_weight` per cat |
| binary_sensor | — | `cover_absent`, `bowl_in_place`, `serving_food`, `problem` | `bin_full` |
| button | — | `feed_now`, `reset_desiccant`, `reset_bowl_scale`, `calibrate_food_scale`, `mark_water_bin_clean`, `mark_food_bin_clean` | `clean`, `level` |
| number | — | `food_grams`, `water_ratio`, `rehydration_minutes`, `desiccant_days`, `feed_sound_volume` | — |
| switch | — | `feed_keep_as_new_defaults`, `fresh_meal_manager`, `display_standby`, `do_not_disturb` | `auto_clean`, `young_cat_mode`, `child_lock`, `auto_bury`, `auto_level`, `silent_mode`, `auto_recovery`, `unstoppable_cycle` |
| select | — | `display_standby_kind` | — |
| text | — | `display_custom_message` | — |

`wifi_rssi` is deliberately offered for both categories: the same wire key is present
on both devices. The two new platforms are registered only for the feeder, and the
entity names exist in all four translation files with the same key tree, which is
what the translation test checks.

## What the device files them as (v1.5.0-beta5)

Twenty controls on one device mixed the actions you press often, the settings you
tune once and leave alone, and the values that only identify the machine, so
Home Assistant's entity categories are now used and the device presents them apart:

- **Configuration** — `refresh_data` on the account device, and on the feeder the
  settings you set and leave: `calibrate_food_scale`, `desiccant_days`,
  `display_custom_message`, `display_standby`, `display_standby_kind`,
  `feed_sound_volume`, `fresh_meal_manager`,
  `mark_food_bin_clean`, `mark_water_bin_clean`, `rehydration_minutes`,
  `reset_bowl_scale`, `reset_desiccant`.
- **Diagnostics** — `wifi_rssi` (both devices), `device_serial`,
  `firmware_version`.
- **Controls as they are** — `feed_now`, `food_grams`, `water_ratio`,
  `feed_keep_as_new_defaults`, `do_not_disturb`, the level and state sensors and
  the rest: everything you use often stays where it was.

A category is a UI grouping only. No unique id, no unit, no enabled default and no
wire call moved, so an installed browser keeps every entity it has and only re-files
them. The standby message is also renamed in the translations to **Standby display
custom message**; the key stays `display_custom_message`, so the entity is
re-labelled rather than recreated.

## How the integration reads the rest (v1.5.0-beta4)

Read is never invented. A control the machine answered with a value is shown as that
value; a control it has never answered with one shows nothing - `None` for a sensor,
off for a switch only when the machine says off, and unknown for the select. The
standby display message is the exception added in v1.5.0-beta5, and the exception is
deliberate: an entity with no state cannot be typed into, so a device whose display
config holds no message is presented with an empty one, which is what makes writing
a message possible. A device that is not in the model at all still shows nothing.
The keys this unit has never answered are listed above, and the same marker is what
the entities read.

## What this unit's panel draws (v1.5.0-beta5)

Measured through this integration's own write path, with a probe that sends the
`displayCfg` the integration sends and reads the state back:

- The machine stores the message as it is sent. A write of `teste1` left the state
  reading `{"displayType": 2, "displayParam": "teste1", "bDisplayIfIdle": 1}`,
  acknowledged a few seconds after the write - `displayCfg.time` moves on every
  write the machine takes, so a press can be told from a no-op by that stamp.
- The panel draws no lower-case glyphs. That same message showed on the front as a
  bare `1`; sent as `TESTE1` the panel drew all of it. The Neakasa app reaches this
  by upper-casing the text before it sends, so the integration's text entity writes
  `displayParam` upper-case too, and what the entity shows is what the panel draws.
- A kind that is not custom states `displayParam` as the empty string on this unit
  (an earlier round read it as `N/A`), so choosing `custom` with nothing typed
  carries that placeholder and shows nothing new.

`ledScreenDisplay {animeType 0…24}` in the commands table is the machine's own way
of putting a built-in animation ("Led点阵显示") on the front display; it is a
different feature and is not how the custom text is carried.

A setting that names one part of a nested config writes only that part and takes the
other parts from a read of the machine taken at that moment, because the gateway
replaces the whole object: `freshMgrCfg` keeps `monitorTime` and `leftOverTTH` when
the switch is moved, `displayCfg` keeps its kind and message when the display switch
is moved, `feedAudCfg` keeps its clip when the volume is set, and `defFdCfg` keeps
the portion and water amount when the rehydration minutes are set. The values come
from `coordinator.set_property` reading the device first, not from the model: the
model is only as fresh as the last scan, and this unit showed what that costs. The
app set the display to time at 23:39 while the model still held `custom`/`N/A` from
before, and presses at 22:47 and 23:07 pushed that older pair back onto the machine,
which then went back to a kind nobody had asked for. Reading first is what the app
does before writing; it costs one extra GET per press and never one per poll. When
the read states nothing for that object, the write goes out as it was composed and
the log says which path ran. The `set_property` path maps the internal name to the
wire name so the same write shape the definition describes is what goes out, and the
values a press leaves on the model are the ones that were actually sent, so the
entities follow the machine instead of the request.

The commands are asked for, not assumed to work: `resetDrierTime{drierEffeDays}` uses
the day budget the machine states (or the longest the definition allows when it states
none), `resetScaleZero{bowlGram}` uses the bowl weight the machine states and refuses
with a message when it states none, and `fdCalbration` is asked with no arguments
because the coefficients its definition names are what the machine sets itself.

`resetDrierTime` answers, measured on the pet feeder on 2026-11-23. The countdown read
14 days left against a stated budget of 40; a press at 11:48:52 sent
`{"drierEffeDays": 40}` and the scan at 11:49:55, 63 s later, reported 40 days left.
The number that moved came from the machine's own read rather than from the request, so
the entity followed the machine and the command re-counts from the budget it is handed.
Of the two commands whose answer was open, `resetScaleZero` has now been asked on this
unit; `fdCalbration` has too.

`resetScaleZero` answers, measured on the same unit the same day with the food bowl out
of the machine, which is the sequence the device itself asks for. The scale had been
reading 88.14 g against the 68 g tare it stores, so 20 g of contents; lifting the bowl
left the machine stating 1.35 g on an empty scale, and that is the offset error this
command exists to take away. A press at 13:04:19 sent `{"bowlGram": 68}` - the tare the
machine already stores, because the press reads it off the device rather than weighing
anything, which is why taking the bowl out does not change what goes out - and the
invoke was accepted 262 ms later. With the bowl back the machine stated 86.97 g, then
86.94 g a minute later, so the correction held across the next ask instead of settling
back: about 1.2 g against the 1.35 g measured on the empty scale. The contents figure
followed to 19 g, one gram lower, and that gram is the rounding of the same 1.2 g
rather than food having left the bowl; the stored tare stayed 68, the value sent.

`fdCalbration` was asked on 2026-11-23 with empty args, following the app's procedure of
filling food to the sensor level first. The machine acknowledged with a beep. The
coefficients the definition names are what the machine sets itself; the caller supplies
none. The food-level reading did not change in the next scan, which is expected: the
calibration updates the sensor's internal thresholds, not the current fill level.

A press that logs nothing has not necessarily done nothing. The cloud-write line this
path logs is INFO, and this box runs `logger: default: warn`, so neither it nor
anything at debug reaches the journal until the integration's own level is raised - and
raising it does not survive a restart. Whether a command was accepted is answered
instead by whether the call raised, which the write path makes meaningful by refusing
to turn a refusal into a success.

The daily intake is read from the pet feeder's own records endpoint, and it answers.
`GET {baseurl}/feeder/record`, signed with the account session this client already
holds - the same base url and signing the litter box's records use - is asked with
`user_id`, `device_name` (the wire name the device list carries, not the iotId),
`bind_status` 2 and a window in epoch **seconds**, and answers `feed_list`,
`eat_list` and the account's `cat_list`. A `feed_list` row is one meal: `feed_time`
(epoch s), `feed_weight` grams of solid food and `water_weight` grams of liquid are
what ran, `plan_feed_weight`/`plan_water_weight` are only what was planned, and `way`
says whether the row was a press (`manual`) or the machine's own freshness refresh
(`reflesh`); `fail_reason`, `left_weight`, `left_water_weight` and `status` describe
a meal that failed or left food behind. Measured on this unit on 2026-10-29: 24 rows
over 30 days, exactly one inside the day that was running, `feed_weight` 10 and
`water_weight` 9 - 19 g, and that product's own day panel showed 19 g made of 10 g
solid and 9 g liquid for the same meal. Nothing here groups the day. No key on the
machine states a day total (the whole answered key set was read again that day and
carries none), `defFdCfg` is the meal the machine is set to deliver rather than a day
figure (it read `{food:15, water:30, mixMin:3}` after a meal was set that day, which
is not the pair above), and the litter box's endpoint answers `"record_list": []` for
a feeder name while still returning the account's pets. The history shapes this client
can reach were all tried that day and none answer: `/thing/properties/query` is 404,
`/thing/extended/property/get` answers "tag not found" for every tag tried (`props`,
`system`, `post`, `ModuleErr`, `event`, `feed`, `food`, `fdPlanStr` and the two names
a day panel would read), `/living/user/device/shared/record/query`,
`/living/user/device/shared/query` and `/living/device/event/timeline/get` answer
"gateway.not found backend router" on the API gateway and `API not found` on the OA
gateway, and `/feeder/record/statistics` exists but refused every shape tried -
`ParamError` with `zone` required (0 reads as missing) and set to 3600 or 7200, over
second and millisecond windows, with a real pet id. So the day is grouped from the
rows here, by the day Home Assistant itself runs and never UTC; the integration asks
the window of that day plus one day of slack, and re-reads it at most once an hour.
What the day figure publishes beside it is what it is made of: the number of meals
inside that day, each meal's own moment, and the moment the rows were fetched with
how long ago that was - a grouped figure states its own age rather than posing as
the present.

## What the machine reports about its own state (v1.5.0-beta6)

Measured on this unit across 2026-10-27. The state the machine reports for itself
is now read and shown, and every value carries the moment the machine stated it:

- `deviceState` is re-pushed as the machine works — this unit's copies were
  stamped 2026-10-26T11:05:05Z, then 2026-10-27T00:40:17Z, 2026-10-27T00:56:40Z
  and 2026-10-27T09:44:57Z, and all of them said state 0 with param 0. So the
  **Device status** control reads idle here, and only idle has been seen; the other
  seven names come from the definition's enum (§Property set), as does the pair the
  **Serving food** control stands for. A code outside the eight is published as
  that number rather than given an invented name.
- `deepCleanCfg.cleanState` and `pwrStatus.batStatus` are read the same way: this
  unit answered 0 and 2, so the wash control says "not washing" and the battery
  control says "in use". The other names in those enums are the definition's and
  untested here.
- `bowlStatus.bBowlIn` is **Bowl in place** (this unit says in place). It belongs
  to the same cloud copy the bowl number is read from, so the reading's age is
  offered with it — a bowl reported in place is in place at the moment the machine
  stated it, not necessarily now.
- Nothing is invented for a key the machine has never answered: its value stays
  unknown, and each control carries its own `*_as_of` and `*_age_minutes` taken
  from that key's wrapper. The feeder's state is its own field now, not the
  litter box's, so one device's state stops borrowing another device's name.
- These are reads. No control writes the machine, and none of them costs a call
  per scan — the values come from the property set the entry already reads.

### The scale's two answers (v1.5.0-beta6)

Also measured on 2026-10-27. The bowl's weight has two answers, and the
difference between them is the whole reason the number was wrong:

- The cloud's copy of `bowlStatus` is a replay. Seven reads across that day all
  stated 67 g on the scale against a 68 g tare — so the published figure was
  0 g — while the app showed 22 g and the machine's own display moved.
- The machine's read command answers freshly: the definition's `iotRead`
  (远程读取) with `readType` 2 (称重) replied `{"type": "scale", "str": {"bowlGram":
  68, "gram": 89.08}}` and, fourteen seconds later, `89.1` — 21 g above the
  tare the same answer states. That reply is not written back into the property
  set, so it is a separate claim: the model keeps both, `scale_live_g`/`scale_live_tare_g`
  beside `scale_live_ts` (the moment the answer arrived, since the reply carries
  no timestamp of its own), and the sensor prefers the answer taken more recently
  while the attributes show both.
- The app reaches the same answer over its MQTT property/service-reply topics
  (`data/model/topic/IotPropertyTopic`, `InvokeServiceReply` in its own code);
  the integration asks the same command through the REST path it already uses,
  which is why this costs one extra cloud call per feeder per scan and nothing
  more. A refused ask states nothing: the stored copy and its age stand.
- The same command answers the other states too — 电源状态 (this unit said 85 %
  and `"state": "Using"` against the stored 90 %), 粮仓状态 (`curVal` 312 raw
  under `curLv` 2), 水位状态 (`vol` 1677) and 设备时间 (the machine's clock,
  which matched our wall clock) — and `getVoltage` reads one channel's value.
  Only the weighing is read today; the others are recorded so a later release
  does not have to rediscover them.

## What a held fault looks like (measured 2026-11-29)

The machine states the fault it is holding in `deviceState.param`, the second half of
the state key this integration already reads on every scan, and posts the same number on
its `ModuleErr` event at the same moment — 97 ms apart on 2026-11-28. Nothing else
answers it. While a jammed grinder was held, `foodLvl` still stated 2 (full), the
machine's own `iotRead` readType 4 (粮仓状态) answered `{"curLv": 2, "curVal": 94,
"displayLv": 2}`, and the account's device row carried no fault field at all beyond
`status: 1` (online).

The codes are the definition's `ModuleErr.errCode` enum for this product: **27 of them**.
Only 13 has been answered by a unit here, so the other twenty-six meanings are what the
definition says, not observations of this machine. The machine's own ASCII `error` text
is known for two codes: 13 `FdStuck` (2026-11-28) and 12 `CoverLost` (2026-10-27).
`errorBan` (错误屏蔽) mutes a code and `errPostDebug` reports one on demand; neither has
been pressed here.

| `errCode` | Definition name | Home Assistant slug |
|---|---|---|
| 0 | 机器倾倒 | `tipped_over` |
| 1 | 新鲜度管理 | `freshness_manager` |
| 7 | 锁区 | `region_locked` |
| 10 | 磨头丢失 | `grinder_missing` |
| 11 | 磨头堵转 | `grinder_stalled` |
| 12 | 盖子丢失 | `cover_missing` |
| **13** | **磨头卡粮 — observed** | **`food_jam`** |
| 14 | 收碗按键 | `bowl_button` |
| 15 | 猫咪干扰-出粮 | `cat_interference_food` |
| 20 | 粮碗丢失 | `food_bowl_missing` |
| 21 | 收碗超时 | `bowl_return_timeout` |
| 22 | 出碗超时 | `bowl_delivery_timeout` |
| 30 | 电池不在位 | `battery_not_fitted` |
| 31 | 电源丢失 | `power_lost` |
| 32 | 电量低 | `battery_low` |
| 33 | 电量紧急 | `battery_critical` |
| 40 | 缺水 | `low_water` |
| 41 | 水空 | `water_empty` |
| 50 | 缺粮 | `low_food` |
| 51 | 粮空 | `food_empty` |
| 60 | 超重 | `over_weight` |
| 61 | 称重芯片故障 | `scale_chip_fault` |
| 62 | 称重传感器故障 | `scale_sensor_fault` |
| 63 | 猫咪干扰-称重 | `cat_interference_weighing` |
| 70 | 喷头堵塞 | `spray_clogged` |
| 71 | 水泵开路 | `pump_open_circuit` |
| 72 | 猫咪干扰-出水 | `cat_interference_water` |

70 喷头堵塞 is the "clogged water sprays" §Feeding already records from 2026-10-25, which
independently confirms the table: the machine was seen reporting that code after water was
sent as the ratio index rather than as grams.

### These codes are the feeder's alone

The litter box posts a different event, `Error{ErrorCode, subCode, param}`, whose
`ErrorCode` enum is its own twelve. Seven numbers appear on both lists and **each means
something else there**:

| Code | Feeder (`ModuleErr.errCode`) | Litter box (`Error.ErrorCode`) |
|---|---|---|
| 0 | 机器倾倒 tipped over | 废物仓满 waste bin full |
| 1 | 新鲜度管理 freshness management | 废物仓不在位 waste bin not fitted |
| 7 | 锁区 region lock | 称重传感器出错 weighing chip error |
| 10 | 磨头丢失 grinder missing | 沙仓电机堵转 sand-bin motor stalled |
| 11 | 磨头堵转 grinder stalled | 废物仓仓门堵 waste-bin door blocked |
| 12 | 盖子丢失 cover missing | 沙仓保护耳不在位 sand-bin latch not in place |
| 13 | 磨头卡粮 **food jam** | 仓满倒挂 bin full, hung over |

So the two lists must never be merged: `feeder_faults.py` keeps the feeder's table under a
feeder-specific name, and the two entities below are registered for `petFeeder` only. The
box's answered property set (29 keys, read 2026-11-29) carries none of `bError` (bool
0 无错误 / 1 有错误), `errorRec`, `systemStatus`, `errcode`, `errExist` or `errBanBits`
that its definition names, so nothing on it states a held fault today; the nearest thing
to one is `bucketStatus` 7 = 故障中, which this unit has never answered.

### What Home Assistant publishes from this (v1.6.0-beta1)

`sensor.<device>_error` reads `deviceState.param` through that table: `no_error` when the
machine states 0, the code's name for a listed code, and the bare number for a code the
definition never spelled. `binary_sensor.<device>_problem` is the same report reduced to
on/off, on for any code including an unnamed one, because a fault nobody named is still a
fault. Both carry `error_code`, `state_value`, `error_as_of` and `error_age_minutes`, so a
claim is read at the moment the machine made it, and a machine that states no `param`
shows nothing. The event channel is deliberately not polled for this — it answers the
latest fault, not the held one, which on 2026-11-21 left a week-old row standing on a
working box.

Neither entity costs a cloud call beyond the scan the entry already makes, so a fault
arrives one scan late: measured at 22 s against the default 60 s interval, and never later
than the interval. `device_status` keeps publishing the state as the definition names it,
which is why 2026-11-28 reads **Paused** there while the jam sensor reads **Food jam** —
the state says what the machine is doing and the code says why.

## The machine's own hour (measured 2026-11-23)

The panel clock ran one hour ahead of the owner's wall clock for reasons that had
nothing to do with the machine's time base. `updateTime` is defined with one enum -
`0` 从后台获取 "obtain from the backend", `1` 从阿里云获取 "obtain from Aliyun" - and
takes no time value at all, so it cannot write a wrong clock from here. This unit
accepted both, each answering `{"data": {}, "messageId": …}`, and neither moved its
stated hour by a minute: the device's epoch was already `-0.431 s` from the gateway's
own receipt stamp, leaving a time source nothing to correct.

The hour came from the zone. The stored `timeZoneMsg` read
`{"timeZoneID": "Europe/Madrid", "zone": 1, "dst": 1}`, and Madrid in November is
UTC+1, so the machine was drawing precisely the time it had been told to draw. The same
key read `{"timeZoneID": "Europe/Lisbon", "zone": 0}` on 2026-10-23, which means the
wrong zone arrived somewhere between those days and sat there until the account's own
timezone choice was *made again*: setting it elsewhere and back carried `zone: 0` and
`Europe/Lisbon` to the machine, and the read that followed stated the local hour
`-0.0 min` from the real clock. A zone recorded correctly is not a zone the device
holds - the write rides the change, not the setting.

Two claims about that hour disagree, and both are kept. The live read answers
`{"type": "localTime", "str": {"time": "2026-11-23 14:32:12", "dst": 0}}` while the
stored property holds `dst: 1` for a zone whose summer ended on 25 October; the panel
follows the live answer, so the stored flag is no evidence of what the machine shows.
Nothing HA reports was ever at risk either way: `feed_time` is stamped in true epoch
seconds, which the six presses between 2026-10-25 and 2026-10-28 already proved across
the switch-over itself - filed 4 m 07 s to 6 m 47 s after the request, not an hour and
five minutes after it. The device's own display was the only thing an hour off.

## Naming note

Wire `deviceName` is the machine serial on both products, and the record, statistics
and feeder-record endpoints key on that value — `/catbox/record`, `/catbox/toilet/
statistics` and `/feeder/record` all take it as the `deviceName` parameter — so it
cannot be replaced on the snapshot without breaking those calls. It stays what
`_get_device_name()` resolves and what the `device_serial` sensor reports.

What names the device in Home Assistant is `NeakasaDeviceSnapshot.display_name`:
`nickName` when the owner has set one, the wire name when they have not, the iotId
if the device list named the machine nothing at all. Applied to both products, since
the two behave identically. Confirmed on 2026-11-23 against the account's two
devices: the device list carries a non-empty `nickName` for each, and neither
matches its `deviceName`.

Renaming a machine in the app therefore renames the HA device on the next refresh,
but not the entity ids: Home Assistant does not rewrite an object id once it is
registered, so entities created while the device was unnamed keep the serial in their
entity id. `log_redact.py` handles both shapes.
