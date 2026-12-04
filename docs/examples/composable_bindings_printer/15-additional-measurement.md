---
hide:
  - toc
---

# 15 · Additional measurement

![Chapter 15 illustration](img/15.svg)

In the last chapter we finished the path from reading to color. Now the farm adds a nozzle sensor. Let's find out whether we can extend the contract without touching anything that already works.

**You start with:** chapter 14 (base `base_14` active). **New:** fragment `contracts/nozzle_15/`, mapping `contracts/adapters/print_farm_nozzle.json`.

## Write a nonconflicting fragment

Instead of editing the base, let's write a fragment next to it:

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

Why a **new event type**? The sample's additions are strictly additive: a fragment may add assets, events, catalog entries, displays and scene styling. Duplicate event types, metric names, display IDs or source/ID pairs are **rejected**; nothing is overridden. An existing event cannot gain a metric through a fragment, so we give the nozzle reading its own event type, `org.example.printfarm.nozzle.v1`. The fragment declares no assets, because `PRN-01` is already declared by the base. For the same reason it cannot add a second `scene` entry for `PRN-01`: that pair already has one.

## Add a matching adapter mapping

One mapping produces one event type, so the adapter needs a second mapping:

```json title="contracts/adapters/print_farm_nozzle.json"
--8<-- "contracts/adapters/print_farm_nozzle.json"
```

## Activate the fragment

Now let's add the fragment to the running configuration, checking the status before and after, and send the nozzle readings:

```powershell
uv run python reference_sample/reference.py configure --status --state .runtime/printer            # before: additions []
uv run python reference_sample/reference.py configure --add contracts/nozzle_15 --state .runtime/printer
uv run python reference_sample/reference.py configure --status --state .runtime/printer            # after: additions [.../nozzle_15]
uv run python reference_sample/reference.py adapt --mapping contracts/adapters/print_farm_nozzle.json --input contracts/readings/ch15_nozzle.jsonl --state .runtime/printer
```

**Before/after catalog** (what the sample's `compose()` should produce; `validate_contracts.py` prints it, see the [validation report](validation.md)):

| | Metrics | Bindings |
|---|---|---|
| before (`base_14`) | `printer.chamberTemperature` | `print_farm/PRN-01` |
| after (`+ nozzle_15`) | `printer.chamberTemperature`, `printer.nozzleTemperature` | `print_farm/PRN-01` |

Offline, the composed contract now accepts the readings that chapter 11 rejected. The 245 °C reading is not an alarm; 255 °C is (> 250):

Offline, let's build this chapter's events with the edge stand-in and apply them. `make_events.py` prints the `offline_edge.py` commands it runs.

```powershell
uv run scripts/make_events.py 15
uv run scripts/live_state.py apply checkpoints/15/twin.usda out/ch15_events.jsonl --view contracts/base_14/view.json
```


```text
--8<-- "outputs/15_apply.txt"
```

## See how it composes

The base and the fragment meet in `configure --add`, which validates them together:

```mermaid
flowchart LR
  B["base_14<br/>chamber · rule 60 · view"] --> M{{"configure --add<br/>validate · no override"}}
  N["nozzle_15 fragment<br/>new event type · rule 250 · display"]:::new --> M
  M --> C["composed revision"]
  classDef new stroke:#2563eb,stroke-width:3px
```

Keep in mind that this is **not** an OpenUSD composition arc: there is no strength order, only validated union.

**Unchanged:** the fleet identity (`print_farm/PRN-01`), every OpenUSD layer, every base file. The OpenUSD client picks up the new metric without code changes (`live:nozzleTemperature`).

## Where we are

We added a second metric by adding files, not by editing them, and the OpenUSD side didn't notice anything except a new `live:` value. Now that one system can grow, let's bring in a second system: the ERP identity has been waiting on the prim since chapter 05.

!!! question "Discussion"
    What would you have to do if the *threshold* of the chamber rule should differ per site? Is that a fragment, a base edit or something the sample does not support?
