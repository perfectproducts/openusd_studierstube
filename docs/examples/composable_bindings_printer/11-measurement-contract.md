---
hide:
  - toc
---

# 11 · Measurement contract

![Chapter 11 illustration](img/11.svg)

In the last chapter we turned a native fleet record into an ingestion request. Now let's decide who accepts it. We need a contract that says which readings are valid, and we need to see exactly what a reading looks like once it leaves the edge.

**You start with:** chapter 10. **New:** `contracts/base_11/` (a complete base configuration of the reference sample).

## Write the minimal base contract

The reference sample's base configuration needs four files. Simulation is optional, and we have none: our data comes from an adapter. All four follow the sample's schemas ([`config.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/reference_sample/source/composable_bindings/reference/config.py), version 1):

=== "events.json"

    ```json
    --8<-- "contracts/base_11/events.json"
    ```

    Declares the source system and its asset IDs, one event type, and one metric with unit `Cel` (UCUM-style degrees Celsius; the sample treats units as short strings and does not convert them).

=== "bindings.json"

    ```json
    --8<-- "contracts/base_11/bindings.json"
    ```

    The deployment catalog: existing `(source, id)` pairs and a label. It mints no IDs and has no aliases. Every contract asset needs exactly one entry.

=== "rules.json"

    ```json
    --8<-- "contracts/base_11/rules.json"
    ```

    Required, empty for now (chapter 13 adds a rule).

=== "view.json"

    ```json
    --8<-- "contracts/base_11/view.json"
    ```

    Required, with at least one display: a gauge from 0 to 100 °C. Presentation only.

Notice **the shared keys**: the source ID (`print_farm` / `PRN-01`) and the metric name (`printer.chamberTemperature`). The same pair appears in the adapter, the contract, the catalog, the event and the USD `sourceIds`.

## Start the edge with the contract

Let's check the contract, then start the whole shop again, this time with the edge service and `base_11` as its contract:

```powershell
uv run python reference_sample/reference.py validate --config contracts/base_11
uv run scripts/run_live.py --contract contracts/base_11 --open
```

`validate` prints `Valid event contract, rules, source IDs and view configurations`. On Windows, `live_edge.bat base_11` starts the edge on its own, and the other batch files of chapter 10 (without `--dry-run`) the rest.

## Watch accepted and rejected readings

Now the right-hand column of the edge monitor fills up:

![The edge monitor with base_11: PRN-01's readings published, PRN-02's and PRN-07's rejected with HTTP 400](img/live_monitor_11.jpg)

* `PRN-01`'s readings are **published**: the contract declares `(print_farm, PRN-01)`, the event type and the metric.
* `PRN-07`'s readings are **rejected** with HTTP 400. The contract doesn't declare this printer, so the edge refuses its readings, however valid they look. Our twin will never show the test printer, and nobody had to filter it out by hand.
* `PRN-02`'s readings are rejected too, for the same reason. It *is* our second shop-floor printer, but the contract doesn't know it yet. That changes in [chapter 17](17-second-printer.md), by changing the contract, not the fleet manager or the adapter.

The fleet manager's export log shows the same answers. The edge itself only answers `400 Invalid source event`. The reason under it, *print_farm/PRN-07 is not in the contract*, is the adapter's own reading of the contract the edge publishes on `/producer-config`, so the monitor labels it as such.

An undeclared **metric** fails the same way. In the fleet manager, tick **Export extruder data**: the printers now also report their nozzle temperature and spool, as a second kind of record. The edge rejects all of them, because the contract declares no extruder event type (*the contract declares no event type org.example.printfarm.extruder.v1*). We'll declare it in chapter 15. Untick the box again.

## Look at what the edge emits

Click a published row in the monitor to see the public event. The edge publishes a **CloudEvents 1.0** envelope. `source` is `urn:example:source:<system>`, `subject` is the source-issued ID, and `data` holds one **OTLP-shaped gauge** per metric. This is the sample's own profile `urn:example:composable:metrics:2`, a manually implemented subset, not an OpenTelemetry SDK.

??? example "The event for a 54 °C reading"

    ```json
    --8<-- "outputs/11_event.txt"
    ```

Gauge semantics: a gauge is the latest value at a point in time, not a counter. Every event carries the observation time from the source.

The service fans events out over an **event bus**. Each reader gets a **Server-Sent Events** stream that starts with a **snapshot** (latest retained events + catalog + view) followed by live events, so a late joiner is immediately consistent. Reload the edge monitor's page to see it: the snapshot shows up as a blue line, *edge snapshot (initial)*, and the latest state is there at once. The monitor is just one reader. The sample brings another one, a console client. Start it in a second terminal and watch it print the same events:

```powershell
uv run python reference_sample/reference.py console --state .runtime/printer
```

??? example "Without the live apps: accepted and rejected records from files"

    With only the edge service running (`live_edge.bat base_11`, or `reference.py serve --config contracts/base_11 --state .runtime/printer`), the sample's own adapter sends recorded records:

    ```powershell
    uv run python reference_sample/reference.py adapt --mapping contracts/adapters/print_farm.json --input contracts/readings/ch10_print_farm.jsonl --state .runtime/printer
    uv run python reference_sample/reference.py adapt --mapping contracts/adapters/print_farm.json --input contracts/readings/ch11_rejected.jsonl --state .runtime/printer
    ```

    The first prints `{"accepted": true}`; the second, with `PRN-07`, prints `Source record 1 rejected: HTTP Error 400: Bad Request`, followed by the command's usage text, and exits with code 2. That exit code is the rejection, not a mistake in the command. Without any service, the offline stand-in shows the same decisions:

    ```text
    --8<-- "outputs/11_rejected.txt"
    ```

    ```text
    --8<-- "outputs/11_undeclared_metric.txt"
    ```

## See how it composes

The edge now sits between the adapter and every reader, and only accepted readings reach the bus:

```mermaid
flowchart LR
  A["adapter"] --> E["edge service: validate against<br/>events.json · bindings.json"]:::new
  E -- accepted --> B["event bus / SSE<br/>snapshot + live"]
  E -- rejected --> X["HTTP 400"]
  B --> C1["edge monitor · console"]
  B --> C2["OpenUSD client (ch. 12)"]
  classDef new stroke:#2563eb,stroke-width:3px
```

All OpenUSD layers stay unchanged. The contract mentions no prim path.

## Where we are

We now have validated, public events for `(print_farm, PRN-01)`, and two readers that show them. The stage doesn't know about them yet. Leave the shop running. In the next chapter, let's write a small OpenUSD client that connects these events to the printer prim.

!!! question "Discussion"
    The contract rejects `PRN-07`. Should a scene that contains a prim with `sourceIds.print_farm.id = PRN-07` be considered broken, or just unbound?
