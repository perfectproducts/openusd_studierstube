---
hide:
  - toc
---

# 01 · Reusable product asset

![Chapter 01 illustration](img/01.svg)

We start with an empty folder and one question: what does *every* printer of this model have in common, and how do we describe that once? Let's answer it by writing a **product type**, a single file that a thousand physical printers can reference later.

**You start with:** nothing. **You end with:** `checkpoints/01/`.

## Write the product type

Let's create `printer_type.usda` with one root prim, `/Printer`. We make it an `Xform` with `kind = "component"`, and give it two children:

* `Geometry`, a reference to the printer geometry, and
* `StatusLight`, a small, neutral, **unmaterialed** sphere on the top front corner. We'll keep it at this path for the rest of the tutorial, and in chapter 14 it will start showing live state.

```usda title="checkpoints/01/printer_type.usda"
--8<-- "checkpoints/01/printer_type.usda"
```

Notice that the geometry reference doesn't point at a model directly. It goes through one small indirection layer, `assets/printer_detailed.usda`, which points at either the procedural fallback or the SimReady asset ([setup](setup.md#the-printer-geometry-and-the-rooms-furniture)). That way the rest of the tutorial never needs to know which one is active:

```usda title="assets/printer_detailed.usda (default)"
--8<-- "assets/printer_detailed.usda"
```

## Check the source asset before we reference it

Before we trust that reference, let's look at what it brings in. A reference brings in prims, but **no stage metadata**: OpenUSD does not convert `metersPerUnit` or `upAxis` across a reference. So we check the source first. For the SimReady printer (package 2026.10.09) we find:

| Property | Value | Consequence |
|---|---|---|
| `defaultPrim` | `/RootNode`, `kind = component` | referenced without a prim path; demoted to `subcomponent` (see below) |
| `metersPerUnit` / `upAxis` | `1` / `Z` | matches our stages, so no correction transform |
| bounds | about (−0.50, −0.50, 0) … (0.52, 0.50, 1.65) m | origin on the floor at the footprint centre |
| extras | PhysX/MuJoCo/Newton variant sets, 4 instanced rigid bodies | left untouched |

Good news: units and up axis already match. If a source used centimetres or Y-up, we would put the normalizing transform into `printer_detailed.usda`, never into the product type. The fallback printer uses the same frame and size, so either choice works.

!!! note "Model hierarchy"
    The SimReady root is itself a `component`. Under our `/Printer` component it must not be a model again, so the layer written by [`fetch_assets.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/fetch_assets.py) authors a stronger `kind = "subcomponent"` on `Geometry`. [`validate_examples.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_examples.py) checks this.

## See how it composes

Here is the composition we've just built: our new product type references the indirection layer, which in turn references the actual geometry.

```mermaid
flowchart LR
  T["printer_type.usda<br/>/Printer (component)"]:::new -. reference .-> D["assets/printer_detailed.usda<br/>/Geometry"]
  D -. reference .-> F["procedural_printer.usda<br/>or SimReady asset"]
  classDef new stroke:#2563eb,stroke-width:3px
```

And this is the composed result:

```text
--8<-- "outputs/01_tree.txt"
```

## Try it yourself

Now let's open the file and look at it:

```powershell
uv run scripts/inspect_bindings.py checkpoints/01/printer_type.usda --tree 3
usdview checkpoints/01/printer_type.usda      # if available
```

**You should see** one printer about 1.0 × 1.0 × 1.65 m standing on the origin, and a grey sphere just above its top front corner. There is no serial number and no source ID anywhere.

Here is what that looks like with the SimReady printer, rendered with ovrtx. The grey sphere is our `StatusLight`:

=== "Door side"

    ![The SimReady printer rendered from the door side, with the grey status light on the top corner](img/render_simready_front.png)

=== "Back"

    ![The SimReady printer rendered from the back](img/render_simready_back.png)

<a href="../files/checkpoints/01/printer_type.usda" download>Download printer_type.usda</a>

## Where we are

We now have a **type, not a printer**. Nothing in this file says *which* printer this is, and that's exactly what we want: a thousand physical printers can reference it. In the next chapter, let's buy our first printer and give it an identity of its own.

!!! question "Discussion"
    Which properties belong to every printer of this model, and which only look shared because we have only one printer so far?
