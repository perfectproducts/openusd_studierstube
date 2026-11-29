# 12 · Connect event to stage

![Chapter 12 illustration](img/12.svg)

**Question.** An event for `(print_farm, PRN-01)` arrives. How does it reach `/World/Factory/Printer_01`, and what happens when the binding is gone?

**Start:** `checkpoints/12/` (layers of 06) and `contracts/base_11`. **New:** `scripts/live_state.py`, a small OpenUSD client.

## From envelope to key

The client never parses prim paths out of events. It normalizes the CloudEvents identity into a key:

| Event field | Value | Key part |
|---|---|---|
| `source` | `urn:example:source:print_farm` | strip the prefix → `print_farm` |
| `subject` | `PRN-01` | `PRN-01` |
| resource attributes `source.name` / `source.id` | same pair | cross-checked |

Then it looks the key up in the index of chapter 08 and writes `live:chamberTemperature` into the session layer, as in chapter 09:

```python title="scripts/live_state.py (excerpt)"
--8<-- "scripts/live_state.py:55:81"
```

## Run it

=== "With the reference sample"

    Keep the service from chapter 11 running, then:

    ```powershell
    # terminal A: the OpenUSD client subscribes to the SSE stream
    uv run scripts/live_state.py listen checkpoints/12/twin.usda --state .runtime/printer --duration 60
    # terminal B: two simulated readings
    python $CB/reference.py adapt --mapping contracts/adapters/print_farm.json --input contracts/readings/ch12_54.jsonl --state .runtime/printer
    python $CB/reference.py adapt --mapping contracts/adapters/print_farm.json --input contracts/readings/ch12_65.jsonl --state .runtime/printer
    ```

    The client reads `client.json` from the state folder, so it uses the sample's own reader credentials. Add `--snapshot out/ch12` to write the session state to files that usdview can open (`out/ch12/view.usda`).

=== "Offline"

    ```powershell
    uv run scripts/offline_edge.py --contract contracts/base_11 --mapping contracts/adapters/print_farm.json `
        --input contracts/readings/ch12_54.jsonl --input contracts/readings/ch12_65.jsonl --output out/ch12_events.jsonl
    uv run scripts/live_state.py apply checkpoints/12/twin.usda out/ch12_events.jsonl
    ```

    (In bash, continue lines with `\` instead of the backtick.)

    ```text
    --8<-- "outputs/12_apply.txt"
    ```

**Expected:** the value goes from 54 to 65 on `/World/Factory/Printer_01`, and the persistent layers stay unchanged (asserted in `validate_examples.py`). The status light is still neutral grey: color comes in chapter 14.

## When the binding disappears

Mute the fleet binding layer mid-stream. `out/ch12_scenario.jsonl` (written by `scripts/capture_outputs.py`) interleaves the events with two tutorial-only directives, `{"mute": "fleet_binding.usda"}` and `{"unmute": …}`. You can also add those lines to any events file yourself:

```text
--8<-- "outputs/12_scenario.txt"
```

Three things happen, in this order:

1. **Stale state is cleared explicitly.** After the mute, the client rebuilds its index, sees that `(print_farm, PRN-01)` no longer resolves, and removes the `live:` value it wrote. A value without a binding would be a lie about which printer it belongs to.
2. The next event is **UNMATCHED**. Nothing is guessed.
3. The event was still accepted and published by the service. Console, dashboards and logs keep receiving it, because they do not depend on the OpenUSD binding.

## Composition

```mermaid
flowchart LR
  B["SSE event<br/>urn:example:source:print_farm · PRN-01"] --> K["key (print_farm, PRN-01)"]
  K --> I["index from composed sourceIds"]
  I --> P["/World/Factory/Printer_01"]
  P --> S["session layer<br/>live:chamberTemperature"]:::new
  M["fleet_binding.usda muted"] -. removes key .-> I
  classDef new stroke:#d97706,stroke-width:3px
```

## How the sample's Kit client behaves

The Kit extension (not used here) shows gauges in its UI, marks authored IDs missing from the catalog as **UNMATCHED**, and rematches on scene or catalog changes. It can load our scene: start it with `--/exts/omni.example.reference_client/stageFile=<absolute path>/checkpoints/14/twin.usda` (see the sample's `KIT.md`). This was **not tested** for this tutorial.

**Unchanged:** all files.

!!! question "Discussion"
    Clearing stale state is a choice. Name a situation where *keeping* the last value (marked stale) would be the better behavior.
