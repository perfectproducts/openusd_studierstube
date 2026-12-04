---
hide:
  - toc
---

# 02 · The planned hall

![Chapter 02 illustration](img/02.svg)

!!! abstract "In the project: Plant planner · phase 2, Design"
    The planner decides where things go and names the slots, before any unit is ordered. That's why this layer knows locations and roles, but no serial numbers and no BMS IDs: nobody knows them yet. See [who brings what](00-who-brings-what.md).

In the last chapter the manufacturer described the pump model. Now the plant planner lays out Hall 1: where the pumps stand, where the CDU and the chiller go, and what each place is called.

**You start with:** `checkpoints/01/`. **You end with:** `checkpoints/02/` with `as_planned.usda` and a root, `AIF_Hall1.usda`.

## The planner's layer

```usda title="checkpoints/02/as_planned.usda"
--8<-- "two_pump_bindings/checkpoints/02/as_planned.usda"
```

The planner contributes:

* the hierarchy, with `group` kinds down to `Loop1`, so the referenced pumps form a valid model hierarchy;
* both pumps as **references to the same type**, placed 1.5 m apart;
* a **location ID** for every planned position, `sourceIds.aif_location`, for example `AIF-01/FWS/L1/P-101`. It names the *slot*, not the unit in it;
* `role = "physical"`: these prims are the real thing, not a drawing (chapter 03 explains why that matters);
* the plant tag and duty role in `customData`, for people and dashboards.

The CDU and the chiller have location IDs too, but no type: they're out of scope for the pump manufacturer.

The root has one sublayer for now:

```usda title="checkpoints/02/AIF_Hall1.usda"
--8<-- "two_pump_bindings/checkpoints/02/AIF_Hall1.usda"
```

## See how it composes

```mermaid
flowchart TB
  R["AIF_Hall1.usda"] -- sublayer --> P["as_planned.usda<br/>placement · aif_location · role"]:::new
  P -. reference .-> T1["pump_type.usda<br/>(for P_101)"]
  P -. reference .-> T2["pump_type.usda<br/>(for P_102)"]
  classDef new stroke:#2563eb,stroke-width:3px
```

```text
--8<-- "two_pump_bindings/outputs/02_tree.txt"
```

Each pump now has three `sourceIds` keys. Two come from the planner (`aif_location`, `role`), and `wilo_product` arrives through the reference. Dictionaries compose key by key, so nobody had to copy the type ID into the plan.

## Try it yourself

```powershell
uv run scripts/inspect_scene.py checkpoints/02/AIF_Hall1.usda --tree 6
```

<a href="../files/checkpoints/02/as_planned.usda" download>as_planned.usda</a> · <a href="../files/checkpoints/02/AIF_Hall1.usda" download>AIF_Hall1.usda</a>

## Where we are

The hall has places with names, but nothing that a building management system would recognize. Before we get there, the hall gets a second view of P-101: its symbol in the piping diagram.

!!! question "Discussion"
    `aif_location` names the slot `P-101`. If the duty and standby roles are swapped next year, which identifier should follow the *pump*, and which should stay with the *slot*?
