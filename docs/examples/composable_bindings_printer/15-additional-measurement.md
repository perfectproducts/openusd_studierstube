---
hide:
  - toc
---

# 15 · Additional measurement

![Chapter 15 illustration](img/15.svg)

In the last chapter we finished the path from reading to color. Now the fleet manager starts reporting on the extruder too: the nozzle temperature, and the spool that is loaded, how much filament is left on it and which material it is. Let's find out whether we can extend the contract without touching anything that already works.

**You start with:** chapter 14 (base `base_14` active). **New:** fragment `contracts/extruder_15/`, mapping [`contracts/adapters/print_farm_extruder.json`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/contracts/adapters/print_farm_extruder.json).

## Write a nonconflicting fragment

Instead of editing the base, let's write a fragment next to it:

=== "events.json"

    ```json
    --8<-- "contracts/extruder_15/events.json"
    ```

=== "rules.json"

    ```json
    --8<-- "contracts/extruder_15/rules.json"
    ```

=== "view.json"

    ```json
    --8<-- "contracts/extruder_15/view.json"
    ```

Why a **new event type**? The sample's additions are strictly additive: a fragment may add assets, events, catalog entries, displays and scene styling. Duplicate event types, metric names, display IDs or source/ID pairs are **rejected**; nothing is overridden. An existing event cannot gain a metric through a fragment, so we give the extruder report its own event type, `org.example.printfarm.extruder.v1`, with two metrics: `printer.nozzleTemperature` in °C and `printer.filamentRemaining` in grams. The fragment declares no assets, because `PRN-01` is already declared by the base. For the same reason it cannot add a second `scene` entry for `PRN-01`: that pair already has one.

## Carry text next to a number

How much filament is left is a number. Which material it is, `PLA` or `PETG-CF`, is text. The reference sample v0.3.0 carries numeric gauges only, so the material would have to be left out or squeezed into a code number. Neither is good: a code number needs a lookup table in every consumer, which is exactly the hidden point-to-point mapping we want to avoid.

We take the sample v0.3.0 as our starting point and **extend it**: a metric may declare **text attributes**, here `"attributes": ["material"]`. The value stays the number; the attribute travels next to it on the same data point, verbatim, as the source wrote it. The edge checks the attributes like everything else: only declared names, only text, at most 256 characters, and no names the sample already uses itself (`quality`, `kind`, `rule` and so on). An undeclared attribute is rejected like an undeclared metric.

