# 14 · Presentation knowledge

![Chapter 14 illustration](img/14.svg)

**Question.** How should a temperature *look* in the 3D scene, and who decides?

**Start:** chapter 13. **New:** `contracts/base_14/view.json` (a `scene` entry with `display_color`).

## The view configuration

```json title="contracts/base_14/view.json"
--8<-- "contracts/base_14/view.json"
```

`display_color` with `mode: gradient` is the sample's own presentation option. It maps 40 °C → blue and 60 °C → red, interpolates linear RGB in between, clamps outside the range, and uses grey for a missing value. The entry refers to the **source identity** `(print_farm, PRN-01)`, never to a prim path. Apply it like the rule in chapter 13:

```powershell
python $CB/reference.py configure --set contracts/base_14 --state .runtime/printer
```

A view-only change keeps retained readings.

## The client paints the stable StatusLight

`live_state.py` reads the view (from the SSE snapshot, or `--view` offline), computes the color and writes `primvars:displayColor` on `<bound prim>/StatusLight`, in a **private anonymous layer under the session layer**:

```text
--8<-- "outputs/14_apply.txt"
```

| Reading | Color | Alarm (from the edge) |
|---|---|---|
| 35 °C | blue (clamped) | no |
| 50 °C | purple, halfway | no |
| **60 °C** | **red** | **no** |
| 65 °C | red | yes |

**The gradient is independent of the alarm.** At exactly 60 °C the light is fully red while the alarm is false. Presentation and policy are configured separately, and that is intended.

The snapshot folder written by `--snapshot` lets usdview show this moment: `usdview out/ch14_snapshot/view.usda`. The composed `presentation.usda` contains only:

```usda
over "World" { over "Factory" { over "Printer_01" { over "StatusLight" {
    color3f[] primvars:displayColor = [(0.9, 0.05, 0.02)]
} } } }
```

## Why a StatusLight, and not the printer?

The sample's Kit client colors **every renderable descendant** of a bound prim. Its demo cylinders have no material. Our printer meshes (certainly the SimReady ones) are **material-bound**, and a bound material usually ignores `displayColor`, so recoloring them would show nothing. The `StatusLight` sphere from chapter 01 has no material and sits at a stable path outside the geometry, so it responds reliably. Chapter 18 relies on that path staying the same when the geometry changes.

## Composition

```mermaid
flowchart TB
  P["presentation layer (anonymous)<br/>StatusLight displayColor"]:::new
  S["session layer<br/>live:chamberTemperature"] -- sublayer --> P
  S --> R["twin.usda → binding layers → factory"]
  V["view.json display_color"] -.-> P
  classDef new stroke:#d97706,stroke-width:3px
```

**Unchanged:** all files on disk, including the grey `displayColor` authored in `printer_type.usda`. Remove the presentation layer and the grey is back.

!!! question "Discussion"
    A color-blind operator, a night-shift dashboard and a VR walkthrough want different palettes. Which file changes for each, and which stays shared?
