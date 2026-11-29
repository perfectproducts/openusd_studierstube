# Validation report

What was run for this tutorial, what passed, and what was **not** tested. Date: 2026-11-29, Windows 11, Python 3.12.13, usd-core 26.11.

## OpenUSD checkpoints: run, passing

`uv run scripts/validate_examples.py` → **294 / 294 checks passed**, both with the procedural fallback and with the SimReady asset (OpenUSD layers + MDL, textures not downloaded).

??? example "Full output (SimReady asset)"

    ```text
    --8<-- "outputs/validate_examples.txt"
    ```

Covered:

* every `.usda` in `checkpoints/` opens without composition errors, and every reference resolves (missing optional vendor textures are reported separately, not as failures);
* product type has no identity; Z-up, meters; model hierarchy valid;
* serial reaches the factory through nested references; placement (2, 1, 0);
* **recursive dictionary composition** of `sourceIds` + serial;
* product type, physical asset and factory files unchanged by the binding chapters;
* **muting** each binding layer removes only its own key; unmuting restores it;
* **conflict strength**: a stronger layer wins the same leaf, other keys survive;
* scene-level overs are path-dependent (renamed prim loses its identities);
* **matching**: exact lookup, unmatched without guessing, multiple prims per key, malformed entry reported;
* **session persistence**: session value visible only in its stage, files byte-identical, `Stage.Save()` does not write it, clearing works;
* events 54 → 65 on the stage; stale state cleared and event unmatched when the binding is muted; recovered on unmute;
* alarm decisions 65/54/60 → true/false/false; gradient colors incl. clamping and red-at-60-without-alarm; colors live in an anonymous layer under the session layer;
* nozzle and ERP events resolve to the same prim;
* **two devices**: same geometry, distinct identities, temperatures and status colors; references, not instances;
* **variant independence**: no `Geometry` outside the variant set, planning-view selection, default after muting, geometry changes while identity/light/live value/index stay, per-printer and per-stage independence, collision schema present;
* asset-local bindings travel to a new scene path.

Every captured output on the chapter pages comes from `scripts/capture_outputs.py` (SimReady asset, textures not downloaded).

## Offline stand-in: run, but it is not the sample

Chapters 12–17 on the OpenUSD side were exercised with events from `scripts/offline_edge.py`. It mirrors the sample's adapter mapping, edge validation subset, strict `above` rule and public envelope as read from the sample's source code (`json_source.py`, `service.py`). It is **not** the reference implementation. `validate_contracts.py` compares its output with the sample's `Edge.transform` for every fixture.

## Contracts with the reference sample's code

`scripts/validate_contracts.py --sample $CB` imports the sample's `config`, `composition`, `json_source` and `service` modules (v0.3.0) and checks every base contract, the invalid contract, every base + fragment composition, a duplicate fragment, every adapter mapping, and every fixture against the sample's `Edge`, comparing it with the offline stand-in.

**Status: not yet run by the author of this tutorial.** The contracts were written against the sample's schemas as read from its source (`config.py`, `composition.py`, `simulation.py`), but executing the downloaded sample was not part of this session. Run it before relying on the contracts:

```powershell
uv run scripts/validate_contracts.py --sample $CB
python $CB/reference.py validate --config contracts/base_11
```

## End-to-end with the running service: not run

The `serve` / `adapt` / `console` / `configure` command sequences in chapters 11–17 and `live_state.py listen` follow the sample's CLI (`cli.py`) and SSE format (`transport.py`), but they were **not executed** for this tutorial. Expected outputs on those pages are marked as derived from the sample's code. The original tutorial's author reported service, simulator, console and JSON-adapter tests of their own version; that is not a validation of this one.

## Not tested

* **Kit** (the sample's Kit client with `stageFile` pointing at our `twin.usda`): not run.
* **Physics:** the collision proxy has `PhysicsCollisionAPI` authored; it was never simulated.
* **usdview screenshots:** none; usd-core has no viewer. Pages show text output instead.
* **SimReady textures:** not downloaded; materials were not checked visually.
* **Linux / macOS:** the scripts are platform-neutral Python but were run on Windows only.

## Site build

`mkdocs build --strict` passes for the whole site with these pages, including snippet checks (`check_paths: true`, so a missing included file fails the build).
