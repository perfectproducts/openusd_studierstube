# 11 · Measurement contract

![Chapter 11 illustration](img/11.svg)

**Question.** Who decides which readings are acceptable? What exactly is a reading once it leaves the edge?

**Start:** chapter 10. **New:** `contracts/base_11/` (a complete base configuration of the reference sample).

## The minimal base contract

The reference sample's base configuration needs four files. Simulation is optional, and we have none: our data comes from an adapter. All four follow the sample's schemas (`config.py`, version 1):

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

**The shared keys** are the source ID (`print_farm` / `PRN-01`) and the metric name (`printer.chamberTemperature`). The same pair appears in the adapter, the contract, the catalog, the event and the USD `sourceIds`.

## What the edge emits: one public event

The edge validates the request against the contract and publishes a **CloudEvents 1.0** envelope. `source` is `urn:example:source:<system>`, `subject` is the source-issued ID, and `data` holds one **OTLP-shaped gauge** per metric. This is the sample's own profile `urn:example:composable:metrics:2`, a manually implemented subset, not an OpenTelemetry SDK.

??? example "The event for the 54 °C reading (offline stand-in, same envelope as the sample)"

    ```json
    --8<-- "outputs/11_event.txt"
    ```

Gauge semantics: a gauge is the latest value at a point in time, not a counter. Every event carries the observation time from the source.

The service fans events out over an **event bus**. Each reader gets a **Server-Sent Events** stream that starts with a **snapshot** (latest retained events + catalog + view) followed by live events, so a late joiner is immediately consistent.

## One accepted, one rejected reading

=== "With the reference sample"

    ```powershell
    # terminal 1: service with this contract (no simulator needed: 'serve', not 'demo')
    python $CB/reference.py validate --config contracts/base_11
    python $CB/reference.py serve --config contracts/base_11 --state .runtime/printer
    # terminal 2: an independent console reader
    python $CB/reference.py console --state .runtime/printer
    # terminal 3: accepted, then rejected (PRN-07 is not declared)
    python $CB/reference.py adapt --mapping contracts/adapters/print_farm.json --input contracts/readings/ch10_print_farm.jsonl --state .runtime/printer
    python $CB/reference.py adapt --mapping contracts/adapters/print_farm.json --input contracts/readings/ch11_rejected.jsonl --state .runtime/printer
    ```

    Expected from the sample's code (see the [validation report](validation.md) for what was actually run): `validate` prints `Valid event contract, rules, source IDs and view configurations`; the first `adapt` prints `{"accepted": true}` and the console shows the 54.0 Cel reading for `print_farm/PRN-01`; the second exits with `Source record 1 rejected: HTTP Error 400: Bad Request`.

=== "Offline stand-in"

    ```text
    --8<-- "outputs/11_rejected.txt"
    ```

    An undeclared **metric** fails the same way. The nozzle sensor of chapter 15 sent too early:

    ```text
    --8<-- "outputs/11_undeclared_metric.txt"
    ```

## Composition

```mermaid
flowchart LR
  A["adapter"] --> E["edge: validate against<br/>events.json · bindings.json"]:::new
  E -- accepted --> B["event bus / SSE<br/>snapshot + live"]
  E -- rejected --> X["HTTP 400"]
  B --> C1["console"]
  B --> C2["OpenUSD client (ch. 12)"]
  classDef new stroke:#2563eb,stroke-width:3px
```

**Unchanged:** all OpenUSD layers. The contract mentions no prim path.

!!! question "Discussion"
    The contract rejects `PRN-07`. Should a scene that contains a prim with `sourceIds.print_farm.id = PRN-07` be considered broken, or just unbound?
