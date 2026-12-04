---
hide:
  - toc
---

# 11 · Watch a pump trip

![Chapter 11 illustration](img/11.svg)

!!! abstract "In the project: Facility operations, with the BMS · phase 5, Operate"
    Go-live is behind us. This is the plant in operation, and the incident every earlier hand-off was preparing for: each party's piece now has to work together, live. See [who brings what](00-who-brings-what.md).

So far we've called the pieces in-process, one at a time. Now let's run them the way they're meant to run: as separate processes that share nothing but the service's address and a token. One replays the BMS, two consume, and we watch P-101 trip.

**You start with:** `checkpoints/11/two_pump_bindings.usda` and `$TP`. **New:** nothing; this chapter is a run.

## Start the processes

One terminal each, from `examples/two_pump_bindings` (`$TP` is the repository checkout):

```powershell
# 1 · service (edge + event bus) and the BMS replay, 600 s at 30x
uv run python $TP/reference.py demo --no-console --speed 30 --state out/live/state --port 9881
# 2 · fault transitions only
uv run python $TP/reference.py console --transitions --state out/live/state
# 3 · the headless USD client, on this tutorial's scene
uv run python $TP/reference.py usd --stage checkpoints/11/two_pump_bindings.usda --usd-out out/live/usd --state out/live/state
# optional 4 · the HTML dashboard on http://127.0.0.1:9871/
uv run python $TP/reference.py html --state out/live/state
```

Or let one script start 1–3 for you and collect their logs:

```powershell
uv run scripts/live_run.py --speed 30
```

Start the clients before or after the replay: a late joiner receives the retained latest state in its first snapshot.

## What we saw

This is a real run, captured by `scripts/capture_outputs.py`:

```text
--8<-- "two_pump_bindings/outputs/11_live.txt"
```

What to look for:

* **The service** replayed 1200 scans from the committed `sim/out/results.csv`, then kept serving the retained state.
* **The console and the USD client agree exactly.** They are independent processes with their own `Client`, their own SSE stream and their own `faults.Tracker`, yet they print the same four transitions with the **same event IDs**. An eight-character run ID is followed by the device and the CSV time. Neither of them evaluated an alarm.
* **The USD client bound our scene by source ID:** three identities, four placements, counted once. It never saw a prim path in any configuration.
* **Its colors** for F101 went to both placements of P-101, the 3D pump and the P&ID symbol.
* **At the end**, P-101 stands still, P-102 runs at 3150 rpm, and the TCS supply is back at 315.15 K (42 °C). The client wrote some 1300 values (the exact count depends on how snapshots coalesce in a given run), all into its session sublayer, and exported them to `out/live/usd/` for usdview. No scene file changed.

The timestamps are the replay's wall clock (start + t / 30). The CSV time is kept at the end of each event ID, which is how you can read the incident timeline straight off the log.

Ten seconds after the trip, this is what the USD client's state looks like on the scene. P-101 is red, and P-102 is still green, because its standby start comes at 195.52 s:

![t = 190 s: P-101 red after its trip, P-102 not yet running](img/render_10_t190_pumps.png)

*Rendered with a local ovrtx render service by `scripts/render_scenes.py`, from the session layers that `UsdBindings` writes at t = 190 s.*

## The timeline

| CSV time | Event | Who decided | Code |
|---|---|---|---|
| 60 s | IT load steps from 40 % to 100 % | – | – |
| 180.52 s | P-101 trips | BMS fault input | F101 alarm |
| 181.52 s | TCS supply > 45 °C | edge rule | A301 alarm |
| 195.52 s | P-102 running after the 15 s standby delay | BMS | W201 warning |
| 196 s | TCS supply peaks at 53.7 °C | – | – |
| 200.02 s | TCS supply < 45 °C | edge rule | A301 clears |

## See how it runs

```mermaid
flowchart LR
  CSV["results.csv"] --> R["process 1b · BMS replay"]
  R -- "POST /ingest" --> S["process 1 · service<br/>edge + bus"]
  S -- "SSE /events" --> C["process 2 · console"]
  S -- "SSE /events" --> U["process 3 · USD client"]:::new
  S -- "SSE /events" --> H["process 4 · HTML"]
  U --> L["session sublayers on<br/>two_pump_bindings.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

## Where we are

The incident played out across four processes, and every consumer told the same story. One question remains: how robust is the binding when the scene itself changes? Let's rename a pump, count it twice, and replace it.

!!! question "Discussion"
    The USD client's timestamps are replay wall-clock times, not the BMS's original times. For a post-incident review, which system should you query, and with which key?
