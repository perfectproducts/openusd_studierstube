---
hide:
  - toc
---

# 10 · Values and colors on the prims

![Chapter 10 illustration](img/10.svg)

!!! abstract "In the project: Twin integrator, with facility operations · phase 4, Integrate"
    The integrator decides how values land on the prims; operations decides what a colour should mean to them. Both write only to session layers, so no plant owner's file changes. See [who brings what](00-who-brings-what.md).

In the last chapter we gave every alarm a meaning. Now let's bring the data into the scene: values onto the pump prims, colors onto everything that represents a pump, and none of it into any file.

**You start with:** `checkpoints/10/two_pump_bindings.usda` (the layers of chapter 05). **New:** the `usd_attributes` key in `view.json` and the headless USD client.

## Which metric goes to which attribute

The second key the repository adds to `view.json`:

```json title="$TP/examples/two_pump/view.json (usd_attributes)"
--8<-- "two_pump_bindings/upstream/examples/two_pump/view.json:34:41"
```

The sample's Kit client only colors prims. This client also writes the values, as `aif:runtime:*` float attributes, in its own **anonymous session sublayer**. The printer tutorial did the same with `live:*` attributes; here the attribute names are configured, not hard-coded.

## Which color

The `scene` entries of `view.json` use the sample's two color modes:

```json title="$TP/examples/two_pump/view.json (scene)"
--8<-- "two_pump_bindings/upstream/examples/two_pump/view.json:15:25"
```

* **Pumps: `mode: state`.** Green when normal; P-101 turns **red** on a trip, P-102 turns **amber** while it runs as standby.
* **CDU: `mode: gradient`.** Blue at 313.15 K (40 °C), red at 323.15 K (50 °C), clamped outside.

## The USD client at three moments

`pipeline.py usd` feeds snapshots into the repository's `UsdBindings`, the class the headless USD client uses, on our scene:

```text
--8<-- "two_pump_bindings/outputs/10_usd.txt"
```

Read it from top to bottom:

* **Binding:** three identities, four placements. The sample's `match_bindings()` found them by `(bms, id)` in the composed `assetInfo`; no path appears in any configuration. The `wilo_asset` and `aif_location` keys are ignored because the catalog doesn't serve those systems.
* **Values only on physical placements.** `P_101_sym` has no values, so even a careless stage-wide sum of `aif:runtime:flow` can't count P-101 twice.
* **Colors on every placement.** At 190 s the symbol is red together with the pump.
* **t = 150 s:** everything green; the CDU at 315.6 K (42.45 °C) is mostly blue.
* **t = 190 s:** P-101 has tripped (red), the CDU is above 50 °C and clamped red.
* **t = 300 s:** P-102 runs at 3170 rpm (amber: no redundancy), the CDU is back to blue, and P-101 stays red because the trip is latched.

Here are the same three moments, rendered. The client's exported session layers are composed over our checkpoint, plus a small rig layer with lights, a floor and cameras:

| t = 150 s | t = 190 s | t = 300 s |
|---|---|---|
| ![Both pumps green before the trip](img/render_10_t150_loop.png) | ![P-101 red after the trip, P-102 still green](img/render_10_t190_loop.png) | ![P-101 red, P-102 amber while running as standby](img/render_10_t300_loop.png) |
| ![CDU blue-purple at 42.45 degC](img/render_10_t150_cdu.png) | ![CDU red, clamped above 50 degC](img/render_10_t190_cdu.png) | |

*Rendered with a local ovrtx render service by `scripts/render_scenes.py` (`render/rig.usda` holds the lights and cameras; no scene file is changed). Under this lighting P-102's amber reads as yellow. The CDU sits half below the floor because the minimal scene centers its box at z = 0. The P&ID symbol, a `BasisCurves` prim, did not appear in these ovrtx renders, so its red state is visible only in the client output above.*

The client can export what's in its session sublayers, so usdview can show the moment:

```text
--8<-- "two_pump_bindings/outputs/10_live_runtime.txt"
```

`out/ch10/live_view.usda` sublayers `live_runtime.usda` and `live_colors.usda` over our checkpoint: `usdview out/ch10/live_view.usda`.

## Where it lives

```mermaid
flowchart TB
  S["session layer"] -- sublayer --> V["aif-runtime-values.usda (anon)<br/>aif:runtime:*"]:::new
  S -- sublayer --> C["composable-display-colors.usda (anon)<br/>primvars:displayColor"]:::new
  S --> R["two_pump_bindings.usda → overlay → hall"]
  classDef new stroke:#d97706,stroke-width:3px
```

The color layer is the sample's `SceneColors` class, unchanged. It was moved out of the Kit extension so it runs with `usd-core`. When the scene changes (a rename, a muted layer), a scene notice marks the binding table dirty, and the client rematches on the next update. Chapter 12 relies on that.

## Try it yourself

```powershell
uv run scripts/pipeline.py usd --t 150 --t 190 --t 300 --stage checkpoints/10/two_pump_bindings.usda --export out/ch10
```

`validate_examples.py --repo` checks the same colors and values, and that no file on disk changed.

## Where we are

We've now seen every piece on its own: scene, contract, adapter, alarm owners, fault codes, values and colors. In Part 3 let's run them together, as separate processes, and watch the pump trip.

!!! question "Discussion"
    P-102's color follows `standbyRunning`, not `trip`. If P-102 tripped as well, what would the scene show? What would you change in `view.json`, and what in the contract?
