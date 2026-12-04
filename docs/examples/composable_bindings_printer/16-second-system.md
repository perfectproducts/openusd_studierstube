---
hide:
  - toc
---

# 16 · Second information system

![Chapter 16 illustration](img/16.svg)

In the last chapter we extended the fleet manager's contract with a second metric. The ERP identity, however, has been on the prim since chapter 05 without any data behind it. Now let's see what it takes to let ERP data flow.

**You start with:** chapter 15. **New:** fragment `contracts/erp_16/`, mapping `contracts/adapters/erp.json`.

## Write the ERP fragment

=== "events.json"

    ```json
    --8<-- "contracts/erp_16/events.json"
    ```

=== "bindings.json"

    ```json
    --8<-- "contracts/erp_16/bindings.json"
    ```

=== "view.json"

    ```json
    --8<-- "contracts/erp_16/view.json"
    ```

=== "rules.json"

    ```json
    --8<-- "contracts/erp_16/rules.json"
    ```

Unlike the nozzle fragment, this one brings its **own asset** `(erp, EQ-4711)` and therefore its own `bindings.json` entry. The sample requires a catalog label for every declared asset.

## Decide what fits the sample, and what does not

Before we send anything, let's be honest about what the sample can carry. It transports **numeric gauges** only. A purchase price of 4500 fits: a finite number with unit `EUR`. The unit is a declared label (at most 32 characters). The sample does not interpret currencies, so any conversion belongs in the ERP adapter. An **acquisition date** or a supplier name would need string or date values, which the v0.3.0 schemas do not support. We deliberately leave them out rather than squeeze them into a number.

Calling a purchase price "telemetry" is a stretch, and it is labeled as an illustration. The point is the identity mechanics, not ERP modelling.

## Send an ERP record

Here is the simulated change record we'll send:

```json title="contracts/readings/ch16_erp.jsonl (simulated ERP change record)"
--8<-- "contracts/readings/ch16_erp.jsonl"
```

Let's add the fragment and run it through the ERP mapping:

```powershell
uv run python reference_sample/reference.py configure --add contracts/erp_16 --state .runtime/printer
uv run python reference_sample/reference.py adapt --mapping contracts/adapters/erp.json --input contracts/readings/ch16_erp.jsonl --state .runtime/printer
```

## Watch two systems land on one prim

Offline, let's build this chapter's events with the edge stand-in and apply them. `make_events.py` prints the `offline_edge.py` commands it runs. For chapter 16 it chains the last chamber reading, the nozzle readings and the ERP record into one stream.

```powershell
uv run scripts/make_events.py 16
uv run scripts/live_state.py apply checkpoints/16/twin.usda out/ch16_events.jsonl --view contracts/base_14/view.json
```


```text
--8<-- "outputs/16_apply.txt"
```

Fleet events (`urn:example:source:print_farm`, `PRN-01`) and the ERP event (`urn:example:source:erp`, `EQ-4711`) arrive independently and resolve to **the same prim**, because both IDs are composed on it (chapters 04 and 05). **Source ownership is preserved:** each value keeps its issuing system in the event, and neither system learns the other's ID.

**There is no cross-system lookup table in the client.** "PRN-01 is EQ-4711" is never written down anywhere except as two `sourceIds` entries on one prim, each owned by its integration.

## See how it composes

Both event streams go through the same index and end up on the same prim:

```mermaid
flowchart LR
  F["print_farm event · PRN-01"] --> I["index"]
  E["erp event · EQ-4711"]:::new --> I
  I --> P["/World/Shopfloor/Printer_01<br/>sourceIds.print_farm · sourceIds.erp"]
  classDef new stroke:#2563eb,stroke-width:3px
```

**Unchanged:** `erp_binding.usda` (written in chapter 05, now used for the first time), every other layer, the fleet contract and adapter.

## Where we are

Our printer now receives data from two independent systems, and the only thing connecting them is the composed prim. Now that we can add metrics and systems, let's add something bigger: a second physical printer of the same model.

!!! question "Discussion"
    Muting `erp_binding.usda` would make ERP events unmatched in OpenUSD but still visible in the console. Is that the right failure mode for financial data?
