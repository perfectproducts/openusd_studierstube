---
hide:
  - toc
---

# Validation report

What was run for this tutorial, what passed, and what was not tested. Date: 2026-11-30, Windows 11, Python 3.12.13, usd-core 26.11, two-pump-bindings `a701d93`.

## Checks: run, passing

`uv run scripts/validate_examples.py --repo $TP` → **253 / 253 checks passed**. Without `--repo`, the 240 OpenUSD and passport checks run on their own.

??? example "Full output"

    ```text
    --8<-- "two_pump_bindings/outputs/validate_examples.txt"
    ```

OpenUSD (no repository needed):

* every `.usda` in `checkpoints/` opens without composition errors, and every reference resolves;
* the pump type carries only a type identity; the planned hall has no BMS IDs or serials;
* the symbol shares P-101's location ID with `role = symbol`;
* P-101 is assembled from three owners' layers, in the expected strength order;
* chapters 05–13: the composed identities equal those of the repository's public minimal scene, prim for prim;
* muting the overlay removes only the CDU's BMS ID; muting `as_built.usda` removes BMS IDs and units from pumps and symbol;
* the overlay order: strong keeps its own ID against a later, different commissioning ID; weak lets commissioning win and still fills the gap today;
* no layer changes between chapters 05 and 11;
* as serviced: new unit SN-A1003, same BMS ID, on pump and symbol;
* chapter 13 passport: serial passports compose; for SN-A1002, the serial number is the unit's own and the 312 kg CO2e footprint is inherited from the type, each with its meaning from the right template layer; SN-A1001's own 309 kg wins; list items `t0` and `s0` add up; identities merge; template layers hold no values and define no prims; every filled field has a semantic ID; only the serial's root is traversed; a value put into a template overrides the type's value (the experiment behind the rule); the scene's pumps resolve to their passports, and SN-A1003 is unresolved.

Pipeline (the repository's own modules, in-process):

* the `two_pump` configuration loads; the committed `results.csv` has 1200 scans;
* exactly four transitions at 180.52 / 181.52 / 195.52 / 200.02 s; TCS supply peaks at 53.7 °C;
* on our checkpoint: three identities, four placements; values only on physical placements; state and gradient colors at 150, 190 and 300 s; session sublayers only, files unchanged;
* rename/reparent survives, a one-layer rename orphans the binding, replacement keeps the binding.

## Commands on the pages: run, captured

Every output block on the chapter pages comes from `scripts/capture_outputs.py`, which runs the same command shown next to it, then replaces local paths by `.` and `$TP`. That includes the **multi-process live run** of chapter 11: service + BMS replay, console and USD client as separate processes talking over loopback HTTP/SSE. Its timestamps and run ID differ from run to run; the transitions and CSV times don't.

`python $TP/reference.py validate --config $TP/examples/two_pump` was run: valid.

## Renders: run

`scripts/render_scenes.py` rendered seven images (1280 × 720) with a local ovrtx render service (`examples/ovrtx_render_service`, `POST /render`), about 1–1.5 s each with a warm cache. Each image composes `render/rig.usda` (lights, floor, cameras) with the scene or with the session layers exported by `UsdBindings` at t = 150, 190 and 300 s. The colors match the client output. The P&ID symbol (`BasisCurves`) did not appear in the renders, even with a wider curve tried in the rig. The cause was not investigated.

## Not run or not tested

* **HTML dashboard** (`reference.py html`): mentioned in chapter 11, not started for this report.
* **Co-simulation** (`sim/run_cosim.py`, FMPy): not re-run; the tutorial replays the committed `results.csv`.
* **Passports** (`dpp-metadata` branch): not run; they need an AAS server, SyncTwin or Omniverse Storage.
* **usdview**: not available with usd-core. The exported `live_view.usda` files were opened with usd-core and composed without errors (P-102 at 3170 rpm and amber at t = 300 s).
* **The repository's `usdcheck`** with an explicit `--stage usd/two_pump_bindings_minimal.usda` stops at the as-serviced step: `check.py` compares the given relative path with an absolute fallback path, decides it is not the fallback, and opens `two_pump_bindings_serviced.usda`, which needs the private sibling scene. Without `--stage` the fallback is detected correctly. This is a repository issue, not a tutorial one; chapter 12 runs its own version of the checks.
* **Linux / macOS:** not run; the scripts are plain Python.

## Site build

`mkdocs build --strict` passes with these pages, including snippet checks (`check_paths: true`).
