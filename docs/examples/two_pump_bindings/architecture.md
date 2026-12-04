---
hide:
  - toc
---

# Architecture: the whole picture

![Architecture](img/architecture.svg)

Two halves meet in exactly one place: a client joins an event's key `(bms, fws-bms:device/2101)` to the composed `assetInfo.sourceIds` of the scene, and writes transient state into the session layer.

## The live half

```mermaid
flowchart LR
  CSV["results.csv<br/>(co-simulation)"] --> A["bms_replay.py<br/>bms_points.json"]
  A --> E["edge<br/>events · rules · bindings · view<br/>edge rule + source alarms"]
  E --> B["event bus<br/>SSE snapshot + live"]
  B --> C["console --transitions"]
  B --> H["HTML dashboard"]
  B --> U["USD client"]
```

* **Acquire once.** Only the BMS adapter reads the CSV; it converts units at the boundary.
* **Decide once.** The BMS decides trip and standby-running; the edge decides the supply limit. No client evaluates an alarm.
* **Mean once.** `fault_codes` in the view gives each alarm a code, severity and text, delivered to every client in the same snapshot.
* **Consume many.** Console, HTML and USD clients share one `Client` and print identical transitions.

## The spatial half

```mermaid
flowchart TB
  SES["session layer<br/>aif:runtime:* · display colors"] --> ROOT["two_pump_bindings.usda"]
  ROOT -- sublayer --> OV["bms_overlay.usda<br/>CDU bms ID (integration)"]
  ROOT -- sublayer --> HALL["AIF_Hall1.usda"]
  HALL -- sublayer --> AB["as_built.usda<br/>bms · wilo_asset (commissioning)"]
  HALL -- sublayer --> SC["schematics.usda<br/>P_101_sym (P&ID)"]
  HALL -- sublayer --> AP["as_planned.usda<br/>placement · aif_location · role (planner)"]
  AP -. reference .-> PT["pump_type.usda<br/>wilo_product (manufacturer)"]
```

The owners and the phases in which they deliver are introduced in [chapter 00](00-who-brings-what.md).

| Concern | Owner | Layer | Key |
|---|---|---|---|
| What this pump model is | manufacturer | `pump_type.usda` | `wilo_product` (type) |
| Where it stands, what the slot is called | planner | `as_planned.usda` | `aif_location`, `role` |
| How the P&ID shows it | drafter | `schematics.usda` | `role = symbol` |
| Which BMS device, which unit | commissioning | `as_built.usda` | `bms`, `wilo_asset` (instance) |
| What the integration needed | integration | `bms_overlay.usda` | CDU `bms` |
| Which unit is installed now | service | `as_serviced.usda` | `wilo_asset` |
| What it measures right now | runtime | session sublayers | `aif:runtime:*`, colors |
| What the unit is, for the passport | manufacturer | `passport/` type, serial and template layers | `globalAssetId` = `wilo_asset` |

## Same pattern, different plant

| | NVIDIA reference sample | 3D printer tutorial | Two-pump tutorial |
|---|---|---|---|
| Entities | two machines, one line | one printer, then two | two pumps, one CDU |
| Source | `factory_simulator` | `print_farm`, `erp` | `bms` |
| Scene | one file with IDs | layers written for the tutorial | an existing multi-owner hall + one overlay |
| Adapter | simulator, JSON adapter | the sample's JSON adapter | BMS replay with point list and unit conversion |
| Alarms | edge rules | edge rule | edge rule + source alarms + fault codes |
| Placements per entity | one | one | up to two (3D + P&ID), counted once |
| OpenUSD client | Kit extension | `live_state.py` (tutorial) | headless USD client (repository) |
| Core modules | – | unchanged sample | unchanged sample |

What stayed the same across all three: the key is `(source system, source ID)`, never a prim path; the contract is declarative and validated; transient state lives in session layers and is never saved.

## What OpenUSD is not, here either

* **Not the BMS.** Values arrive through the service; the stage only reflects the latest one.
* **Not the historian.** "P-101's speed during the trip" is a query to the BMS history, by `fws-bms:device/2101` and a time range. The repository doesn't implement that lookup, as upstream.
* **Not the passport's only home.** Chapter 13 keeps passports as OpenUSD layers next to the scene, joined through `wilo_asset`. The same content can be served by an AAS server, and the store and its access rules belong to the manufacturer, not to the scene.

## Closing

A plant's digital twin is assembled, not authored: by the manufacturer, the planner, the drafter, commissioning and service, each in a layer of their own. Composable bindings add the one thing those layers don't have, live data, without asking any of them to change. The integration authored a single identity, and the binding held through a pump trip, a rename and a replacement.
