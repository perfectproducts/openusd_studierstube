---
hide:
  - toc
---

# 13 · Operational knowledge

![Chapter 13 illustration](img/13.svg)

In the last chapter we connected live events to the printer prim. Now let's add some meaning to the numbers. "Too hot" is domain knowledge, so it should be decided once, in one place, so that every client agrees.

**You start with:** chapter 12, the shop still running. **New:** [`contracts/base_13/rules.json`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/contracts/base_13/rules.json) (the other files are the same as in `base_11`).

## Write the rule

Let's add one rule to the contract:

```json title="contracts/base_13/rules.json"
--8<-- "contracts/base_13/rules.json"
```

The sample implements exactly one operator: **strictly above**. The edge evaluates the rule once per reading and emits an extra gauge `printer.chamberTemperature.alarm` with value 1 or 0, plus its provenance (`rule: above`, `threshold: 60`). Clients only display that decision. They do not evaluate thresholds, so the console, a dashboard and the OpenUSD client cannot disagree.

!!! warning "Illustrative threshold"
    60 °C is an exercise value, not manufacturer guidance for any printer.

## Activate the rule: change the base, don't add a fragment

In this chapter we **edit the base configuration**, because the rule applies to a metric declared in the base. The sample offers two supported ways:

* edit `rules.json` in the active base directory: the service's watcher reloads declarations, rules, labels and view about every 250 ms;
* or switch the whole base explicitly, which we use here because it is reproducible.

Keep the shop running, and switch the edge to `base_13` while it runs:

```powershell
uv run python reference_sample/reference.py configure --set contracts/base_13 --bindings contracts/base_13/bindings.json --state .runtime/printer
uv run python reference_sample/reference.py configure --status --state .runtime/printer
```

On Windows: `live_contract.bat base_13`, and `live_contract.bat` alone for the status. `--bindings` names the contract's printer catalog; without it, `--set` keeps the catalog of the contract before, which is fine here but fails when you come back from chapter 17, with its two printers. Nothing restarts. The edge monitor shows a blue line, *edge snapshot (configuration_changed): contract revision 2*, and so does the OpenUSD client: every reader gets the new revision on the stream it already has. Changing the contract or rules **clears retained readings**, so the latest-state panel is empty for a moment, until the printers report again a few seconds later.

Adding a nonconflicting **fragment** with `configure --add` is the other mechanism. It is for *new* events and displays (chapter 15), and it cannot change an existing rule.

## Make the printer too hot

Each `PRN-01` reading in the monitor now carries a decision: **ok: not above 60** under the value. Let's provoke an alarm: click **Heat spike +12 °C** in the fleet manager, twice. Within seconds the next reading is above 60, and the monitor shows **alarm: above 60** in red. The OpenUSD client (`live_state.py listen`, as in chapter 12) prints the same decision:

```text
2026-12-11T21:25:11Z print_farm/PRN-01: printer.chamberTemperature=73.9 Cel ALARM -> /World/Shopfloor/Printer_01
```

The spike decays, and as soon as a reading is at or below 60, the alarm is off again, in the monitor and in the client at the same moment. Neither of them compared anything. Both show the decision that came with the reading.

| Reading | `65` | `54` | `60` |
|---|---|---|---|
| Alarm gauge | 1 | 0 | **0** (equal is not above) |

The last column is hard to hit with a slider, so let's test it here. Move the reading and the threshold, and look at the gauges the edge publishes:

<div class="twin-widget" data-widget="alarm"></div>

*A browser simulation of the same logic, so you can explore it before running the scripts.*

??? example "The alarm gauge inside a 65 °C event"

    Click a row in the edge monitor to see it in a live event.

    ```json
    --8<-- "outputs/13_alarm_gauge.txt"
    ```

??? example "Without the live apps: the three readings from a file"

    [`make_events.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/make_events.py) prints the [`offline_edge.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/offline_edge.py) commands it runs.

    ```powershell
    uv run scripts/make_events.py 13
    uv run scripts/live_state.py apply checkpoints/13/twin.usda out/ch13_events.jsonl
    ```

    ```text
    --8<-- "outputs/13_apply.txt"
    ```

    With only the edge running, `reference.py adapt --mapping contracts/adapters/print_farm.json --input contracts/readings/ch13_print_farm.jsonl --state .runtime/printer` sends the same records. The fixtures use unique occurrence IDs: re-sending a file in the same service session is acknowledged with `accepted: false` and not published again.

## Try an invalid configuration

Now let's see what happens when a rule is broken:

```json title="contracts/invalid_13/rules.json"
--8<-- "contracts/invalid_13/rules.json"
```

```powershell
uv run python reference_sample/reference.py configure --set contracts/invalid_13 --bindings contracts/invalid_13/bindings.json --state .runtime/printer
```

(On Windows: `live_contract.bat invalid_13`.)

From the sample's code (`composition.configure`), the configuration is composed and validated **before** anything is switched. **You should see** the command fail with `Each alarm rule requires a metric and a finite numeric threshold`, and the service keeps running on the last valid revision (`configure --status` still shows `base_13`). The edge monitor stays at revision 2, and the printers' readings keep flowing as before. An invalid edit made in place to a watched file is likewise reported as *Configuration rejected; keeping last valid state*. Both are confirmed offline by [`validate_contracts.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_contracts.py); see the [validation report](validation.md).

## See how it composes

The rule lives at the edge, and every client receives the same decision:

```mermaid
flowchart LR
  A["adapter"] --> E["edge service<br/>rules.json: > 60"]:::new
  E --> V["event: value + alarm gauge"]
  V --> C["edge monitor · console"] & U["OpenUSD client"]
  classDef new stroke:#2563eb,stroke-width:3px
```

All OpenUSD layers, `events.json`, `bindings.json` and `view.json` stay unchanged.

## Where we are

Every reading now carries an alarm decision made once at the edge. The printer in the scene still looks the same, though. In the next chapter, let's decide how a temperature should *look* in 3D, and who gets to decide that.

!!! question "Discussion"
    The OpenUSD client receives `alarm: no` at exactly 60 °C. Why is it important that the client does not compute `value >= 60` itself?
