---
hide:
  - toc
---

# Publish once, consume many: a dashboard and a historian

In [the Part 2 intro](part2.md#a-star-not-a-web) we drew a star: sources on one side, the edge in the middle, and on the other side several consumers, each of them connected once. So far we have built only one consumer, the OpenUSD client. Now let's add the other two from the picture, a **dashboard** and a **historian**, and check that the star keeps its promise: three consumers, no new integration with the fleet manager, and the same meaning everywhere.

**You start with:** chapter 14, plus the second printer of chapter 17 (`contracts/base_17`). **New:** `scripts/dashboard.py`, `scripts/historian.py`, and one simulated shift of readings, `contracts/readings/shift_print_farm.jsonl`.

## One shift of readings

A handful of readings is not much of a history, so let's simulate a whole shift: both printers, a chamber reading every 10 minutes from 06:00 to 18:00 on 26 November. Around 14:30 the extraction above printer 1 falters and its chamber heats up past 60 °C. Printer 2 is idle over lunch, and its chamber cools down. All values are **simulated**.

```powershell
uv run scripts/make_events.py shift
```

This writes the 146 native records and runs them through the offline edge with the chapter 17 contract, into `out/shift_events.jsonl`. With the service running, send them with `reference.py adapt` instead, as in chapter 11. The edge doesn't care whether a record is one of four or one of 146.

## What each consumer knows

The three consumers read the same events. What they need besides the events is very little, and none of them needs another consumer:

| Consumer | Reads | Also needs | Knows nothing about |
|---|---|---|---|
| OpenUSD client (`live_state.py`) | public events | the stage, `view.json` | dashboards, history |
| Dashboard (`dashboard.py`) | public events | `view.json` | OpenUSD, prim paths, thresholds |
| Historian (`historian.py`) | public events | a SQLite file | OpenUSD, `view.json`, thresholds |

All three decode events with the same small module, [`scripts/eventlib.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/eventlib.py), which knows the public event format and nothing else. It doesn't even import OpenUSD.

**No consumer decides an alarm.** The dashboard's red badge, the historian's `ALARM` and the OpenUSD client's red status light all come from the alarm gauge that the edge attached to the reading (chapter 13).

## The historian

The historian files every reading under its binding key, `(print_farm, PRN-01)`, with the edge's alarm decision, in a SQLite table:

```python title="scripts/historian.py (excerpt)"
--8<-- "scripts/historian.py:schema"
```

The occurrence ID (`event_id`, the `reading` field of the native record) is part of the key. An event that arrives twice, after a reconnect or a replay, is stored once:

```text
--8<-- "outputs/consumers_record.txt"
```

```text
--8<-- "outputs/consumers_record_again.txt"
```

Now we can answer the question from the discussion of [chapter 09](09-session-state.md): *what was the temperature at 14:32?* The session layer can't answer it, because live values are never saved. The historian can:

```text
--8<-- "outputs/consumers_at.txt"
```

The answer says which reading it is based on and how old that reading was, rather than pretending there was a reading at 14:32. A whole afternoon, and when the alarm was on:

```text
--8<-- "outputs/consumers_range.txt"
```

## The dashboard

The dashboard shows the latest reading per binding key, its alarm decision, a chart of the readings over time, and the colour that `view.json` assigns. Here is the shift as of 14:30:

```powershell
uv run scripts/dashboard.py render out/shift_events.jsonl --view contracts/base_17/view.json --until 2026-11-26T14:30:00Z
```

![The dashboard at 14:30: PRN-01 at 63.5 °C with a red ALARM badge, a red colour swatch and the alarm period shaded in its chart; PRN-02 at 42.1 °C, ok, with a blue swatch and its lunchtime dip](img/dashboard_1430.png)

In the chart, the red dots are the readings the edge flagged as alarms, and the shaded band is the period they cover. There is no threshold line: the dashboard doesn't know the threshold, it shows the edge's decisions. The colour swatch next to each name is the same gradient the OpenUSD client uses for the status light, from the same `view.json`. To watch it update, serve it as a live page and replay the shift, two readings per second:

```powershell
uv run scripts/dashboard.py serve --events out/shift_events.jsonl --view contracts/base_17/view.json
```

Then open <http://127.0.0.1:8050>.

## The same moment, three times

Let's give the OpenUSD client the same shift up to 14:30, and look at the printers in the room:

```powershell
uv run scripts/live_state.py apply checkpoints/17/twin.usda out/shift_1430.jsonl --view contracts/base_17/view.json --snapshot out/shift_snapshot
```

??? example "Output (the last lines show the composed state)"

    ```text
    --8<-- "outputs/consumers_apply.txt"
    ```

![The two printers at 14:30, rendered with ovrtx: printer 1 with a red status light, printer 2 with a blue one](img/render_consumers_1430.png)

Three consumers, built independently, show the same thing at 14:30: printer 1 at 63.5 °C in alarm, printer 2 at 42.1 °C and fine. The dashboard, the historian and the 3D view agree because none of them decided anything. They only show what the edge decided once.

## Try it yourself

Offline, as above. With the reference sample's service (chapter 11), run each consumer in its own terminal, next to the OpenUSD client, and then send the shift:

```powershell
# terminal 1: the service with the chapter 17 contract
uv run python reference_sample/reference.py serve --config contracts/base_17 --state .runtime/printer
# terminals 2-4: three independent consumers of the same stream
uv run scripts/live_state.py listen checkpoints/17/twin.usda --state .runtime/printer --duration 60
uv run scripts/dashboard.py serve --state .runtime/printer --view contracts/base_17/view.json
uv run scripts/historian.py listen --state .runtime/printer --duration 60
# terminal 5: the fleet manager's records
uv run python reference_sample/reference.py adapt --mapping contracts/adapters/print_farm.json --input contracts/readings/shift_print_farm.jsonl --state .runtime/printer
```

**You should see** the dashboard count up to 146 events, and afterwards `historian.py at print_farm PRN-01 printer.chamberTemperature 2026-11-26T14:32:00Z` give the same answer as offline. Adding the dashboard and the historian didn't touch the fleet manager, the adapter, the contract or the OpenUSD client.

## Where we are

We have built the star from the Part 2 intro: one source, one edge, three consumers, and one meaning. Each new consumer was one subscription, not a new integration. The historian also answers the question chapter 09 left open: history belongs to a store that records the events, not to OpenUSD. Next, in Part 3, let's grow the shop the same way: a second metric, a second system and a second printer, each as new files next to the existing ones.

!!! question "Discussion"
    The historian stores readings by binding key, not by prim path. A year from now, `Printer_01` has been moved to another hall and renamed. Can you still find its readings from today? What would break if the historian had stored prim paths instead?
