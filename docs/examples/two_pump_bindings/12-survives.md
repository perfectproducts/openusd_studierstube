---
hide:
  - toc
---

# 12 · What the binding survives

![Chapter 12 illustration](img/12.svg)

!!! abstract "In the project: Plant planner and service · phases 5 and 6"
    After go-live, the planner re-plans and renames, and service replaces a unit. Neither of them knows the BMS or the twin. This chapter shows which of their changes the binding survives, and which needs a coordinated hand-off. See [who brings what](00-who-brings-what.md).

In the last chapter the binding worked on a scene that stood still. Real scenes don't: prims get renamed, the same pump appears in a drawing, units get replaced. Let's put the binding through three changes and see what holds and what breaks.

**You start with:** `checkpoints/11/`. **You end with:** `checkpoints/12/` with `as_serviced.usda` and `two_pump_bindings_serviced.usda`.

## A service record

Six months in, the unit in slot P-101 is replaced by a new one, serial `SN-A1003`. The service team records that, and only that:

```usda title="checkpoints/12/as_serviced.usda"
--8<-- "two_pump_bindings/checkpoints/12/as_serviced.usda"
```

```usda title="checkpoints/12/two_pump_bindings_serviced.usda"
--8<-- "two_pump_bindings/checkpoints/12/two_pump_bindings_serviced.usda"
```

The record overrides the `wilo_asset` *leaf* of the `sourceIds` dictionary. `kind`, `bms` and every other key still come from below.

## Three changes, one run

```text
--8<-- "two_pump_bindings/outputs/12_survives.txt"
```

`pipeline.py survives` uses the repository's `UsdBindings` for every step. Here is what each block shows:

**1 · Two placements, one pump.** The 3D pump and the P&ID symbol both resolve to `bms/fws-bms:device/2101`. The client counts entities, not prims (3 entities, 4 placements), and values go only to the physical placement.

**2 · Rename and reparent: survives.** We move P_101 to `/AIF/Hall1/FWS/Loop1A/P_101_renamed` with a namespace edit on a flattened copy, so every opinion moves together. The scene notice marks the binding table dirty, the client rematches on its next update, and the same binding resolves to the new path with the same value. A binding keyed by path would now point at nothing.

**3 · Rename in only one layer: breaks.** This is the trap. The planner renames P_101 in `as_planned.usda` alone. `as_built.usda` still says `over "P_101"`, and that `over` now defines nothing. The renamed pump has no BMS ID, so it's unbound. Only the symbol is still bound, because its path didn't change. The matching code did nothing wrong: composition delivered a prim without the key. It's the same lesson as the printer's [chapter 07](../composable_bindings_printer/07-inspect-and-mute.md): the lookup is path-independent, but path-keyed `over`s are not. In a layered scene, a rename is a layer-stack namespace edit, and every owner's layer has to move with it.

**4 · Replacement: survives.** On the serviced stage P-101 is `SN-A1003`, and its BMS binding and placements are unchanged. The BMS device ID belongs to the *slot* and its controller, not to the unit. This is exactly why chapter 04 chose `bms`, and not `wilo_asset`, as the live key.

## See how the serviced stage composes

```mermaid
flowchart TB
  B["two_pump_bindings_serviced.usda"] -- 1 --> O["bms_overlay.usda"]
  B -- 2 --> SV["as_serviced.usda<br/>wilo_asset → SN-A1003"]:::new
  B -- 3 --> H["AIF_Hall1.usda"]
  H -- 1 --> AB["as_built.usda<br/>bms · wilo_asset SN-A1001"]
  classDef new stroke:#2563eb,stroke-width:3px
```

`as_serviced.usda` sits above the hall, so its `wilo_asset` wins over the as-built value. The as-built layer still records what was installed originally.

## Try it yourself

```powershell
uv run scripts/pipeline.py survives --stage checkpoints/12/two_pump_bindings.usda --serviced checkpoints/12/two_pump_bindings_serviced.usda
uv run scripts/inspect_scene.py checkpoints/12/two_pump_bindings_serviced.usda --stack /AIF/Hall1/FWS/Loop1/P_101
```

The repository has its own version of these checks: `python $TP/reference.py usdcheck`.

<a href="../files/checkpoints/12/as_serviced.usda" download>as_serviced.usda</a>

## Where we are

The binding survives renames done properly, double placements and unit replacement. It breaks when one owner renames a prim behind the others' backs, and now we know why. The replacement changed one key, `wilo_asset`. Next, let's follow that key to the unit's Digital Product Passport.

!!! question "Discussion"
    After the replacement, who should update `as_built.usda`? Would you keep SN-A1001 there as history, or move the record into `as_serviced.usda` for good?
