---
hide:
  - toc
---

# 12 · Connect event to stage

![Chapter 12 illustration](img/12.svg)

In the last chapter we got validated events flowing out of the edge. Now let's bring them onto the stage. When an event for `(print_farm, PRN-01)` arrives, it should reach `/World/Shopfloor/Printer_01`, and we also want to know what happens when the binding is gone.

**You start with:** `checkpoints/12/` (layers of 06) and the shop of chapter 11, running with `contracts/base_11`. **New:** [`scripts/live_state.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/live_state.py), a small OpenUSD client.

## Turn the envelope into a key

Our client never parses prim paths out of events. Instead, it normalizes the CloudEvents identity into a key:

| Event field | Value | Key part |
|---|---|---|
| `source` | `urn:example:source:print_farm` | strip the prefix → `print_farm` |
| `subject` | `PRN-01` | `PRN-01` |
| resource attributes `source.name` / `source.id` | same pair | cross-checked |

Then it looks the key up in the index of chapter 08 and writes `live:chamberTemperature` into the session layer, as in chapter 09:

```python title="scripts/live_state.py (excerpt)"
--8<-- "scripts/live_state.py:55:81"
```

## Run the client

Keep the shop of chapter 11 running (`run_live.py --contract contracts/base_11`). In a second terminal, let's start the OpenUSD client. It subscribes to the edge's stream like the monitor does:

```powershell
uv run scripts/live_state.py listen checkpoints/12/twin.usda --state .runtime/printer
```

The client reads `client.json` from the state folder, so it uses the sample's own reader credentials. For every event it prints the binding key, the value and the prim it wrote to:

```text
listening to http://127.0.0.1:9861/events
-- snapshot (initial), config revision 1
2026-12-11T21:22:37Z print_farm/PRN-01: printer.chamberTemperature=54.1 Cel -> /World/Shopfloor/Printer_01
2026-12-11T21:22:39Z print_farm/PRN-01: printer.chamberTemperature=54.2 Cel -> /World/Shopfloor/Printer_01
```

Now move `PRN-01`'s setpoint in the fleet manager to 65 °C and watch the value climb on `/World/Shopfloor/Printer_01`. Only `PRN-01` shows up: the rejected readings of `PRN-02` and `PRN-07` never reach the stream, so the client never sees them. Stop the client with Ctrl+C: it prints the composed state of the session layer. Add `--duration 30` to stop after 30 seconds, and `--snapshot out/ch12` to write the session state to files that usdview can open (`out/ch12/view.usda`).

**You should see** the value change on `/World/Shopfloor/Printer_01` while the persistent layers stay unchanged (asserted in [`validate_examples.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_examples.py)). The status light is still neutral grey: we'll add color in chapter 14.

??? example "Without the live apps: two recorded readings"

    ```powershell
    uv run scripts/offline_edge.py --contract contracts/base_11 --mapping contracts/adapters/print_farm.json `
        --input contracts/readings/ch12_54.jsonl --input contracts/readings/ch12_65.jsonl --output out/ch12_events.jsonl
    uv run scripts/live_state.py apply checkpoints/12/twin.usda out/ch12_events.jsonl
    ```

    (In bash, continue lines with `\` instead of the backtick.)

    ```text
    --8<-- "outputs/12_apply.txt"
    ```

## Remove the binding mid-stream

Now let's break things on purpose and mute the fleet binding layer mid-stream. We do this one from a file, because muting is something the client does, not the edge: `out/ch12_scenario.jsonl` (written by [`uv run scripts/make_events.py 12`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/make_events.py), together with `out/ch12_events.jsonl`) interleaves the events with two tutorial-only directives, `{"mute": "fleet_binding.usda"}` and `{"unmute": …}`. You can also add those lines to any events file yourself:

```text
--8<-- "outputs/12_scenario.txt"
```

Three things happen, in this order:

1. **Stale state is cleared explicitly.** After the mute, the client rebuilds its index, sees that `(print_farm, PRN-01)` no longer resolves, and removes the `live:` value it wrote. A value without a binding would be a lie about which printer it belongs to.
2. The next event is **UNMATCHED**. Nothing is guessed.
3. The event was still accepted and published by the service. The edge monitor, the console, dashboards and logs keep receiving it, because they do not depend on the OpenUSD binding.

Now let's route events ourselves. Pick an event and mute a binding layer to see where the reading ends up:

<div class="twin-widget" data-widget="resolver"></div>

*A browser simulation of the same logic, so you can explore it before running the scripts.*

## See how it composes

The event travels through the key and the index into the session layer. Muting the binding layer takes the key out of the index:

```mermaid
flowchart LR
  B["SSE event<br/>urn:example:source:print_farm · PRN-01"] --> K["key (print_farm, PRN-01)"]
  K --> I["index from composed sourceIds"]
  I --> P["/World/Shopfloor/Printer_01"]
  P --> S["session layer<br/>live:chamberTemperature"]:::new
  M["fleet_binding.usda muted"] -. removes key .-> I
  classDef new stroke:#d97706,stroke-width:3px
```

## Compare with the sample's Kit client

The Kit extension (not used here) shows gauges in its UI, marks authored IDs missing from the catalog as **UNMATCHED**, and rematches on scene or catalog changes. It can load our scene: start it with `--/exts/omni.example.reference_client/stageFile=<absolute path>/checkpoints/14/twin.usda` (see the sample's `KIT.md`). This was **not tested** for this tutorial.

No files changed in this chapter.

## Where we are

Live readings now land on the right prim, and they disappear cleanly when the binding goes away. The client just shows numbers, though. In the next chapter, let's decide, once and at the edge, when a temperature counts as too hot.

!!! question "Discussion"
    Clearing stale state is a choice. Name a situation where *keeping* the last value (marked stale) would be the better behavior.
