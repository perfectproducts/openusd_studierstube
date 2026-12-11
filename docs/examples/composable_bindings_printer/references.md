---
hide:
  - toc
---

# References

## Sources

* **White paper:** Christoph Berlin, Aaron Luk, *Composable Bindings: Simplified System Integration*, Microsoft and NVIDIA, November 2025. Link used by the reference sample: <https://aka.ms/ComposableBindings>. The tutorial follows the sample's interpretation; the paper itself was not re-quoted here.
* **Reference sample:** NVIDIA, *Composable Bindings Reference Sample*, version 0.3.0, Apache-2.0, in [NVIDIA-Omniverse/omniverse-labs `samples/composable-bindings-reference-sample`](https://github.com/NVIDIA-Omniverse/omniverse-labs/tree/main/samples/composable-bindings-reference-sample). Inspected at commit `4d41d90fe308c127242b2549731a800396cd80f1` (2026-11-18): `README.md`, `docs/reference/{ARCHITECTURE,CONFIGURATION,SOURCES,USD_BINDINGS,SCENE_COLORS,KIT}.md`, `source/composable_bindings/reference/{cli,config,composition,json_source,model,service,simulation,transport}.py`. The parts the tutorial runs are bundled in `examples/composable_bindings_printer/reference_sample/` (same commit, Apache-2.0 `LICENSE` included), with one tutorial extension, text attributes on metrics (chapter 15); `UPSTREAM.md` lists the changed files and what was left out.
* **Source identity in OpenUSD:** [OpenUSD-proposals#105](https://github.com/PixarAnimationStudios/OpenUSD-proposals/pull/105), *Separation of Concerns for Identifiers in USD*. The `assetInfo.sourceIds.<system>.id` spelling is the sample's convention inspired by it, **not** an accepted OpenUSD schema. The sample states this explicitly. Its status was not re-verified beyond that statement for this tutorial.
* **3D printer asset:** NVIDIA SimReady Assets, `equipment_3d_printer_a01`, CC-BY-4.0, from the Hugging Face dataset [nvidia/simready-assets](https://huggingface.co/datasets/nvidia/simready-assets) (package `simready.hf.nvidia.simready-assets.equipment_3d_printer_a01.2026.10.09_020806419601`). Not redistributed; fetched by [`scripts/fetch_assets.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/fetch_assets.py).
* **Photo of a real printer** (overview page, `img/real_vs_twin.jpg`, left half): [*BMES Make-A-Thon 2025*](https://commons.wikimedia.org/wiki/File:BMES_Make-A-Thon_2025_-_54278645492.jpg) by UC Davis College of Engineering, [CC BY 2.0](https://creativecommons.org/licenses/by/2.0), via Wikimedia Commons (original on [Flickr](https://www.flickr.com/photos/52030408@N05/54278645492/)). Cropped and placed next to an ovrtx render.

## OpenUSD API used

* [Glossary: *AssetInfo*](https://openusd.org/release/glossary.html#usdglossary-assetinfo), [`UsdModelAPI` asset info](https://openusd.org/release/api/class_usd_model_a_p_i.html#Usd_Model_AssetInfo)
* [`UsdPrim` asset info](https://openusd.org/release/api/class_usd_prim.html): `GetAssetInfo`, `GetAssetInfoByKey`, `SetAssetInfoByKey`, `GetPrimStack`
* [`UsdStage`](https://openusd.org/release/api/class_usd_stage.html): `MuteLayer`, `UnmuteLayer`, `GetSessionLayer`, `GetCompositionErrors`
* [`UsdEditContext`](https://openusd.org/release/api/class_usd_edit_context.html), [`UsdVariantSet`](https://openusd.org/release/api/class_usd_variant_set.html), `UsdUtils.ComputeAllDependencies`
* Standards in the event envelope: [CloudEvents 1.0](https://cloudevents.io/), [OpenTelemetry metrics data model (gauge)](https://opentelemetry.io/docs/specs/otel/metrics/data-model/). The sample implements a limited OTLP-shaped profile by hand.

## Versions

| Component | Version |
|---|---|
| usd-core | 26.11 (pinned in `pyproject.toml`) |
| Python (OpenUSD scripts) | 3.11–3.13; developed with 3.12.13 |
| Reference sample | 0.3.0 (Python 3.9+, stdlib only) |
| MkDocs / Material | 1.6.1 / 9.6.19 |
| Developed on | Windows 11 |

## Files

| Path | Purpose |
|---|---|
| `checkpoints/NN/` | cumulative OpenUSD layers per chapter (generated) |
| `assets/` | procedural fallback (also the simplified representation), collision proxy, `printer_detailed.usda` switch |
| `contracts/` | base contracts, fragments, adapter mappings, simulated native records |
| [`scripts/generate_checkpoints.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/generate_checkpoints.py) | writes all checkpoints |
| [`scripts/fetch_assets.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/fetch_assets.py) | downloads the SimReady printer / switches back |
| [`scripts/inspect_bindings.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/inspect_bindings.py) | tree, identities, prim stack, muting, resolve |
| [`scripts/live_state.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/live_state.py) | OpenUSD client: `session`, `apply`, `listen` |
| [`scripts/dashboard.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/dashboard.py), [`scripts/historian.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/historian.py) | two more consumers of the public events, without OpenUSD: `render`/`serve`/`history` (playback, also as a stream), `record`/`listen`/`at`/`range`/`replay` |
| [`ovui_viewer/viewer.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/ovui_viewer/viewer.py), [`scripts/binding_index.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/binding_index.py) | live viewer: ovrtx renders the twin in an ovui window, following the service or the history player |
| [`scripts/eventlib.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/eventlib.py) | reads and decodes public events, shared by all three consumers |
| [`scripts/run_live.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/run_live.py), `live_*.bat` | start the live print shop: edge service, adapter, edge monitor, fleet manager, ERP |
| [`scripts/fleet_manager.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/fleet_manager.py), [`scripts/erp_mock.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/erp_mock.py) | mock source systems with a web page, publishing native records to a webhook |
| [`scripts/live_adapter.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/live_adapter.py) | the adapters, live: webhook in, the sample's `adapt()` and `submit()`, reports to the monitor |
| [`scripts/edge_monitor.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/edge_monitor.py) | web page: records, ingestion requests, the edge's decisions and stream |
| [`scripts/offline_edge.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/offline_edge.py) | offline stand-in for adapter + edge (not the sample) |
| [`scripts/variant_demo.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/variant_demo.py), [`scripts/ch08_index.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/ch08_index.py) | chapter demos |
| [`scripts/make_events.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/make_events.py) | offline event files for chapters 12–17 and the simulated shift |
| [`scripts/validate_examples.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_examples.py) | 316 checks: OpenUSD layers and the three consumers |
| [`scripts/validate_contracts.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_contracts.py) | contract checks with the sample's own code |
| [`scripts/capture_outputs.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/capture_outputs.py), [`scripts/make_illustrations.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/make_illustrations.py), [`scripts/render_chapters.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/render_chapters.py) | regenerate page outputs, figures and the renders in the shop floor |
