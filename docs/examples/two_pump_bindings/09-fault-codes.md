---
hide:
  - toc
---

# 09 · Fault codes: one meaning everywhere

![Chapter 09 illustration](img/09.svg)

!!! abstract "In the project: Facility operations · phase 4, Integrate"
    The people who answer the alarms write the catalogue that names them. They keep it in one place, so every screen they use says the same thing. See [who brings what](00-who-brings-what.md).

In the last chapter we saw who *decides* each alarm. An operator also needs to know what it *means*: a stable code, a severity, a sentence. If every client invented its own wording, the console, the dashboard and the 3D view would disagree. Let's give each alarm one meaning, delivered to every client.

**You start with:** chapter 08. **New:** the `fault_codes` key in `view.json` and `faults.py`.

## The fault-code table

`view.json` is the sample's presentation file. The repository adds two optional keys to it; here is the first:

```json title="$TP/examples/two_pump/view.json (fault_codes)"
--8<-- "two_pump_bindings/upstream/examples/two_pump/view.json:26:33"
```

| Code | Name | Severity | Decided by |
|---|---|---|---|
| F101 | PUMP_TRIP | alarm | BMS (`pump.trip`) |
| W201 | STANDBY_RUNNING | warning | BMS (`pump.standbyRunning`) |
| A301 | TCS_SUPPLY_HIGH | alarm | edge rule |

The table gives an alarm its **meaning, never its decision**. The repository's `config.py` rejects a fault code for a metric that has neither an edge rule nor a source alarm. Because `view.json` travels in the same snapshot as the catalog and the values, every client receives the same table at the same moment.

## Transitions, not snapshots

The sample's client keeps the **latest** value per device. That's right for a display, but it can skip a short alarm between two screen updates. The repository adds `Client.drain_samples()`, which hands over every accepted sample in order, and `faults.Tracker`, which turns them into transitions.

Let's run all 1200 BMS scans through the edge and the tracker:

```text
--8<-- "two_pump_bindings/outputs/09_transitions.txt"
```

That's the whole incident in four lines:

1. **180.52 s:** P-101 trips (F101).
2. **181.52 s:** one second later, the rack supply crosses 45 °C (A301).
3. **195.52 s:** after the 15 s standby delay, P-102 is running (W201, a warning, because there's no redundancy left).
4. **200.02 s:** the supply is back below 45 °C (A301 clears).

F101 and W201 stay active until the end of the replay: the trip is latched in the BMS, and P-102 keeps running.

## Try it yourself

```powershell
uv run scripts/pipeline.py transitions
```

## See how it fits

```mermaid
flowchart LR
  B["accepted samples<br/>(drain_samples)"] --> T["faults.Tracker"]
  V["view.json<br/>fault_codes"]:::new --> T
  T --> C["console"] & H["HTML"] & U["USD client"]
  classDef new stroke:#2563eb,stroke-width:3px
```

Each client runs its own tracker on its own stream. Chapter 11 shows that three independent processes print the same four transitions with the same event IDs.

## Where we are

Alarms now have one owner and one meaning. So far, though, everything has been text. Next, let's put the values and states onto the prims.

!!! question "Discussion"
    W201 is a *warning*, although nothing is wrong with P-102. What does that severity tell the operator that a plain "standby running = 1" display wouldn't?
