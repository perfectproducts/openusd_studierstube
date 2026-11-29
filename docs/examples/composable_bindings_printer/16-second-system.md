# 16 · Second information system

![Chapter 16 illustration](img/16.svg)

**Question.** The ERP identity has been on the prim since chapter 05. What does it take to let ERP data flow?

**Start:** chapter 15. **New:** fragment `contracts/erp_16/`, mapping `contracts/adapters/erp.json`.

## The ERP fragment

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

This fragment brings its **own asset** `(erp, EQ-4711)` and therefore its own `bindings.json` entry. The sample requires a catalog label for every declared asset.

## What fits the sample, and what does not

The sample transports **numeric gauges** only. A purchase price of 4500 fits: a finite number with unit `EUR`. The unit is a declared label (at most 32 characters). The sample does not interpret currencies, so any conversion belongs in the ERP adapter. An **acquisition date** or a supplier name would need string or date values, which the v0.3.0 schemas do not support. They are deliberately left out rather than squeezed into a number.

Calling a purchase price "telemetry" is a stretch, and it is labeled as an illustration. The point is the identity mechanics, not ERP modelling.

```json title="contracts/readings/ch16_erp.jsonl (simulated ERP change record)"
--8<-- "contracts/readings/ch16_erp.jsonl"
```

```powershell
python $CB/reference.py configure --add contracts/erp_16 --state .runtime/printer
python $CB/reference.py adapt --mapping contracts/adapters/erp.json --input contracts/readings/ch16_erp.jsonl --state .runtime/printer
```

## Two systems, one prim

```text
--8<-- "outputs/16_apply.txt"
```

Fleet events (`urn:example:source:print_farm`, `PRN-01`) and the ERP event (`urn:example:source:erp`, `EQ-4711`) arrive independently and resolve to **the same prim**, because both IDs are composed on it (chapters 04 and 05). **Source ownership is preserved:** each value keeps its issuing system in the event, and neither system learns the other's ID.

**There is no cross-system lookup table in the client.** "PRN-01 is EQ-4711" is never written down anywhere except as two `sourceIds` entries on one prim, each owned by its integration.

## Composition

```mermaid
flowchart LR
  F["print_farm event · PRN-01"] --> I["index"]
  E["erp event · EQ-4711"]:::new --> I
  I --> P["/World/Factory/Printer_01<br/>sourceIds.print_farm · sourceIds.erp"]
  classDef new stroke:#2563eb,stroke-width:3px
```

**Unchanged:** `erp_binding.usda` (written in chapter 05, now used for the first time), every other layer, the fleet contract and adapter.

!!! question "Discussion"
    Muting `erp_binding.usda` would make ERP events unmatched in OpenUSD but still visible in the console. Is that the right failure mode for financial data?
