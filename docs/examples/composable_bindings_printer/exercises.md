# Hands-on recap

A final exercise across all four parts. Work in `checkpoints/18/`. Write down your prediction **before** running each step. All values are simulated.

## A · Layer toggles (no service needed)

| # | Do | Predict, then check |
|---|---|---|
| A1 | `uv run scripts/inspect_bindings.py checkpoints/18/twin.usda` | How many keys are in the index? *(5: two printers × fleet/ERP + maintenance for printer 1)* |
| A2 | add `--mute erp_binding.usda` | Which keys disappear? Does the geometry change? *(both `erp` keys; no)* |
| A3 | `--mute planning_view.usda` | Which representation do both printers show? *(detailed)* |
| A4 | `uv run scripts/inspect_bindings.py checkpoints/07/twin_conflict.usda --stack /World/Factory/Printer_01` | Which layer wins `print_farm`? *(conflict_experiment.usda → PRN-99)* |

## B · Contract activation (reference sample)

```powershell
python $CB/reference.py serve --config contracts/base_17 --bindings contracts/base_17/bindings.json --state .runtime/recap
python $CB/reference.py console --state .runtime/recap
uv run scripts/live_state.py listen checkpoints/18/twin.usda --state .runtime/recap --duration 120 --snapshot out/recap
```

| # | Do | Predict |
|---|---|---|
| B1 | `adapt` with `contracts/readings/ch15_nozzle.jsonl` (nozzle mapping) | Accepted? *(no: the event type is not declared yet)* |
| B2 | `configure --add contracts/nozzle_15`, then repeat B1 | Accepted now; which reading raises an alarm? *(255)* |
| B3 | `configure --add contracts/nozzle_15` a second time | *(no change: the same path is only added once; the sample's `compose()` rejects a genuinely duplicate event type)* |
| B4 | `adapt` with `contracts/readings/ch17_print_farm.jsonl` | Which status light is red? *(Printer_01, 65 °C; Printer_02 at 42 °C is mostly blue)* |

## C · Simulated temperature by hand

1. Edit a copy of `contracts/readings/ch14_print_farm.jsonl`: give it **new** occurrence IDs and the values 40, 55, 61.
2. Predict the color and the alarm for each. *(blue/no · reddish purple/no · red/yes)*
3. Send it with `adapt` (or run it through `offline_edge.py --contract contracts/base_14 … --output out/c.jsonl` and `live_state.py apply … --view contracts/base_14/view.json`).

## D · Variant selection

1. `uv run scripts/variant_demo.py checkpoints/18/twin.usda`
2. Predict: does `live:chamberTemperature` survive the switch to `simulation`? Does the index still resolve `PRN-01`? *(yes, yes)*
3. Change `planning_view.usda` so that only `Printer_02` is simplified. Which file did you *not* have to touch? *(all others)*

## Reflection

* Point to the single place where "PRN-01 is this prim" is recorded. *(the composed `sourceIds` on the prim, contributed by `fleet_binding.usda`)*
* Which steps today needed a code change? *(none: everything was layers, contracts and mappings)*
* What is still missing for production? See the sample's architecture notes: authenticated transport, durable outbox, source history.