!!! note "A tutorial extension of the reference sample"
    Text attributes are not part of the upstream sample v0.3.0. The bundled copy in `reference_sample/` carries the extension, marked *Tutorial extension* in the code, and so does [`scripts/offline_edge.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/offline_edge.py). The event format doesn't change: OTLP data points have always had attributes, the sample used them already for `quality`. See [the setup page](setup.md#the-reference-sample-part-2-onwards) for the list of changes.

## Add a matching adapter mapping

One mapping produces one event type, so the adapter needs a second mapping. Its `attributes` section says where the material is in the fleet manager's record:

```json title="contracts/adapters/print_farm_extruder.json"
--8<-- "contracts/adapters/print_farm_extruder.json"
```

## Activate the fragment

Let's start the shop where chapter 14 left it, and switch on the extruder data in the fleet manager:

```powershell
uv run scripts/run_live.py --contract contracts/base_14 --open      # Windows: live_all.bat base_14
```

Tick **Export extruder data** in the fleet manager. Each printer now also reports its nozzle temperature and spool, as a second kind of record. Here is one of them, as the fleet manager writes it:

```json title="contracts/readings/ch15_extruder.jsonl (first record, recorded, simulated)"
{"printer":"PRN-01","reading":"pf-1501","observed_at":"2026-11-27T09:05:00Z","nozzle_temp":245,"spool":{"material":"PLA","remaining_g":240}}
```

The edge monitor shows them rejected, as in chapter 11: the contract has no extruder event type. Now let's add the fragment to the running configuration, checking the status before and after:

```powershell
uv run python reference_sample/reference.py configure --status --state .runtime/printer            # before: additions []
uv run python reference_sample/reference.py configure --add contracts/extruder_15 --state .runtime/printer
uv run python reference_sample/reference.py configure --status --state .runtime/printer            # after: additions [.../extruder_15]
```

(On Windows: `live_contract.bat +extruder_15`, and `live_contract.bat` for the status.) From the next report on, `PRN-01`'s extruder records are published. The adapter needed no restart: it already had the mapping, and the edge just started to accept what it sends.

<figure markdown>
  ![The fleet manager with extruder export on: each card shows a nozzle setpoint and the loaded spool; PRN-01's nozzle is at 258 °C with a PETG-CF spool; the export log shows extruder records, PRN-01's accepted, PRN-02's rejected because it may not send extruder data, PRN-07's rejected](img/live_fleet_extruder.jpg)
  <figcaption>The fleet manager with <strong>Export extruder data</strong> on, a little later, in chapter 17. In the log, <code>PRN-01</code>'s extruder records are accepted. <code>PRN-02</code> is in the contract by then, but its extruder records are still rejected: the fragment declares the extruder event type for <code>PRN-01</code> only.</figcaption>
</figure>

`PRN-02`'s records, chamber and extruder, are still rejected: the printer isn't in the contract until chapter 17. Even then its extruder records will be rejected, with a different reason, *PRN-02 may not send org.example.printfarm.extruder.v1*, because the fragment declares the new event type for `PRN-01` only. The picture above shows that later moment.

**Before/after catalog** (what the sample's `compose()` should produce; [`validate_contracts.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_contracts.py) prints it, see the [validation report](validation.md)). The edge monitor's contract panel shows the same:

| | Metrics | Bindings |
|---|---|---|
| before (`base_14`) | `printer.chamberTemperature` | `print_farm/PRN-01` |
| after (`+ extruder_15`) | `printer.chamberTemperature`, `printer.nozzleTemperature`, `printer.filamentRemaining` | `print_farm/PRN-01` |

Now drag `PRN-01`'s **nozzle setpoint** above 250 °C. The rule of the fragment says above 250 is an alarm, and the monitor shows **alarm: above 250** under the nozzle temperature, while the chamber temperature next to it stays ok. The filament has no rule, so it never raises an alarm. The OpenUSD client of chapter 12 (`live_state.py listen checkpoints/15/twin.usda --state .runtime/printer`) writes the new values next to the chamber temperature, without any code change.

??? example "Without the live apps: two recorded extruder readings"

    With only the edge running, the sample's own adapter sends them: `reference.py adapt --mapping contracts/adapters/print_farm_extruder.json --input contracts/readings/ch15_extruder.jsonl --state .runtime/printer`. The 245 °C reading is not an alarm; 255 °C is. Without any service, [`make_events.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/make_events.py) prints the [`offline_edge.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/offline_edge.py) commands it runs:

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
  N["extruder_15 fragment<br/>new event type · rule 250 · displays"]:::new --> M
  M --> C["composed revision"]
  classDef new stroke:#2563eb,stroke-width:3px
```

Keep in mind that this is **not** an OpenUSD composition arc: there is no strength order, only validated union.

**Unchanged:** the fleet identity (`print_farm/PRN-01`), every OpenUSD layer, every base file. The OpenUSD client picks up the new metrics without code changes (`live:nozzleTemperature`, `live:filamentRemaining`). It writes each text attribute as a string next to its value, in the session layer like the value itself: `live:filamentRemaining:material = "PLA"`.

## Where we are

We added two metrics by adding files, not by editing them, and the OpenUSD side didn't notice anything except new `live:` values. We also extended the sample a little, so that a reading can say *what* it measures, not only *how much*. Now that one system can grow, let's bring in a second system: the ERP identity has been waiting on the prim since chapter 05.

!!! question "Discussion"
    What would you have to do if the *threshold* of the chamber rule should differ per site? Is that a fragment, a base edit or something the sample does not support?
