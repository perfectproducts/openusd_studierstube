# 07 · Inspect and mute layers

![Chapter 07 illustration](img/07.svg)

**Question.** Where does each opinion come from, and what happens when one integration is switched off?

**Start / result:** `checkpoints/07/` (the layers of 06, plus an optional conflict experiment).

## Inspect the prim stack

The **prim stack** lists every spec that contributes to a prim, strongest first:

```text
--8<-- "outputs/07_stack.txt"
```

Three `over` specs from the binding layers, the `def` from the factory, then the two referenced layers. In usdview, select the prim and open the *Layer Stack* / *Composition* tab to see the same list.

## Mute one integration at a time

Muting removes a layer from composition **without editing any file**. In Python:

```python
from pxr import Usd
stage = Usd.Stage.Open("checkpoints/07/twin.usda")
erp = next(l.identifier for l in stage.GetUsedLayers() if l.identifier.endswith("erp_binding.usda"))
stage.MuteLayer(erp)       # MuteLayer expects the layer *identifier*, a resolved path
stage.UnmuteLayer(erp)
```

`scripts/inspect_bindings.py --mute` does exactly this, looking layers up by file name. (In usdview: *Layer Stack* tab, right-click a layer, *Mute Layer*.)

```text
--8<-- "outputs/07_mute_erp.txt"
```

```text
--8<-- "outputs/07_mute_fleet_maintenance.txt"
```

**Expected:** only the muted systems' IDs disappear. The serial number and the geometry (same prim count, same bounds) stay. An ERP lookup now reports **UNMATCHED**; it does not fall back to some other ID.

## Optional: a conflicting opinion

`conflict_experiment.usda` is a misconfigured layer that re-issues the fleet ID. `twin_conflict.usda` stacks it on top of the normal twin:

```usda title="checkpoints/07/conflict_experiment.usda"
--8<-- "checkpoints/07/conflict_experiment.usda"
```

```text
--8<-- "outputs/07_conflict.txt"
```

The stronger layer wins **the same leaf** (`sourceIds.print_farm.id` becomes `PRN-99`), and every other key survives. Composition does not warn you. Use the prim stack to find out who said it.

## Composition

```mermaid
flowchart TB
  C["twin_conflict.usda"] -- 1 --> X["conflict_experiment.usda<br/>print_farm/PRN-99"]:::new
  C -- 2 --> R["twin.usda"]
  R -- 1 --> M["maintenance_binding.usda"]
  R -- 2 --> E["erp_binding.usda (try muting)"]
  R -- 3 --> B["fleet_binding.usda"]
  R -- 4 --> F["factory.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

## Scene-level overs depend on the path

The binding layers say `over "World" / "Factory" / "Printer_01"`. If the factory renames or moves the prim, those overs no longer land on it. They create an orphan, undefined `over` at the old path, and the printer silently loses its identities. `validate_examples.py` checks this by renaming `Printer_01` to `Printer_A` in an in-memory copy of the factory.

So: moving a prim means moving its binding opinions too. The *lookup* by composed ID (chapter 08) does not depend on the path, but the *authored layers* do. Chapter 18 shows the alternative: binding layers that travel with the asset.

## Try it

```powershell
uv run scripts/inspect_bindings.py checkpoints/07/twin.usda --stack /World/Factory/Printer_01
uv run scripts/inspect_bindings.py checkpoints/07/twin.usda --mute erp_binding.usda --resolve erp EQ-4711
uv run scripts/inspect_bindings.py checkpoints/07/twin_conflict.usda
```

**Unchanged:** every file. Muting is a property of the open stage, not of the layers.

!!! question "Discussion"
    A conflict produced no error, only a different value. Where in your pipeline would you detect that two integrations claim different IDs for the same system?
