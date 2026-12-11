---
hide:
  - toc
---

# 14 · Presentation knowledge

![Chapter 14 illustration](img/14.svg)

In the last chapter we taught the edge when a temperature is an alarm. Now let's decide how a temperature should *look* in the 3D scene, and who gets to decide that.

**You start with:** chapter 13, the shop still running. **New:** [`contracts/base_14/view.json`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/contracts/base_14/view.json) (a `scene` entry with `display_color`).

## Add a color gradient to the view

Let's extend the view configuration with a `scene` entry:

```json title="contracts/base_14/view.json"
--8<-- "contracts/base_14/view.json"
```

`display_color` with `mode: gradient` is the sample's own presentation option. It maps 40 °C → blue and 60 °C → red, interpolates linear RGB in between, clamps outside the range, and uses grey for a missing value. Notice that the entry refers to the **source identity** `(print_farm, PRN-01)`, never to a prim path. We apply it to the running edge just like the rule in chapter 13:

```powershell
uv run python reference_sample/reference.py configure --set contracts/base_14 --bindings contracts/base_14/bindings.json --state .runtime/printer
```

(On Windows: `live_contract.bat base_14`.) A view-only change keeps retained readings. The edge monitor shows the new revision, a *scene colours* line in the contract panel, and a coloured dot next to `PRN-01`'s temperature: the colour `view.json` assigns to the current reading.

Before we run the client, let's see what the gradient does. Move the temperature and switch `view.json` off and on:

<div class="twin-widget" data-widget="view"></div>

*A browser simulation of the same logic, so you can explore it before running the scripts.*


## Let the client paint the StatusLight

Now [`live_state.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/live_state.py) has something to draw. It reads the view (from the SSE snapshot, or `--view` offline), computes the color and writes `primvars:displayColor` on `<bound prim>/StatusLight`, in a **private anonymous layer under the session layer**.

Keep the shop running and restart the client of chapter 12 on this chapter's checkpoint, so that it picks up the view from the stream's snapshot:

```powershell
uv run scripts/live_state.py listen checkpoints/14/twin.usda --state .runtime/printer
```

Now drag `PRN-01`'s setpoint in the fleet manager through the range, and stop at a few temperatures. When you stop the client with Ctrl+C, the last line shows the colour of the status light, for example `StatusLight=(0.649, 0.094, 0.28)` at 54 °C:

| Reading | Color | Alarm (from the edge) |
|---|---|---|
| 35 °C | blue (clamped) | no |
| 50 °C | purple, halfway | no |
| **60 °C** | **red** | **no** |
| 65 °C | red | yes |

Look at the 60 °C row: **the gradient is independent of the alarm.** At exactly 60 °C the light is fully red while the alarm is false. Presentation and policy are configured separately, and that is intended.

## See it in 3D

Numbers are fine, but this is the moment to look at the printer. The live viewer of [the setup page](setup.md#the-live-print-shop-part-2-onwards) follows the same stream and colours the status light the same way, from the same `view.json`:

```powershell
.venv-viewer/Scripts/python ovui_viewer/viewer.py checkpoints/14/twin.usda --state .runtime/printer
```

(On Windows: `live_3d.bat checkpoints\14\twin.usda`.) Drag the setpoint, or click **Heat spike**, and the light on printer 1 turns from blue to red in the room. It needs an NVIDIA RTX GPU; without one, write a snapshot with the client (`live_state.py listen ... --snapshot out/ch14_snapshot`) and open it in usdview: `usdview out/ch14_snapshot/view.usda`. The composed `presentation.usda` contains only:

```usda
over "World" { over "Shopfloor" { over "Printer_01" { over "StatusLight" {
    color3f[] primvars:displayColor = [(0.9, 0.05, 0.02)]
} } } }
```

And here is such a snapshot rendered with ovrtx. The geometry is untouched, only the `StatusLight` turned red at 65 °C:

![The printer with a red StatusLight at 65 °C, rendered from the chapter 14 snapshot](img/render_14_status.png)

??? example "Without the live apps: four recorded readings"

    [`make_events.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/make_events.py) prints the [`offline_edge.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/offline_edge.py) commands it runs.

    ```powershell
    uv run scripts/make_events.py 14
    uv run scripts/live_state.py apply checkpoints/14/twin.usda out/ch14_events.jsonl --view contracts/base_14/view.json --snapshot out/ch14_snapshot
    ```

    ```text
    --8<-- "outputs/14_apply.txt"
    ```

## Why we color a StatusLight, and not the printer

The sample's Kit client colors **every renderable descendant** of a bound prim. Its demo cylinders have no material. Our printer meshes (certainly the SimReady ones) are **material-bound**, and a bound material usually ignores `displayColor`, so recoloring them would show nothing. That's why we added the `StatusLight` sphere back in chapter 01: it has no material and sits at a stable path outside the geometry, so it responds reliably. Chapter 18 relies on that path staying the same when the geometry changes.

## See how it composes

The color lands in its own anonymous layer below the session layer, on top of everything authored on disk:

```mermaid
flowchart TB
  P["presentation layer (anonymous)<br/>StatusLight displayColor"]:::new
  S["session layer<br/>live:chamberTemperature"] -- sublayer --> P
  S --> R["twin.usda → binding layers → shop floor"]
  V["view.json display_color"] -.-> P
  classDef new stroke:#d97706,stroke-width:3px
```

**Unchanged:** all files on disk, including the grey `displayColor` authored in `printer_type.usda`. Remove the presentation layer and the grey is back.

## Where we are

Our printer now shows its chamber temperature as a color, driven by a view configuration that knows only source identities. That completes the path from a native record to a colored light on the right prim. To close Part 2, let's add two more consumers of the same events, a [dashboard and a historian](consumers.md), and check that all three agree. After that, Part 3 extends the twin by composition, beginning with a second measurement in [chapter 15](15-additional-measurement.md).

!!! question "Discussion"
    A color-blind operator, a night-shift dashboard and a VR walkthrough want different palettes. Which file changes for each, and which stays shared?
