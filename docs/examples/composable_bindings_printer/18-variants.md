---
hide:
  - toc
---

# 18 · Same entity, alternative representations

![Chapter 18 illustration](img/18.svg)

In the last chapter we added a second printer of the same type. Now let's look at one printer from several angles: planning wants boxes, simulation wants colliders, operations wants the detailed model, all for *the same printer*. Let's switch representations without touching identity.

**You start with:** `checkpoints/17/`. **You end with:** `checkpoints/18/`.

## Add a variant set to the product type

Let's put the representations where all printers can share them, on the product type:

```usda title="checkpoints/18/printer_type.usda"
--8<-- "checkpoints/18/printer_type.usda"
```

A few rules we followed here:

* The original `Geometry` reference moved **into** the `detailed` variant. No `Geometry` spec is left outside the variant set ([`validate_examples.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_examples.py) checks the layer). A local opinion outside the variants would be stronger than any variant and would quietly win.
* `StatusLight` stays **outside** the variant set, with the same transform as in chapter 01. Identity and bindings live on the physical asset and the binding layers, placement lives in the shop-floor layer. None of them is affected by the switch.
* All three representations share one frame: Z-up, meters, origin on the floor, 1.0 × 1.0 × 1.65 m.
* `simplified` reuses the **procedural printer** (`assets/procedural_printer.usda`), the box-built stand-in from [setup](setup.md): a few boxes for cabinet, chamber, lid and gantry instead of the SimReady asset's detailed meshes and materials. That is enough for a planning view, which cares about footprint and height. Without the SimReady download, `detailed` falls back to the same procedural printer, so the two look alike until you run [`scripts/fetch_assets.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/fetch_assets.py).
* `simulation` is labeled honestly: [`printer_simulation.usda`](#the-representation-assets) is a **collision proxy**, two boxes with `PhysicsCollisionAPI`, no rigid body, mass or joints, and not run in a physics engine. (The SimReady asset itself also ships physics variants, which are a separate matter.)
* One set with mutually exclusive choices is deliberate here. If level of detail and physics became independent, use two variant sets instead.

So the line between inside and outside the variant set is the line between *how we show the printer* and *which printer it is*:

| Varies with the representation (inside the variant set) | Stays stable (outside the variant set) |
|---|---|
| geometry | serial number |
| representation-specific materials | source-system bindings |
| collision shapes | `StatusLight` and its path |
| physics authoring | live telemetry in the session layer |
| | placement on the shop floor |

Let's switch between the three representations of `Printer_01`. The images are real ovrtx renders; notice that the `StatusLight` stays in the same spot and nothing on the identity side changes:

<div class="twin-widget" data-widget="variants" markdown>

![Detailed representation: the SimReady printer](img/render_18_detailed.png)

![Simplified representation: the procedural printer, built from boxes with the same footprint and height](img/render_18_simplified.png)

![Simulation representation: the green collision proxy](img/render_18_simulation.png)

</div>

## Select a representation per application

Now let's play the planning application. It authors only a selection, in its own layer, `planning_view.usda`, composed above the shop floor:

```usda title="checkpoints/18/planning_view.usda"
--8<-- "checkpoints/18/planning_view.usda"
```

```usda title="checkpoints/18/twin.usda"
--8<-- "checkpoints/18/twin.usda"
```

```text
--8<-- "outputs/18_tree.txt"
```

If we mute `planning_view.usda`, the type's default `detailed` returns:

```text
--8<-- "outputs/18_without_planning.txt"
```

## Select a representation at runtime

An application can also switch at runtime. Let's author the selection in the session layer and check that the identity didn't move:

```python
printer = stage.GetPrimAtPath("/World/Shopfloor/Printer_01")
variant = printer.GetVariantSet("representation")
before = printer.GetAssetInfo()
with Usd.EditContext(stage, stage.GetSessionLayer()):
    variant.SetVariantSelection("simulation")
assert printer.GetAssetInfo() == before
```

[`scripts/variant_demo.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/variant_demo.py) cycles through all three representations with a simulated live temperature on the prim:

```text
--8<-- "outputs/18_variants.txt"
```

**You should see (and we observed)** the `Geometry` children change, while the size, the identity, the `StatusLight`, the live value and the index lookup stay the same. `Printer_02` keeps its own selection. [`validate_examples.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_examples.py) also opens two independent stages on the same files and selects different representations in each.

## See how it composes

The selection can come from three places, and the diagram shows all of them:

```mermaid
flowchart TB
  R["twin.usda"] -- sublayer --> PV["planning_view.usda<br/>representation = simplified"]:::new
  R -- sublayer --> F["shopfloor.usda"]
  S["session layer<br/>runtime selection"] --> R
  F -. reference .-> P["printer_01.usda"] -. reference .-> T["printer_type.usda<br/>{representation}"]:::new
  T -- detailed --> D["printer_detailed.usda"]
  T -- simplified --> SI["printer_simplified.usda<br/>→ procedural_printer.usda"]
  T -- simulation --> SM["printer_simulation.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

The selection is the strongest opinion for `variants` on the prim: session over `planning_view.usda` over the default authored in the type.

## Optional: let the bindings travel with the asset

Chapter 07 showed that scene-level overs depend on the path. Let's try the alternative: compose the binding opinions **into the physical asset's own layer stack**, at `/Printer`, so they move wherever the asset is referenced. We do this as a separate, explicit refactor in `checkpoints/18/asset_local/`. The main checkpoints are deliberately left as they are.

=== "printer_01_bindings.usda"

    ```usda
    --8<-- "checkpoints/18/asset_local/printer_01_bindings.usda"
    ```

=== "printer_01_local.usda"

    ```usda
    --8<-- "checkpoints/18/asset_local/printer_01_local.usda"
    ```

=== "lab.usda (another scene, another path)"

    ```usda
    --8<-- "checkpoints/18/asset_local/lab.usda"
    ```

```text
--8<-- "outputs/18_asset_local.txt"
```

Trade-off: the binding now travels, but each integration must write into an asset-level layer rather than a scene-level one. Ownership moves from the scene integrator to the asset publisher.

## The representation assets

For reference, here are the two new representation assets, and the procedural printer that `simplified` references:

??? note "assets/printer_simplified.usda, assets/procedural_printer.usda and assets/printer_simulation.usda"

    ```usda
    --8<-- "assets/printer_simplified.usda"
    ```

    ```usda
    --8<-- "assets/procedural_printer.usda"
    ```

    ```usda
    --8<-- "assets/printer_simulation.usda"
    ```

## Compare chapter 17 and chapter 18

| | Chapter 17 | Chapter 18 |
|---|---|---|
| Situation | same **type**, different **entities** | same **entity**, different **representations** |
| Mechanism | two physical assets referencing one type | one variant set on the type |
| Identity | different per printer | unchanged by the switch |
| Who chooses | the shop-floor layout | each application (layer or session) |

## Where we are

We've reached the end of Part 3. One printer type with three representations, two physical printers with their own identities, three source systems bound by composition, and live readings that find their prim without a hard-coded mapping. Now that we've built every piece, let's step back and look at the whole picture in the [architecture overview](architecture.md), then put it all to use in the [hands-on recap](exercises.md).

!!! question "Discussion"
    The selection lives in `planning_view.usda`. Could a *measurement* ever legitimately choose a representation (for example "show the collision proxy while the printer is in an alarm state")? Where would that logic live?
