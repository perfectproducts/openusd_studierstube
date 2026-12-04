---
hide:
  - toc
---

# 06 · The contract

![Chapter 06 illustration](img/06.svg)

!!! abstract "In the project: Twin integrator with the BMS integrator · phase 4, Integrate"
    Before any reading flows, both sides agree what may be sent: which devices, which metrics, in which units. The contract is that agreement, written down and validated on every reading. See [who brings what](00-who-brings-what.md).

In Part 1 the scene learned the BMS device IDs. Now let's look at the other side: the edge service, which accepts only readings that a contract declares. If you followed the printer tutorial, the file names are familiar. What's new is what goes in them.

**You start with:** `checkpoints/05/` (unchanged until chapter 12). **New:** the repository's `examples/two_pump/` configuration.

## The event contract

```json title="$TP/examples/two_pump/events.json"
--8<-- "two_pump_bindings/upstream/examples/two_pump/events.json"
```

* **One source, `bms`**, issuing three asset IDs. These are the same strings as `sourceIds.bms.id` in the scene.
* **Two event types.** The pumps and the CDU report different things, so they get different events: `org.aif.fws.pump.v1` for both pumps, `org.aif.fws.cdu.v1` for the CDU.
* **Units are AIF units:** L/min for flow, K for temperatures. The BMS sends m³/h and °C; chapter 07 shows where that is converted.
* `pump.trip` and `pump.standbyRunning` are declared `"alarm": "source"`. The BMS decides them, not the edge (chapter 08).

## The catalog

```json title="$TP/examples/two_pump/bindings.json"
--8<-- "two_pump_bindings/upstream/examples/two_pump/bindings.json"
```

Labels for the three existing `(source, id)` pairs. Like in the sample, this file mints no IDs and has no aliases. The labels are for people; the matching uses only the pair.

## The rule

```json title="$TP/examples/two_pump/rules.json"
--8<-- "two_pump_bindings/upstream/examples/two_pump/rules.json"
```

318.15 K is 45 °C, the supply limit for the racks. The comparison is strictly *above*, as in the sample.

## How it compares with the sample's examples

| File | `examples/default` | `examples/line_gateway` | `examples/two_pump` |
|---|---|---|---|
| events.json | 1 source, 3 assets, edge alarms | 1 asset, `"alarm": "source"` | 1 source `bms`, 3 assets, 2 event types; trip and standby are `"alarm": "source"` |
| rules.json | temperature > 100, pressure > 195 | empty | `cdu.tcsSupplyTemperature` > 318.15 K |
| bindings.json | in `config/` | in the example folder | in the example folder, 3 labels |
| data comes from | `simulation.json` | `adapter.json` + JSON records | `bms_points.json` + `results.csv` (new) |
| view.json | gauges, gradient colors | one gauge | gauges, state and gradient colors, plus `fault_codes` and `usd_attributes` (new) |

The contract is closest to `line_gateway` (an external source with its own alarm decisions, no simulator), promoted to a complete base configuration.

## Validate it

The repository's CLI is the sample's, so the same check applies:

```text
--8<-- "two_pump_bindings/outputs/06_validate.txt"
```

```powershell
uv run python $TP/reference.py validate --config $TP/examples/two_pump
```

## See how it fits

```mermaid
flowchart LR
  E["events.json<br/>bms · 3 assets · 2 event types"]:::new --> EDGE["edge"]
  R["rules.json<br/>TCS > 318.15 K"]:::new --> EDGE
  C["bindings.json<br/>3 labels"]:::new --> EDGE
  S["scene: sourceIds.bms.id"] -. "same (source, id)" .- C
  classDef new stroke:#2563eb,stroke-width:3px
```

The contract mentions no prim path. The only thing it shares with the scene is the `(source, id)` pair.

## Where we are

The edge knows what to accept. Nothing produces readings yet: the BMS speaks in points and columns, not in this contract. Next, let's look at the adapter that translates.

!!! question "Discussion"
    `pump.trip` has the unit `""`, and the CDU valve position has `"1"`. Both are dimensionless. Does the difference matter to any consumer you can think of?
