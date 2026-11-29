# 18 · Same entity, alternative representations

![Chapter 18 illustration](img/18.svg)

**Question.** Planning wants boxes, simulation wants colliders, operations wants the detailed model, all for *the same printer*. How do we switch representations without touching identity?

**Start:** `checkpoints/17/`. **Result:** `checkpoints/18/`.

## A variant set on the product type

```usda title="checkpoints/18/printer_type.usda"
--8<-- "checkpoints/18/printer_type.usda"
```

Rules followed here:

* The original `Geometry` reference moved **into** the `detailed` variant. No `Geometry` spec is left outside the variant set (`validate_examples.py` checks the layer). A local opinion outside the variants would be stronger than any variant and would quietly win.
* `StatusLight` stays **outside** the variant set, with the same transform as in chapter 01. Identity and bindings live on the physical asset and the binding layers, placement lives in the factory. None of them is affected by the switch.
* All three representations share one frame: Z-up, meters, origin on the floor, 1.0 × 1.0 × 1.65 m.
* `simulation` is labeled honestly: [`printer_simulation.usda`](#the-representation-assets) is a **collision proxy**, two boxes with `PhysicsCollisionAPI`, no rigid body, mass or joints, and not run in a physics engine. (The SimReady asset itself also ships physics variants, which are a separate matter.)
* One set with mutually exclusive choices is deliberate here. If level of detail and physics became independent, use two variant sets instead.

## Select per application: `planning_view.usda`

A planning application authors only a selection, in its own layer, composed above the factory:

```usda title="checkpoints/18/planning_view.usda"
--8<-- "checkpoints/18/planning_view.usda"
```

```usda title="checkpoints/18/twin.usda"
--8<-- "checkpoints/18/twin.usda"
```

```text
--8<-- "outputs/18_tree.txt"
```

Mute `planning_view.usda` and the type's default `detailed` returns:

```text
--8<-- "outputs/18_without_planning.txt"
```

## Select at runtime, in the session layer

```python
printer = stage.GetPrimAtPath("/World/Factory/Printer_01")
variant = printer.GetVariantSet("representation")
before = printer.GetAssetInfo()
with Usd.EditContext(stage, stage.GetSessionLayer()):
    variant.SetVariantSelection("simulation")
assert printer.GetAssetInfo() == before
```

`scripts/variant_demo.py` cycles through all three representations with a simulated live temperature on the prim:

```text
--8<-- "outputs/18_variants.txt"
```

**Expected (and observed):** the `Geometry` children change, while the size, the identity, the `StatusLight`, the live value and the index lookup stay the same. `Printer_02` keeps its own selection. `validate_examples.py` also opens two independent stages on the same files and selects different representations in each.

## Composition

```mermaid
flowchart TB
  R["twin.usda"] -- sublayer --> PV["planning_view.usda<br/>representation = simplified"]:::new
  R -- sublayer --> F["factory.usda"]
  S["session layer<br/>runtime selection"] --> R
  F -. reference .-> P["printer_01.usda"] -. reference .-> T["printer_type.usda<br/>{representation}"]:::new
  T -- detailed --> D["printer_detailed.usda"]
  T -- simplified --> SI["printer_simplified.usda"]
  T -- simulation --> SM["printer_simulation.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

The selection is the strongest opinion for `variants` on the prim: session over `planning_view.usda` over the default authored in the type.

## Optional refactor: bindings that travel with the asset

Chapter 07 showed that scene-level overs depend on the path. The alternative is to compose the binding opinions **into the physical asset's own layer stack**, at `/Printer`, so they move wherever the asset is referenced. This is shown as a separate, explicit refactor in `checkpoints/18/asset_local/`. The main checkpoints are deliberately left as they are.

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

??? note "assets/printer_simplified.usda and assets/printer_simulation.usda"

    ```usda
    --8<-- "assets/printer_simplified.usda"
    ```

    ```usda
    --8<-- "assets/printer_simulation.usda"
    ```

## Chapter 17 vs. chapter 18

| | Chapter 17 | Chapter 18 |
|---|---|---|
| Situation | same **type**, different **entities** | same **entity**, different **representations** |
| Mechanism | two physical assets referencing one type | one variant set on the type |
| Identity | different per printer | unchanged by the switch |
| Who chooses | the factory layout | each application (layer or session) |

!!! question "Discussion"
    The selection lives in `planning_view.usda`. Could a *measurement* ever legitimately choose a representation (for example "show the collision proxy while the printer is in an alarm state")? Where would that logic live?
