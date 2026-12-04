---
hide:
  - toc
---

# 04 · As built: BMS IDs and units

![Chapter 04 illustration](img/04.svg)

!!! abstract "In the project: Commissioning with the BMS integrator · phase 3, Build & commission"
    Only on site does it become known which unit went into which slot, and which BMS device watches it. Commissioning records exactly that, as `over`s on the planner's prims. That dependency on the planner's paths is the hand-off chapter 12 tests. See [who brings what](00-who-brings-what.md).

In the last chapter we gave P-101 a second placement. Now the plant is built and commissioned. Commissioning knows two things the planner couldn't: which **BMS device** monitors each pump, and which **physical unit**, by serial number, was installed in each slot.

**You start with:** `checkpoints/03/`. **You end with:** `checkpoints/04/` with `as_built.usda`.

## The commissioning layer

```usda title="checkpoints/04/as_built.usda"
--8<-- "two_pump_bindings/checkpoints/04/as_built.usda"
```

Only `over` specs. Each one adds two keys:

* `bms`: the device ID the building management system issues, for example `fws-bms:device/2101`. **This is the live binding.** The BMS is the system that sends the data, so its ID is the key we'll match on.
* `wilo_asset`: the physical unit, with `kind = "instance"` and the serial at the end (`SN-A1001`).

The symbol gets the same two keys as the 3D pump: it represents the same device and the same unit.

```usda title="checkpoints/04/AIF_Hall1.usda"
--8<-- "two_pump_bindings/checkpoints/04/AIF_Hall1.usda"
```

## Five keys, three owners

```text
--8<-- "two_pump_bindings/outputs/04_ids.txt"
```

Who said what on P-101:

```text
--8<-- "two_pump_bindings/outputs/04_stack.txt"
```

| Key | Owner | Changes when… |
|---|---|---|
| `wilo_product` | manufacturer | never for this model |
| `aif_location`, `role` | planner | the plant is re-planned |
| `wilo_asset` | commissioning / service | the unit is replaced (chapter 12) |
| `bms` | commissioning / BMS | the BMS is re-engineered |

## See how it composes

```mermaid
flowchart TB
  R["AIF_Hall1.usda"] -- 1 --> B["as_built.usda<br/>bms · wilo_asset"]:::new
  R -- 2 --> S["schematics.usda"]
  R -- 3 --> P["as_planned.usda"]
  P -. reference .-> T["pump_type.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

Like the printer's binding layers, `as_built.usda` is path-keyed: it says `over "P_101"`. Chapter 12 shows what that costs when someone renames a prim in only one layer.

## Try it yourself

```powershell
uv run scripts/inspect_scene.py checkpoints/04/AIF_Hall1.usda --ids
uv run scripts/inspect_scene.py checkpoints/04/AIF_Hall1.usda --stack /AIF/Hall1/FWS/Loop1/P_101
```

<a href="../files/checkpoints/04/as_built.usda" download>as_built.usda</a>

## Where we are

Both pumps and the symbol now carry their BMS device IDs. The CDU doesn't: nobody in this plant gave it one. That's the gap we'll close next.

!!! question "Discussion"
    Why is `bms` the live binding and not `wilo_asset`? Think about which system *sends* the readings, and what happens to each ID when a pump is swapped.
