---
hide:
  - toc
---

# Hands-on recap

We've built the whole twin step by step. Now let's put it to the test with one final exercise across all four parts. We'll work in `checkpoints/18/`. For each step, let's write down a prediction **before** running it, then check. All values are simulated.

## A · Toggle layers (no service needed)

Let's start with plain OpenUSD and switch layers on and off:

| # | Do | Predict, then check |
|---|---|---|
| A1 | [`uv run scripts/inspect_bindings.py checkpoints/18/twin.usda`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/inspect_bindings.py) | How many keys are in the index? *(5: two printers × fleet/ERP + maintenance for printer 1)* |
| A2 | add `--mute erp_binding.usda` | Which keys disappear? Does the geometry change? *(both `erp` keys; no)* |
| A3 | `--mute planning_view.usda` | Which representation do both printers show? *(detailed)* |
| A4 | `uv run scripts/inspect_bindings.py checkpoints/07/twin_conflict.usda --stack /World/Shopfloor/Printer_01` | Which layer wins `print_farm`? *(conflict_experiment.usda → PRN-99)* |

## B · Activate contracts (reference sample)

Now let's bring the live side back. We start a service, a console and the OpenUSD client:

```powershell
uv run python reference_sample/reference.py serve --config contracts/base_17 --bindings contracts/base_17/bindings.json --state .runtime/recap
uv run python reference_sample/reference.py console --state .runtime/recap
uv run scripts/live_state.py listen checkpoints/18/twin.usda --state .runtime/recap --duration 120 --snapshot out/recap
```

Then we work through the table:

| # | Do | Predict |
|---|---|---|
| B1 | `adapt` with [`contracts/readings/ch15_extruder.jsonl`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/contracts/readings/ch15_extruder.jsonl) (extruder mapping) | Accepted? *(no: the event type is not declared yet)* |
| B2 | `configure --add contracts/extruder_15`, then repeat B1 | Accepted now; which reading raises an alarm? *(255)* |
| B3 | `configure --add contracts/extruder_15` a second time | *(no change: the same path is only added once; the sample's `compose()` rejects a genuinely duplicate event type)* |
| B4 | `adapt` with [`contracts/readings/ch17_print_farm.jsonl`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/contracts/readings/ch17_print_farm.jsonl) | Which status light is red? *(Printer_01, 65 °C; Printer_02 at 42 °C is mostly blue)* |

### B5 · The key experiment: data without identity

This is the one moment we want everyone to see with their own eyes. The fleet contract is active and readings flow, but let's take away the fleet **identity**:

This one runs offline, no service needed:

```powershell
uv run scripts/make_events.py 17
uv run scripts/live_state.py apply checkpoints/17/twin.usda out/ch17_events.jsonl --view contracts/base_17/view.json --mute fleet_binding.usda
```

**Predict first**, then run it. *(Both events exist (in the live setup the console shows them), but the OpenUSD client reports `UNMATCHED (no prim carries this ID)`. No prim gets a temperature and both status lights stay grey.)*

Now let's run the same command without `--mute`. The same events land on `Printer_01` and `Printer_02`. Nothing in the contract or the adapter changed. Only the binding layer came back. **Data finds its prim through composed identity, and only through it.**

## C · Send a temperature by hand

Next, let's write our own simulated readings:

1. Edit a copy of [`contracts/readings/ch14_print_farm.jsonl`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/contracts/readings/ch14_print_farm.jsonl): give it **new** occurrence IDs and the values 40, 55, 61.
2. Predict the color and the alarm for each. *(blue/no · reddish purple/no · red/yes)*
3. Send it with `adapt` (or run it through [`offline_edge.py --contract contracts/base_14 … --output out/c.jsonl`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/offline_edge.py) and [`live_state.py apply … --view contracts/base_14/view.json`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/live_state.py)). Offline, `apply` prints each reading with its alarm, but only the **final** light color; to check each color, apply one reading at a time, or use the card in [chapter 14](14-presentation.md).

## D · Switch variants

Finally, let's switch representations while live state is on the prim:

1. [`uv run scripts/variant_demo.py checkpoints/18/twin.usda`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/variant_demo.py)
2. Predict: does `live:chamberTemperature` survive the switch to `simulation`? Does the index still resolve `PRN-01`? *(yes, yes)*
3. Change `planning_view.usda` so that only `Printer_02` is simplified. Which file did you *not* have to touch? *(all others)*

## Reflection

To wrap up, let's look back at what we built:

* Point to the single place where "PRN-01 is this prim" is recorded. *(the composed `sourceIds` on the prim, contributed by `fleet_binding.usda`)*
* Which steps today needed a code change? *(none: everything was layers, contracts and mappings)*
* What is still missing for production? See the sample's architecture notes: authenticated transport, durable outbox, source history.
