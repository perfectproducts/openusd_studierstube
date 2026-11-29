# 13 · Operational knowledge

![Chapter 13 illustration](img/13.svg)

**Question.** "Too hot" is domain knowledge. Where should it be decided, once, so that every client agrees?

**Start:** chapter 12. **New:** `contracts/base_13/rules.json` (the other files are the same as in `base_11`).

## The rule

```json title="contracts/base_13/rules.json"
--8<-- "contracts/base_13/rules.json"
```

The sample implements exactly one operator: **strictly above**. The edge evaluates the rule once per reading and emits an extra gauge `printer.chamberTemperature.alarm` with value 1 or 0, plus its provenance (`rule: above`, `threshold: 60`). Clients only display that decision. They do not evaluate thresholds, so the console, a dashboard and the OpenUSD client cannot disagree.

!!! warning "Illustrative threshold"
    60 °C is an exercise value, not manufacturer guidance for any printer.

| Reading | `65` | `54` | `60` |
|---|---|---|---|
| Alarm gauge | 1 | 0 | **0** (equal is not above) |

```text
--8<-- "outputs/13_apply.txt"
```

??? example "The alarm gauge inside the 65 °C event"

    ```json
    --8<-- "outputs/13_alarm_gauge.txt"
    ```

## Changing the base vs. adding a fragment

This chapter **edits the base configuration**: the rule applies to a metric declared in the base. The sample offers two supported ways:

* edit `rules.json` in the active base directory: the service's watcher reloads declarations, rules, labels and view about every 250 ms;
* or switch the whole base explicitly, which this tutorial uses because it is reproducible:

```powershell
python $CB/reference.py configure --set contracts/base_13 --state .runtime/printer
python $CB/reference.py configure --status --state .runtime/printer
python $CB/reference.py adapt --mapping contracts/adapters/print_farm.json --input contracts/readings/ch13_print_farm.jsonl --state .runtime/printer
```

Adding a nonconflicting **fragment** with `configure --add` is the other mechanism. It is for *new* events and displays (chapter 15), and it cannot change an existing rule.

Changing the contract or rules **clears retained readings**, so send new readings afterwards. The fixtures use unique occurrence IDs: re-sending a file in the same service session is acknowledged with `accepted: false` and not published again.

### An invalid configuration is rejected

```json title="contracts/invalid_13/rules.json"
--8<-- "contracts/invalid_13/rules.json"
```

```powershell
python $CB/reference.py configure --set contracts/invalid_13 --state .runtime/printer
```

From the sample's code (`composition.configure`), the configuration is composed and validated **before** anything is switched. The command fails with `Each alarm rule requires a metric and a finite numeric threshold`, and the service keeps running on the last valid revision (`configure --status` still shows `base_13`). An invalid edit made in place to a watched file is likewise reported as *Configuration rejected; keeping last valid state*. Both are confirmed offline by `validate_contracts.py`; see the [validation report](validation.md).

## Composition

```mermaid
flowchart LR
  A["adapter"] --> E["edge<br/>rules.json: > 60"]:::new
  E --> V["event: value + alarm gauge"]
  V --> C["console"] & U["OpenUSD client"]
  classDef new stroke:#2563eb,stroke-width:3px
```

**Unchanged:** all OpenUSD layers, `events.json`, `bindings.json`, `view.json`.

!!! question "Discussion"
    The OpenUSD client receives `alarm: no` at exactly 60 °C. Why is it important that the client does not compute `value >= 60` itself?
