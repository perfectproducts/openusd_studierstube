# 03 · Spatial context

![Chapter 03 illustration](img/03.svg)

**Question.** The printer arrives at the factory. Where does its placement go?

**Start:** `checkpoints/02/`. **Result:** `checkpoints/03/`.

## What we add

`factory.usda` places the physical asset at `/World/Factory/Printer_01`, translated by (2, 1, 0) m. Stage metadata is set explicitly, because a referencing stage does not inherit it.

```usda title="checkpoints/03/factory.usda"
--8<-- "checkpoints/03/factory.usda"
```

`World` is an `assembly` and `Factory` a `group`. With those kinds, the referenced printer (a `component`) forms a valid model hierarchy, so tools that walk models (for example usdview's model picking) see the printer as one model.

## Composition: nested references

```mermaid
flowchart LR
  F["factory.usda<br/>/World/Factory/Printer_01<br/>translate (2,1,0)"]:::new -. reference .-> P["printer_01.usda<br/>serialNumber"]
  P -. reference .-> T["printer_type.usda"]
  T -. reference .-> D["assets/printer_detailed.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

## Composed result

```text
--8<-- "outputs/03_tree.txt"
```

## Try it

```powershell
uv run scripts/inspect_bindings.py checkpoints/03/factory.usda --tree 4
usdview checkpoints/03/factory.usda
```

**Expected:** the printer now stands at x = 2 m, y = 1 m. The serial number arrives at `/World/Factory/Printer_01` through two nested references. The geometry bounds move from (−0.5, −0.5, 0) … (0.5, 0.5, 1.65) to (1.5, 0.5, 0) … (2.5, 1.5, 1.65).

**Unchanged:** `printer_type.usda` and `printer_01.usda`. Placement is a property of the scene, not of the printer: moving the printer edits only `factory.usda`.

<a href="../files/checkpoints/03/factory.usda" download>Download factory.usda</a>

!!! question "Discussion"
    The reference target is `/Printer` (via `defaultPrim`), but the prim in the factory is named `Printer_01`. Which of the two names would an ERP or fleet system ever know?
