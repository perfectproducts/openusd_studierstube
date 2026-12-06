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

## Look at what the edge emits

Once a reading passes validation, the edge publishes a **CloudEvents 1.0** envelope. `source` is `urn:example:source:<system>`, `subject` is the source-issued ID, and `data` holds one **OTLP-shaped gauge** per metric. This is the sample's own profile `urn:example:composable:metrics:2`, a manually implemented subset, not an OpenTelemetry SDK.

??? example "The event for the 54 °C reading (offline stand-in, same envelope as the sample)"

    ```json
    --8<-- "outputs/11_event.txt"
    ```

Gauge semantics: a gauge is the latest value at a point in time, not a counter. Every event carries the observation time from the source.

The service fans events out over an **event bus**. Each reader gets a **Server-Sent Events** stream that starts with a **snapshot** (latest retained events + catalog + view) followed by live events, so a late joiner is immediately consistent.

## Send one accepted and one rejected reading

Now let's test the contract with a reading it should accept and one it should reject:

=== "With the reference sample"

    ```powershell
    # terminal 1: service with this contract (no simulator needed: 'serve', not 'demo')
    uv run python reference_sample/reference.py validate --config contracts/base_11
    uv run python reference_sample/reference.py serve --config contracts/base_11 --state .runtime/printer
    # terminal 2: an independent console reader
    uv run python reference_sample/reference.py console --state .runtime/printer
    # terminal 3: accepted, then rejected (PRN-07 is not declared)
    uv run python reference_sample/reference.py adapt --mapping contracts/adapters/print_farm.json --input contracts/readings/ch10_print_farm.jsonl --state .runtime/printer
    uv run python reference_sample/reference.py adapt --mapping contracts/adapters/print_farm.json --input contracts/readings/ch11_rejected.jsonl --state .runtime/printer
    ```

    **You should see** (from the sample's code; see the [validation report](validation.md) for what was run): `validate` prints `Valid event contract, rules, source IDs and view configurations`; the first `adapt` prints `{"accepted": true}` and the console shows the 54.0 Cel reading for `print_farm/PRN-01`; the second prints `Source record 1 rejected: HTTP Error 400: Bad Request`, followed by the command's usage text, and exits with code 2. That exit code is the rejection, not a mistake in the command.

=== "Offline stand-in"

    ```text
    --8<-- "outputs/11_rejected.txt"
    ```

    An undeclared **metric** fails the same way. The nozzle sensor of chapter 15 sent too early:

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
  B --> C1["console"]
  B --> C2["OpenUSD client (ch. 12)"]
  classDef new stroke:#2563eb,stroke-width:3px
```

All OpenUSD layers stay unchanged. The contract mentions no prim path.

## Where we are

We now have validated, public events for `(print_farm, PRN-01)` and a console that shows them. The stage doesn't know about them yet. In the next chapter, let's write a small OpenUSD client that connects these events to the printer prim.

!!! question "Discussion"
    The contract rejects `PRN-07`. Should a scene that contains a prim with `sourceIds.print_farm.id = PRN-07` be considered broken, or just unbound?
