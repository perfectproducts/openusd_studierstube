---
hide:
  - toc
---

# References

## Sources

* **Code and data:** [perfectproducts/two-pump-bindings](https://github.com/perfectproducts/two-pump-bindings), commit `a701d9317cf40a503757d74263d9a1e8eb2946c8` (main, 2026-11-25), Apache-2.0. It derives from NVIDIA's Composable Bindings reference sample v0.3.0 (upstream commit `4d41d90`); its `NOTICE.md` lists which files are unchanged, modified or new. Branches: `main` (bindings, replay, clients, co-simulation), `dpp-metadata` (passports).
* **Reference sample:** NVIDIA, [composable-bindings-reference-sample](https://github.com/NVIDIA-Omniverse/omniverse-labs/tree/main/samples/composable-bindings-reference-sample) v0.3.0, Apache-2.0.
* **White paper:** Christoph Berlin, Aaron Luk, *Composable Bindings: Simplified System Integration*, Microsoft and NVIDIA, November 2025, <https://aka.ms/ComposableBindings>.
* **Source identity in OpenUSD:** [OpenUSD-proposals#105](https://github.com/PixarAnimationStudios/OpenUSD-proposals/pull/105). The `assetInfo.sourceIds.<system>.id` spelling is the sample's convention inspired by it, not an accepted OpenUSD schema. `kind` and `role` inside `sourceIds` are conventions of the two-pump repository.
* **Scene:** rebuilt from the repository's public `usd/minimal/AIF_Hall1_minimal.usda` (same paths and synthetic identifiers), split into owner layers by this tutorial. The full Hall 1 scene with vendor assets is not public and is not used.
* **Digital Product Passport:** the AAS-to-OpenUSD mapping of chapter 13 follows SyncTwin's "One Pump, One Passport" project (AAS and OpenUSD for the EU Digital Product Passport); its generator is not public. IDTA submodel templates: [admin-shell-io/submodel-templates](https://github.com/admin-shell-io/submodel-templates) (Digital Nameplate 02006, Carbon Footprint 02023, Provision of Simulation Models 02005). EU ESPR: [Regulation (EU) 2024/1781](https://eur-lex.europa.eu/eli/reg/2024/1781/oj).
* **Pump photo** (overview page and chapter 01, `img/wilo_stratos_giga.jpg`): [*Wilo giga.jpg*](https://commons.wikimedia.org/wiki/File:Wilo_giga.jpg) by WILO SE, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/), via Wikimedia Commons; resized to 720 × 997 px. The resized copy is shared under the same licence. It shows a Wilo-Stratos GIGA, the predecessor of the GIGA2.0 named in the scene.
* **Companion tutorial:** [From a 3D Printer to a Composable Digital Twin](../composable_bindings_printer/index.md).

## Identifiers and data

All identifiers are synthetic exercise values: `id.example-wilo.com` URLs, serial numbers `SN-A1001` to `SN-A1003`, BMS device IDs `fws-bms:device/2101`, `/2102`, `/3001`, and `AIF-01/…` locations. All plant data in `results.csv` is illustrative co-simulation output. "Wilo-Stratos GIGA2.0-I 65/1-37/4,0" is used as a product name; no manufacturer data or geometry is included. The only manufacturer material is the pump photo listed above.

## Versions

| Component | Version |
|---|---|
| usd-core | 26.11 (pinned in `pyproject.toml`) |
| Python | 3.11–3.13; developed with 3.12.13 |
| two-pump-bindings | `a701d93` |
| Developed on | Windows 11 |

## Files

| Path | Purpose |
|---|---|
| `checkpoints/NN/` | cumulative OpenUSD layers per chapter (generated) |
| `upstream/examples/two_pump/` | verbatim reference copies of the repository's configuration, shown on the pages |
| `scripts/generate_checkpoints.py` | writes all checkpoints |
| `scripts/inspect_scene.py` | tree, composed IDs, prim stack, muting |
| `scripts/passport_layers.py`, `scripts/passport.py` | chapter 13: generate the passport layers; read fields, join to the scene, check the rules |
| `scripts/overlay_order.py` | chapter 05: strong vs. weak overlay, and the redundant/conflict audit |
| `scripts/pipeline.py` | the repository's adapter, edge, tracker and USD bindings, in-process |
| `scripts/live_run.py` | starts the repository's service, console and USD client as separate processes |
| `scripts/validate_examples.py` | OpenUSD and pipeline checks |
| `scripts/capture_outputs.py`, `scripts/make_illustrations.py` | regenerate page outputs and figures |
| `scripts/render_scenes.py`, `render/rig.usda` | render chapter images with a local ovrtx render service |
