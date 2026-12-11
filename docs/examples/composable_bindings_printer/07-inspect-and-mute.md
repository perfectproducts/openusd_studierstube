---
hide:
  - toc
---

# 07 · Inspect and mute layers

![Chapter 07 illustration](img/07.svg)

In the last chapter we stacked three binding layers onto one prim. Now let's find out where each opinion comes from, and what happens when we switch one integration off.

**You start with:** `checkpoints/07/` (the layers of 06, plus an optional conflict experiment). **You end with:** the same files, unchanged.

## Inspect the prim stack

Let's start with the **prim stack**. It lists every spec that contributes to a prim, strongest first:

```text
--8<-- "outputs/07_stack.txt"
```

We see three `over` specs from the binding layers, the `def` from the shop floor, then the two referenced layers. In usdview, select the prim and open the *Layer Stack* / *Composition* tab to see the same list.

## Mute one integration at a time

Now let's switch an integration off. Muting removes a layer from composition **without editing any file**. In Python:

```python
from pxr import Usd
stage = Usd.Stage.Open("checkpoints/07/twin.usda")
erp = next(l.identifier for l in stage.GetUsedLayers() if l.identifier.endswith("erp_binding.usda"))
stage.MuteLayer(erp)       # MuteLayer expects the layer *identifier*, a resolved path
stage.UnmuteLayer(erp)
```

[`scripts/inspect_bindings.py --mute`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/inspect_bindings.py) does exactly this, looking layers up by file name. (In usdview: *Layer Stack* tab, right-click a layer, *Mute Layer*.)

```text
--8<-- "outputs/07_mute_erp.txt"
```

```text
--8<-- "outputs/07_mute_fleet_maintenance.txt"
```

**You should see** only the muted systems' IDs disappear. The serial number and the geometry (same prim count, same bounds) stay. An ERP lookup now reports **UNMATCHED**; it does not fall back to some other ID.

!!! note "Muting is not saved"
    Muting belongs to the stage you have open, not to any file. `MuteLayer` writes nothing into the layers, not even into the session layer, and marks no layer as changed, so saving has nothing to keep. Open `twin.usda` again, or open a second stage on the same files, and the ERP IDs are back. The same holds for muting in usdview: close it, and the layer is unmuted. To switch an integration off for good, remove its sublayer from `twin.usda`.

    One exception to watch out for: flattening or exporting the composed stage *while* a layer is muted (`stage.Flatten()`, `stage.Export()`, *File › Save Flattened As* in usdview) bakes in the result without that layer. The flattened file has no ERP IDs at all, and nothing in it says that they were muted.

Let's get a feel for it first. Untick a binding layer and watch what is left of the composed `assetInfo`:

<div class="twin-widget" data-widget="bindings"></div>

*A browser simulation of the same logic, so you can explore it before running the scripts.*

## Optional: provoke a conflict

Now let's see what happens when two layers disagree. `conflict_experiment.usda` is a misconfigured layer that re-issues the fleet ID. `twin_conflict.usda` stacks it on top of the normal twin:

```usda title="checkpoints/07/conflict_experiment.usda"
--8<-- "checkpoints/07/conflict_experiment.usda"
```

```text
--8<-- "outputs/07_conflict.txt"
```

The stronger layer wins **the same leaf** (`sourceIds.print_farm.id` becomes `PRN-99`), and every other key survives. Composition does not warn you. Use the prim stack to find out who said it.

## See how it composes

Here is the conflict setup: the experiment layer sits above the complete twin.

```mermaid
flowchart TB
  C["twin_conflict.usda"] -- 1 --> X["conflict_experiment.usda<br/>print_farm/PRN-99"]:::new
  C -- 2 --> R["twin.usda"]
  R -- 1 --> M["maintenance_binding.usda"]
  R -- 2 --> E["erp_binding.usda (try muting)"]
  R -- 3 --> B["fleet_binding.usda"]
  R -- 4 --> F["shopfloor.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

## Rename the prim and watch the bindings fall off

There's one more thing to notice. The binding layers say `over "World" / "Shopfloor" / "Printer_01"`. If the shop-floor layout renames or moves the prim, those overs no longer land on it. They create an orphan, undefined `over` at the old path, and the printer silently loses its identities. [`validate_examples.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_examples.py) checks this by renaming `Printer_01` to `Printer_A` in an in-memory copy of the shop floor.

So moving a prim means moving its binding opinions too. The *lookup* by composed ID (chapter 08) does not depend on the path, but the *authored layers* do. Chapter 18 shows the alternative: binding layers that travel with the asset.

## Try it yourself

```powershell
uv run scripts/inspect_bindings.py checkpoints/07/twin.usda --stack /World/Shopfloor/Printer_01
uv run scripts/inspect_bindings.py checkpoints/07/twin.usda --mute erp_binding.usda --resolve erp EQ-4711
uv run scripts/inspect_bindings.py checkpoints/07/twin_conflict.usda
```

## Where we are

We can now trace every opinion to its layer and switch integrations on and off, and we didn't change a single file to do it: muting is a property of the open stage, not of the layers. Now that we trust the composed IDs, let's use them. In the next chapter we'll resolve a `(source, id)` pair to its prim without a hand-maintained lookup table.

!!! question "Discussion"
    A conflict produced no error, only a different value. Where in your pipeline would you detect that two integrations claim different IDs for the same system?
