---
hide:
  - toc
---

# Publish once, consume many: a dashboard and a historian

In [the Part 2 intro](part2.md#a-star-not-a-web) we drew a star: sources on one side, the edge in the middle, and on the other side several consumers, each of them connected once. So far we have built only one consumer, the OpenUSD client. Now let's add the other two from the picture, a **dashboard** and a **historian**, and check that the star keeps its promise: three consumers, no new integration with the fleet manager, and the same meaning everywhere.

**You start with:** chapter 14, plus the second printer of chapter 17 (`contracts/base_17`). **New:** [`scripts/dashboard.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/dashboard.py), [`scripts/historian.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/historian.py), and one simulated shift of readings, [`contracts/readings/shift_print_farm.jsonl`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/contracts/readings/shift_print_farm.jsonl).

## One shift of readings

A handful of readings is not much of a history, so let's simulate a whole shift: both printers, a chamber reading every 10 minutes from 06:00 to 18:00 on 26 November. Around 14:30 the extraction above printer 1 falters and its chamber heats up past 60 °C. Printer 2 is idle over lunch, and its chamber cools down. All values are **simulated**.

```powershell
uv run scripts/make_events.py shift
```

This writes the 146 native records and runs them through the offline edge with the chapter 17 contract, into `out/shift_events.jsonl`. A recorded shift lets us look back at a whole day at once; [at the end of this page](#try-it-yourself-three-consumers-on-the-live-shop) we run the same consumers on the live shop. The edge doesn't care whether a record comes from the fleet manager this second or from a file of 146.

## What each consumer knows

The three consumers read the same events. What they need besides the events is very little, and none of them needs another consumer:

| Consumer | Reads | Also needs | Knows nothing about |
|---|---|---|---|
| OpenUSD client ([`live_state.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/live_state.py)) | public events | the stage, `view.json` | dashboards, history |
| Dashboard ([`dashboard.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/dashboard.py)) | public events, or the historian's file for playback | `view.json` | OpenUSD, prim paths, thresholds |
| Historian ([`historian.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/historian.py)) | public events | a SQLite file | OpenUSD, `view.json`, thresholds |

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

## Play back the history

The live dashboard forgets what scrolled by. The historian doesn't, so let's put the two together: in **history mode** the dashboard reads the historian's SQLite file instead of events, and shows the same cards and charts as they were at any recorded moment, with the recorded readings listed below:

```powershell
uv run scripts/dashboard.py history --view contracts/base_17/view.json
```

Then open <http://127.0.0.1:8051>. Drag the timeline, step from one recorded moment to the next, or press **Play** and watch the afternoon unfold: PRN-02 cooling down over lunch, PRN-01 heating up past 60 °C around 14:20. Click a row in the table to jump to that reading.

![The history player at 14:30: a timeline with play and step buttons, the two printer cards as they were at that moment, and below them the recorded readings, newest first, the two at 14:30 highlighted](img/history_1430.png)

Nothing in the picture is recomputed. Each value, alarm badge and text attribute is a row the historian stored, so the playback shows what the edge decided at the time, even if a rule has changed since. That's the difference between a history and a re-simulation. Because the player only reads the file, it can run while the historian is still recording: reload the page to see the new readings.

## Let the slider drive the 3D view

The dashboard is not the only consumer that should be able to look back. The historian can turn its rows into public events again, one per occurrence ID:

```powershell
uv run scripts/historian.py replay --until 2026-11-26T14:30:00Z --output out/replay_1430.jsonl
uv run scripts/live_state.py apply checkpoints/17/twin.usda out/replay_1430.jsonl --view contracts/base_17/view.json
```

The OpenUSD client ends up in exactly the state the live events of chapter 17 gave it: printer 1 at 63.5 °C with a red light. A rebuilt event carries what the historian kept: the binding key, the values with their units and text attributes, and the edge's alarm decisions. Its type, `org.example.historian.replay.v1`, says that it is a replay and not the original. It keeps the original occurrence ID, so recording a replay again adds nothing.

??? note "How the historian rebuilds an event"

    ```python title="scripts/historian.py (excerpt)"
    --8<-- "scripts/historian.py:rebuild"
    ```

The history player goes one step further: it publishes its position as a stream, in the same format as the reference service, and writes a `client.json` into `.runtime/history`, as the service does into its `--state` folder. Every client of the service can follow it without any change: [`live_state.py listen ... --state .runtime/history`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/live_state.py) does, for example. To *see* it, let's use a small live viewer, [`ovui_viewer/viewer.py`](https://github.com/perfectproducts/openusd_studierstube/tree/main/examples/composable_bindings_printer/ovui_viewer). It renders the twin with NVIDIA's RTX renderer ovrtx in an ovui window. It needs an NVIDIA RTX GPU and its own Python environment, see its README:

```powershell
# once: the viewer's environment
uv venv .venv-viewer --python 3.12
uv pip install --python .venv-viewer/Scripts/python.exe -r ovui_viewer/requirements.txt
# terminal 1: the history player
uv run scripts/dashboard.py history --view contracts/base_17/view.json
# terminal 2: the viewer, following the player
.venv-viewer/Scripts/python ovui_viewer/viewer.py checkpoints/17/twin.usda --state .runtime/history
```

Now drag the slider in the browser, or press **Play**: the status lights in the viewer follow, from blue over lunch to red at 14:20, and the sidebar lists each printer's latest values, alarms and text attributes. To look around, drag in the picture: left button to orbit around the printers, middle button to pan, right button or the wheel to zoom; **reset view** goes back to the room's camera. The room is lit for a darker look, so the viewer adds a dome light of its own, with the environment texture that ships with ovrtx; the **light** slider sets its intensity. With `--state .runtime/printer` the same viewer follows the reference sample's service instead.

![The live viewer at 14:30: the shop floor rendered with ovrtx, printer 1 with a red status light, printer 2 with a blue one; on the right, a card per printer with its binding keys, chamber temperature and alarm state](img/viewer_1430.png)

The viewer is one more consumer, built like the others: it decides nothing. The colour rule is the same function the OpenUSD client uses (`eventlib.status_color`, from `view.json`), and the status lights change through live attribute writes to the renderer, not by editing USD: the twin's files stay as they are. The same goes for the camera and the light: you look through a viewer camera that starts where the room's camera is, the dome light is the viewer's own, and moving or dimming them are live writes. The viewer doesn't even load OpenUSD itself, because ovrtx brings its own USD build. It asks [`scripts/binding_index.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/binding_index.py) once which prim carries which source ID, the composed `sourceIds` of chapter 08.

How does a client cope with time running backwards? The player sends two kinds of packets, like the reference service:

| You… | The player sends | The client |
|---|---|---|
| connect | a **snapshot**: the newest event per binding key at the current moment | applies it |
| step or play forward | the readings in between, as **events** | applies them on top |
| go back, or jump | a new **snapshot** | **replaces** its state: drops every value it wrote, then applies the snapshot |

The replacing is new in this chapter, and it's right for the reference service too: a snapshot is the complete state, so a value that isn't in it must go. Without it, jumping back from 09:12 to 09:06 in chapter 16 would leave the new PETG-CF spool on the printer, although at 09:06 the old PLA spool was still loaded.

Notice what we did *not* do: the 3D view never reads the historian's file, and the historian knows nothing about OpenUSD. The player is just another source of public events, so the star keeps its shape.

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

## Try it yourself: three consumers on the live shop

Now let's do it live. Start the shop with the chapter 17 contract, so that the edge accepts both printers, and then each consumer in its own terminal. None of them knows the others are there:

```powershell
# terminal 1: the shop, with both printers in the contract (Windows: live_all.bat base_17)
uv run scripts/run_live.py --contract contracts/base_17 --open
# terminals 2-4: three independent consumers of the same stream
uv run scripts/live_state.py listen checkpoints/17/twin.usda --state .runtime/printer
uv run scripts/dashboard.py serve --state .runtime/printer --view contracts/base_17/view.json
uv run scripts/historian.py --db out/live.sqlite listen --state .runtime/printer
```

Open the dashboard at <http://127.0.0.1:8050>, next to the fleet manager and the edge monitor. With the live viewer (`live_3d.bat`, or `.venv-viewer/Scripts/python ovui_viewer/viewer.py checkpoints/17/twin.usda --state .runtime/printer`) there's a fourth. Now play with the fleet manager: give printer 1 a heat spike, let printer 2 cool down by switching off **Printing**. **You should see** all of them change within a reading: the dashboard's card turns red with an **ALARM** badge, the monitor shows *alarm: above 60*, the client prints `ALARM`, and in the viewer the light on printer 1 turns red. The historian files every reading; stop it with Ctrl+C after a while, and ask it about a moment in between:

```powershell
uv run scripts/historian.py --db out/live.sqlite range print_farm PRN-01 printer.chamberTemperature 2026-12-11T00:00:00Z 2026-12-31T00:00:00Z
```

(Use today's date.) Or play your own session back, in the history player from above: `uv run scripts/dashboard.py history --db out/live.sqlite --view contracts/base_17/view.json`. We gave the historian its own file, `out/live.sqlite`, so that your live readings don't mix with the recorded shift of 26 November.

Adding the dashboard and the historian didn't touch the fleet manager, the adapter, the contract or the OpenUSD client.

## Where we are

We have built the star from the Part 2 intro: one source, one edge, three consumers, and one meaning. Each new consumer was one subscription, not a new integration. The historian also answers the question chapter 09 left open: history belongs to a store that records the events, not to OpenUSD. Next, in Part 3, let's grow the shop the same way: a second metric, a second system and a second printer, each as new files next to the existing ones.

!!! question "Discussion"
    The historian stores readings by binding key, not by prim path. A year from now, `Printer_01` has been moved to another hall and renamed. Can you still find its readings from today? What would break if the historian had stored prim paths instead?
