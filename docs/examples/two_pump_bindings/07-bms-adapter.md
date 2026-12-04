---
hide:
  - toc
---

# 07 · The BMS adapter

![Chapter 07 illustration](img/07.svg)

!!! abstract "In the project: BMS integrator's point list, read by the twin integrator's adapter · phases 3 and 4"
    Commissioning engineered the BMS points; the integrator only reads them. The adapter converts units at that boundary, so nobody downstream needs to know what the BMS sends. See [who brings what](00-who-brings-what.md).

In the last chapter we wrote down what the edge accepts. A real BMS doesn't speak that contract: it scans devices and reports **points**, BACnet-style objects such as `analog-input,1`, in its own units. Let's see how one BMS scan becomes three ingestion requests.

**You start with:** chapter 06. **New:** `bms_points.json` and the replay adapter `bms_replay.py`.

## Why not the sample's JSON adapter?

The sample's `json_source.py` maps field paths and nothing else: no expressions, no unit conversion. Its documentation says conversion and protocol decoding belong in the adapter. Our data needs both, so the repository adds a second adapter, `bms_replay.py`, that posts **the same ingestion contract**.

| | `json_source.py` (sample) | `bms_replay.py` (repository) |
|---|---|---|
| input | JSON Lines records | rows of the co-simulation `results.csv`, played like a field bus |
| mapping file | `adapter.json`: field paths | `bms_points.json`: a point list per device, one CSV column per point |
| units | must already match | converted here: m³/h × 16.67 → L/min, °C + 273.15 → K |
| alarms | a boolean field in the record | derived from points: trip = `alarm > 0.5`, standby running = `n2 > 1` |
| occurrence ID | from the record | `<run>:<device>:t=<csv time>` |
| time | from the record | replay clock: start + t / speed |

## The point list

```json title="$TP/examples/two_pump/bms_points.json"
--8<-- "two_pump_bindings/upstream/examples/two_pump/bms_points.json"
```

Each point reads exactly one CSV column **or** a constant, with optional `scale`, `offset`, or `above` (which turns a value into 0/1). Points listed under `alarms` become source-owned alarm decisions. A few details are worth noticing:

* P-101's `standbyRunning` is the constant 0, and P-102's `trip` is the constant 0. A real BMS would supply both as points; the co-simulation simply has no such columns.
* P-102's `standbyRunning` is derived from its own speed: running above 1 rpm.
* The CDU has no alarm points. Its alarm comes from the edge rule.

## One scan, three requests

At t = 150 s, before the trip, P-101 runs at full load:

```text
--8<-- "two_pump_bindings/outputs/07_scan.txt"
```

`scripts/pipeline.py scan` calls the repository's own `bms_replay.scan()` for each device. Only the event ID (prefixed `tutorial:`) and the fixed observation clock differ from a live replay. Check the conversions: flow 21.52 m³/h became 358.6 L/min; the TCS supply of 42.45 °C became 315.6 K.

Ten seconds after the trip, the alarm column is 1 and the pump has spun down:

??? example "The scan at t = 190 s"

    ```text
    --8<-- "two_pump_bindings/outputs/07_scan_190.txt"
    ```

**Acquire once.** Only this adapter reads the CSV. Every consumer downstream sees the converted, declared values, so nobody else has to know that the BMS reports m³/h.

## Try it yourself

```powershell
uv run scripts/pipeline.py scan --t 150
uv run scripts/pipeline.py scan --t 190
```

Swap the CSV for a real BACnet or Modbus connection, and only this adapter changes. The service, the contract and the clients stay as they are.

## See how it fits

```mermaid
flowchart LR
  CSV["results.csv row<br/>n1 · V1 · alarm · T_tcs_sup …"] --> A["bms_replay.scan()<br/>bms_points.json"]:::new
  A --> R1["request 2101<br/>pump.v1"]
  A --> R2["request 2102<br/>pump.v1"]
  A --> R3["request 3001<br/>cdu.v1"]
  R1 & R2 & R3 --> EDGE["edge"]
  classDef new stroke:#2563eb,stroke-width:3px
```

## Where we are

Every BMS scan becomes three requests in the contract's units. Two of them carry alarm decisions from the BMS. Next, let's see who decides which alarm, and how a consumer can tell.

!!! question "Discussion"
    The adapter derives "standby running" from P-102's speed. Is that a measurement or a decision? Who should own it in a real plant?
