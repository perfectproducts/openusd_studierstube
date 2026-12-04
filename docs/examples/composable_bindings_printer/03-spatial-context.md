---
hide:
  - toc
---

# 03 · Spatial context

![Chapter 03 illustration](img/03.svg)

In the last chapter we gave our printer its own serial number. Now the printer arrives at the factory, so let's decide where its placement goes.

**You start with:** `checkpoints/02/`. **You end with:** `checkpoints/03/`.

## Place the printer in the factory

Let's write `factory.usda`. It places the physical asset at `/World/Factory/Printer_01`, translated by (2, 1, 0) m. We set the stage metadata explicitly, because a referencing stage does not inherit it.

```usda title="checkpoints/03/factory.usda"
--8<-- "checkpoints/03/factory.usda"
```

We make `World` an `assembly` and `Factory` a `group`. With those kinds, the referenced printer (a `component`) forms a valid model hierarchy, so tools that walk models (for example usdview's model picking) see the printer as one model.

## See how it composes

We now have nested references: the factory references the physical asset, which references the type, which references the geometry.

```mermaid
flowchart LR
  F["factory.usda<br/>/World/Factory/Printer_01<br/>translate (2,1,0)"]:::new -. reference .-> P["printer_01.usda<br/>serialNumber"]
  P -. reference .-> T["printer_type.usda"]
  T -. reference .-> D["assets/printer_detailed.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

And this is the composed result:

```text
--8<-- "outputs/03_tree.txt"
```

## Try it yourself

```powershell
uv run scripts/inspect_bindings.py checkpoints/03/factory.usda --tree 4
usdview checkpoints/03/factory.usda
```

**You should see** the printer standing at x = 2 m, y = 1 m. The serial number arrives at `/World/Factory/Printer_01` through two nested references. The geometry bounds move from (−0.5, −0.5, 0) … (0.5, 0.5, 1.65) to (1.5, 0.5, 0) … (2.5, 1.5, 1.65).

Rendered with ovrtx, the printer now stands in the factory, 2 m along x and 1 m along y:

![The SimReady printer placed in the factory at (2, 1, 0), rendered with ovrtx](img/render_03_factory.png)

<a href="../files/checkpoints/03/factory.usda" download>Download factory.usda</a>

## Where we are

We now have a type, a physical printer and a scene, and we didn't touch `printer_type.usda` or `printer_01.usda` to get there. Placement is a property of the scene, not of the printer: moving the printer edits only `factory.usda`. Next, let's record how the first external system, the fleet manager, knows this printer.

!!! question "Discussion"
    The reference target is `/Printer` (via `defaultPrim`), but the prim in the factory is named `Printer_01`. Which of the two names would an ERP or fleet system ever know?
