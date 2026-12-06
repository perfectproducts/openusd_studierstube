---
hide:
  - toc
---

# Validation report

What was run for this tutorial, what passed, and what was **not** tested. Date: 2026-11-29, Windows 11, Python 3.12.13, usd-core 26.11.

## OpenUSD checkpoints: run, passing

[`uv run scripts/validate_examples.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_examples.py) → **305 / 316 checks passed**, both with the procedural fallback and with the SimReady asset (OpenUSD layers + MDL, textures not downloaded).

??? example "Full output (SimReady asset)"

    ```text
    --8<-- "outputs/validate_examples.txt"
    ```

Covered:

* every `.usda` in `checkpoints/` opens without composition errors, and every reference resolves (missing optional vendor textures are reported separately, not as failures);
* product type has no identity; Z-up, meters; model hierarchy valid;
* serial reaches the shop floor through nested references; placement (-1.45, 2.4, 0), door to the aisle;
* **recursive dictionary composition** of `sourceIds` + serial;
* product type, physical asset and shop-floor files unchanged by the binding chapters;
* **muting** each binding layer removes only its own key; unmuting restores it;
* **conflict strength**: a stronger layer wins the same leaf, other keys survive;
* scene-level overs are path-dependent (renamed prim loses its identities);
* **matching**: exact lookup, unmatched without guessing, multiple prims per key, malformed entry reported;
* **session persistence**: session value visible only in its stage, files byte-identical, `Stage.Save()` does not write it, clearing works;
* events 54 → 65 on the stage; stale state cleared and event unmatched when the binding is muted; recovered on unmute;
* alarm decisions 65/54/60 → true/false/false; gradient colors incl. clamping and red-at-60-without-alarm; colors live in an anonymous layer under the session layer;
* extruder and ERP events resolve to the same prim; text attributes (spool material, order) arrive verbatim in the session layer, and after the spool swap the loaded material matches the next order;
* **two devices**: same geometry, distinct identities, temperatures and status colors; references, not instances;
* **variant independence**: no `Geometry` outside the variant set, planning-view selection, default after muting, geometry changes while identity/light/live value/index stay, per-printer and per-stage independence, collision schema present;
* asset-local bindings travel to a new scene path.

Every captured output on the chapter pages comes from [`scripts/capture_outputs.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/capture_outputs.py) (SimReady asset, textures not downloaded).

## Live viewer: checked by hand

The ovui viewer ([`ovui_viewer/viewer.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/ovui_viewer/viewer.py)) needs an NVIDIA RTX GPU, so it is not part of [`validate_examples.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_examples.py). On 2026-12-06 it ran with ovui 0.3.1 and ovrtx 0.7 (Windows 11, RTX 6000 Ada), following the history player: at 14:30 of the shift printer 1's light turned red and printer 2's blue, matching the dashboard and the OpenUSD client; with chapter 16, moving from 09:06 to 09:12 replaced the PLA spool (220 g) by PETG-CF (1000 g) in the sidebar. Orbit (left drag), pan (middle drag) and zoom (right drag and wheel) were tried with real mouse input; the status lights kept their colours while the camera moved. The picture on the [consumers page](consumers.md#let-the-slider-drive-the-3d-view) is a capture of that window.

## Offline stand-in: run, but it is not the sample

Chapters 12–17 on the OpenUSD side were exercised with events from [`scripts/offline_edge.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/offline_edge.py). It mirrors the sample's adapter mapping, edge validation subset, strict `above` rule and public envelope as read from the sample's source code ([`json_source.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/reference_sample/source/composable_bindings/reference/json_source.py), [`service.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/reference_sample/source/composable_bindings/reference/service.py)). It is **not** the reference implementation. [`validate_contracts.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_contracts.py) compares its output with the sample's `Edge.transform` for every fixture.

## Contracts with the reference sample's code

[`scripts/validate_contracts.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_contracts.py) imports the sample's `config`, `composition`, `json_source` and `service` modules (v0.3.0) and checks every base contract, the invalid contract, every base + fragment composition, a duplicate fragment, every adapter mapping, and every fixture against the sample's `Edge`, comparing it with the offline stand-in.

**Status: run, 48 / 48 passed** (2026-11-30, in a fresh folder from the site's zip, sample commit `4d41d90`, Python 3.13.13, usd-core 26.11). To repeat it:

```powershell
uv run scripts/validate_contracts.py          # uses the bundled reference_sample/ by default
uv run python reference_sample/reference.py validate --config contracts/base_11
```

## End-to-end with the running service: run

On 2026-11-30 a reader-style trial followed the published pages in a fresh folder (zip from the site, sample commit `4d41d90`, Windows 11, Python 3.13.13). The `validate` / `serve` / `console` / `configure` / `adapt` sequences of chapters 11–17 and [`live_state.py listen`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/live_state.py) ran against the real service, and the results matched the pages: accepted and rejected readings (chapter 11), alarm gauges and the invalid contract keeping the last valid revision (chapter 13), the gradient (chapter 14), the nozzle and ERP fragments (chapters 15–16, then still with the purchase-price example) and two printers (chapter 17). The sample, then a separate sparse checkout of `omniverse-labs`, was called as `uv run python $CB/reference.py`. Since then the example bundles the same commit's files in `reference_sample/`, and from 2026-12-06 with the tutorial's text-attribute extension (chapter 15).

The same trial found gaps in the pages (missing commands for the offline event files, a Git Bash path issue, unrendered tabs). They are fixed in the current version.

## Not tested

* **Kit** (the sample's Kit client with `stageFile` pointing at our `twin.usda`): not run.
* **Live recap B1–B4** and the **interactive cards** in the browser: not part of the trial.
* **Physics:** the collision proxy has `PhysicsCollisionAPI` authored; it was never simulated.
* **usdview screenshots:** none; usd-core has no viewer. Pages show text output and ovrtx renders instead.
* **SimReady textures:** not downloaded; materials were not checked visually.
* **Linux / macOS:** the scripts are platform-neutral Python but were run on Windows only.

## Site build

`mkdocs build --strict` passes for the whole site with these pages, including snippet checks (`check_paths: true`, so a missing included file fails the build).
