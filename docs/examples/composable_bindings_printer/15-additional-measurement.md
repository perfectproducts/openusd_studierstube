# 15 · Additional measurement

![Chapter 15 illustration](img/15.svg)

**Question.** The farm adds a nozzle sensor. Can we extend the contract without touching what already works?

**Start:** chapter 14 (base `base_14` active). **New:** fragment `contracts/nozzle_15/`, mapping `contracts/adapters/print_farm_nozzle.json`.

## A nonconflicting fragment

=== "events.json"

    ```json
    --8<-- "contracts/nozzle_15/events.json"
    ```

=== "rules.json"

    ```json
    --8<-- "contracts/nozzle_15/rules.json"
    ```

=== "view.json"

    ```json
    --8<-- "contracts/nozzle_15/view.json"
    ```

Why a **new event type**? The sample's additions are strictly additive: a fragment may add assets, events, catalog entries, displays and scene styling. Duplicate event types, metric names, display IDs or source/ID pairs are **rejected**; nothing is overridden. An existing event cannot gain a metric through a fragment, so the nozzle reading gets its own event type, `org.example.printfarm.nozzle.v1`. The fragment declares no assets, because `PRN-01` is already declared by the base. For the same reason it cannot add a second `scene` entry for `PRN-01`: that pair already has one.

The adapter needs a matching mapping, since one mapping produces one event type:

```json title="contracts/adapters/print_farm_nozzle.json"
--8<-- "contracts/adapters/print_farm_nozzle.json"
```

## Activate it

```powershell
python $CB/reference.py configure --status --state .runtime/printer            # before: additions []
python $CB/reference.py configure --add contracts/nozzle_15 --state .runtime/printer
python $CB/reference.py configure --status --state .runtime/printer            # after: additions [.../nozzle_15]
python $CB/reference.py adapt --mapping contracts/adapters/print_farm_nozzle.json --input contracts/readings/ch15_nozzle.jsonl --state .runtime/printer
```

**Before/after catalog** (what the sample's `compose()` should produce; `validate_contracts.py` prints it, see the [validation report](validation.md)):

| | Metrics | Bindings |
|---|---|---|
| before (`base_14`) | `printer.chamberTemperature` | `print_farm/PRN-01` |
| after (`+ nozzle_15`) | `printer.chamberTemperature`, `printer.nozzleTemperature` | `print_farm/PRN-01` |

Offline, the composed contract accepts the readings that chapter 11 rejected. The 245 °C reading is not an alarm; 255 °C is (> 250):

```text
--8<-- "outputs/15_apply.txt"
```

## Composition

```mermaid
flowchart LR
  B["base_14<br/>chamber · rule 60 · view"] --> M{{"configure --add<br/>validate · no override"}}
  N["nozzle_15 fragment<br/>new event type · rule 250 · display"]:::new --> M
  M --> C["composed revision"]
  classDef new stroke:#2563eb,stroke-width:3px
```

This is **not** an OpenUSD composition arc: there is no strength order, only validated union.

**Unchanged:** the fleet identity (`print_farm/PRN-01`), every OpenUSD layer, every base file. The OpenUSD client picks up the new metric without code changes (`live:nozzleTemperature`).

!!! question "Discussion"
    What would you have to do if the *threshold* of the chamber rule should differ per site? Is that a fragment, a base edit or something the sample does not support?
