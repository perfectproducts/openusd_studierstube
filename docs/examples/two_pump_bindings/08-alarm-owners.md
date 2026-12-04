---
hide:
  - toc
---

# 08 · Who decides an alarm

![Chapter 08 illustration](img/08.svg)

!!! abstract "In the project: BMS integrator and facility operations · phases 3 and 4"
    The BMS integrator built the trip and standby logic during commissioning. Operations sets the 45 °C supply limit because it is accountable for the racks. Each alarm has one owner, agreed before go-live. See [who brings what](00-who-brings-what.md).

In the last chapter the adapter turned BMS points into requests, some of them with alarm decisions attached. The edge also has a rule of its own. Let's make sure every alarm has exactly one owner, and that every consumer can see who it was.

**You start with:** chapter 07. **New:** nothing; we look at the edge's output.

## Two kinds of alarm, one envelope

| Alarm | Decided by | Declared in |
|---|---|---|
| `pump.trip` | the BMS (fault input of the pump) | `events.json`: `"alarm": "source"` |
| `pump.standbyRunning` | the BMS (P-102 running) | `events.json`: `"alarm": "source"` |
| `cdu.tcsSupplyTemperature` | the edge | `rules.json`: `> 318.15` |

The sample enforces that a metric has at most one owner. A metric with `"alarm": "source"` cannot also have a rule; the configuration is rejected.

## The edge's alarm gauges

At t = 190 s, ten seconds after the trip, the CDU event carries an alarm gauge that the **edge** computed:

```text
--8<-- "two_pump_bindings/outputs/08_cdu_alarm.txt"
```

`rule: above`, `threshold: 318.15`, value 1: the supply is at 325.05 K, 51.9 °C.

The P-101 event at the same moment carries two gauges that the **BMS** decided. The edge forwarded them without evaluating anything:

```text
--8<-- "two_pump_bindings/outputs/08_pump_alarms.txt"
```

`rule: source`, `owner: bms`. Trip is 1; standby-running is 0, because on P-101 that point is a constant.

Both kinds use the same OTLP-shaped gauge (`<metric>.alarm`, unit `1`), so a consumer reads them the same way. Only the provenance attributes differ.

## Try it yourself

```powershell
uv run scripts/pipeline.py event --t 190 --device fws-bms:device/3001
uv run scripts/pipeline.py event --t 190 --device fws-bms:device/2101
```

`pipeline.py event` calls the repository's `Edge.transform()` directly, the same function the service runs on every `/ingest`.

## See how it decides

```mermaid
flowchart LR
  P["pump request<br/>alarms: trip, standbyRunning"] --> E{"edge"}
  C["CDU request<br/>no alarms"] --> E
  E -- "rule: source, owner: bms" --> G1["pump.trip.alarm"]
  E -- "rule: above, 318.15" --> G2["cdu.tcsSupplyTemperature.alarm"]:::new
  classDef new stroke:#2563eb,stroke-width:3px
```

## Where we are

Every alarm has one owner, and its provenance travels with it. What an alarm *means* (a code, a severity, a sentence for the operator) isn't in the event yet. That's next.

!!! question "Discussion"
    The pump trip could also be computed at the edge, for example as "speed dropped below 100 rpm while commanded on". Why is it better to take the BMS fault input here?
