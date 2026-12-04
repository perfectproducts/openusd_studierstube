---
hide:
  - toc
---

# 03 · A second placement: the P&ID symbol

![Chapter 03 illustration](img/03.svg)

!!! abstract "In the project: P&ID drafter · phase 2, Design"
    Process engineering draws the piping diagram in parallel with the 3D plan. Operators will read the plant through it, so it has its own owner and its own layer, even though it shows the same pump. See [who brings what](00-who-brings-what.md).

In the last chapter the planner placed the pumps in 3D. Operators also read the plant as a piping and instrumentation diagram (P&ID), and in this scene the diagram lives in the same stage. Let's add P-101's symbol and see what that does to "one pump".

**You start with:** `checkpoints/02/`. **You end with:** `checkpoints/03/` with `schematics.usda`.

## The drafter's layer

```usda title="checkpoints/03/schematics.usda"
--8<-- "two_pump_bindings/checkpoints/03/schematics.usda"
```

The symbol is a small diamond, a `BasisCurves` under `/AIF/Schematics/FWS_PID`. It carries the **same location ID** as the 3D pump, and `role = "symbol"`.

```usda title="checkpoints/03/AIF_Hall1.usda"
--8<-- "two_pump_bindings/checkpoints/03/AIF_Hall1.usda"
```

## One entity, two placements

Now two prims stand for P-101:

```text
--8<-- "two_pump_bindings/outputs/03_ids.txt"
```

That's intended, and it is the first real difference from the printer tutorial. A placement is *where* an entity appears; the entity is *what* it is. Anything that counts or sums ("how many pumps?", "total flow") has to count **entities**, not prims. Otherwise the symbol makes P-101 count twice.

`role` is how the repository tells the two apart later. Values such as speed or flow go only to `physical` placements, while colors go to every placement, so the symbol turns red together with the pump (chapter 10).

!!! note "`role` is not a source system"
    Every other key under `sourceIds` is a dictionary with an `id`. `role` is a plain string, a convention of this repository, not of the sample. The sample's `source_ids()` only accepts dictionaries with a string `id`, so it skips `role` without complaint. `inspect_scene.py` marks it as a plain value.

## See how it composes

```mermaid
flowchart TB
  R["AIF_Hall1.usda"] -- sublayer 1 --> S["schematics.usda<br/>P_101_sym · role = symbol"]:::new
  R -- sublayer 2 --> P["as_planned.usda"]
  P -. reference .-> T["pump_type.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

The schematics layer only adds new prims, so its position in the stack doesn't matter yet.

## Try it yourself

```powershell
uv run scripts/inspect_scene.py checkpoints/03/AIF_Hall1.usda --ids
```

<a href="../files/checkpoints/03/schematics.usda" download>schematics.usda</a>

## Where we are

P-101 now has two placements, and they agree on its location. Neither knows anything about live data yet. Next, commissioning arrives with the IDs the BMS uses.

!!! question "Discussion"
    `role` lives inside `sourceIds` here. Where else could it live (a custom attribute, `customData`, a separate prim type)? What would each choice mean for the generic matching code?
