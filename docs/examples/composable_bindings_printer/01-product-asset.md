# 01 · Reusable product asset

![Chapter 01 illustration](img/01.svg)

**Question.** What does *every* printer of this model have in common, and how do we describe that once?

**Start.** Nothing. **Result:** `checkpoints/01/`.

## What we add

`printer_type.usda` describes the **product type**: one root prim `/Printer` (an `Xform`, `kind = "component"`) with

* `Geometry`, a reference to the printer geometry, and
* `StatusLight`, a small, neutral, **unmaterialed** sphere on the top front corner. It stays at this path for the rest of the tutorial and will show live state in chapter 14.

```usda title="checkpoints/01/printer_type.usda"
--8<-- "checkpoints/01/printer_type.usda"
```

The geometry reference goes through one small layer, `assets/printer_detailed.usda`, which points at either the procedural fallback or the SimReady asset ([setup](index.md#the-printer-geometry)). The rest of the tutorial never needs to know which one is active.

```usda title="assets/printer_detailed.usda (default)"
--8<-- "assets/printer_detailed.usda"
```

## Check the source asset before referencing it

A reference brings in prims, but **no stage metadata**: OpenUSD does not convert `metersPerUnit` or `upAxis` across a reference. So check the source first. For the SimReady printer (package 2026.10.09):

| Property | Value | Consequence |
|---|---|---|
| `defaultPrim` | `/RootNode`, `kind = component` | referenced without a prim path; demoted to `subcomponent` (see below) |
| `metersPerUnit` / `upAxis` | `1` / `Z` | matches our stages, so no correction transform |
| bounds | about (−0.50, −0.50, 0) … (0.52, 0.50, 1.65) m | origin on the floor at the footprint centre |
| extras | PhysX/MuJoCo/Newton variant sets, 4 instanced rigid bodies | left untouched |

If a source used centimetres or Y-up, the normalizing transform would go into `printer_detailed.usda`, never into the product type. The fallback printer uses the same frame and size.

!!! note "Model hierarchy"
    The SimReady root is itself a `component`. Under our `/Printer` component it must not be a model again, so the layer written by `fetch_assets.py` authors a stronger `kind = "subcomponent"` on `Geometry`. `validate_examples.py` checks this.

## Composition

```mermaid
flowchart LR
  T["printer_type.usda<br/>/Printer (component)"]:::new -. reference .-> D["assets/printer_detailed.usda<br/>/Geometry"]
  D -. reference .-> F["procedural_printer.usda<br/>or SimReady asset"]
  classDef new stroke:#2563eb,stroke-width:3px
```

## Composed result

```text
--8<-- "outputs/01_tree.txt"
```

## Try it

```powershell
uv run scripts/inspect_bindings.py checkpoints/01/printer_type.usda --tree 3
usdview checkpoints/01/printer_type.usda      # if available
```

**Expected:** one printer about 1.0 × 1.0 × 1.65 m standing on the origin, and a grey sphere just above its top front corner. There is no serial number and no source ID anywhere.

**This is a type, not a printer.** Nothing in this file says *which* printer this is. A thousand physical printers can reference it.

<a href="../files/checkpoints/01/printer_type.usda" download>Download printer_type.usda</a>

!!! question "Discussion"
    Which properties belong to every printer of this model, and which only look shared because we have only one printer so far?
