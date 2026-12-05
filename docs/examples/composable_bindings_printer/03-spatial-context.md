---
hide:
  - toc
---

# 03 · Spatial context

![Chapter 03 illustration](img/03.svg)

In the last chapter we gave our printer its own serial number. Now the printer arrives at our shop floor, so let's decide where its placement goes.

**You start with:** `checkpoints/02/`. **You end with:** `checkpoints/03/`.

## Place the printer on the shop floor

Let's write `shopfloor.usda`. It places the physical asset at `/World/Shopfloor/Printer_01`: translated by (−1.45, 2.4, 0) m, to its station at the back wall of our shop floor, and turned −90° about z, because the asset's door faces +x and we want it to face the aisle (−y). We set the stage metadata explicitly, because a referencing stage does not inherit it.

```usda title="checkpoints/03/shopfloor.usda"
--8<-- "checkpoints/03/shopfloor.usda"
```

We make `World` an `assembly` and `Shopfloor` a `group`. With those kinds, the referenced printer (a `component`) forms a valid model hierarchy, so tools that walk models (for example usdview's model picking) see the printer as one model.

## Bring in the room as a payload

A printer on its own is hard to picture, so `shopfloor.usda` also brings in our room: walls, windows, tables, rack, lights and the extraction ducts above the two stations (`assets/shopfloor/`). It does that at `/World/Shopfloor/Environment` with a **payload**, not a reference.

A payload composes just like a reference, with one difference: whoever opens the stage decides whether to **load** it. usdview loads payloads by default, so you see the printer in the room. The scripts of this tutorial work with identities, bindings and live values, none of which live in the room, so they open the stage without it. They don't pay for thousands of room prims, and they work even if you never downloaded the room's furniture. In the tree below, the room shows up as `(payload, not loaded)`.

All the tutorial's scripts open stages through one small helper, `open_stage`, in [`scripts/twinlib.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/twinlib.py), the module of helpers they share. It opens the stage with nothing loaded, adds a load rule that keeps every prim named `Environment` unloaded, and then loads everything else. Loading everything else matters because the SimReady printer keeps its own geometry in a payload:

```python title="scripts/twinlib.py (excerpt)"
--8<-- "scripts/twinlib.py:open_stage"
```

`ENVIRONMENT` is `"Environment"`, a naming convention of this tutorial, defined at the top of the same file.

!!! warning "In a real-world digital twin, the building comes from elsewhere"
    We keep the room simple so it stays out of the way: a hand-modelled scene in the repository, brought in by the layout planner's file. A real twin would get the building differently. It comes from its own source, typically the architects' or facility management's BIM or CAD model, converted by its own pipeline, often split by discipline (architecture, building services such as the extraction ducts) and versioned and released on its own schedule. It is composed in at the level of the site or the building, not inside one layout file, and large sites are streamed or loaded per area rather than as one payload. What carries over is the principle: the building is someone else's asset, so the twin refers to it and never copies it, and tools that don't need it don't load it.

## See how it composes

We now have nested references: `shopfloor.usda` references the physical asset, which references the type, which references the geometry. Next to the printer, the room comes in through the payload.

```mermaid
flowchart LR
  F["shopfloor.usda<br/>/World/Shopfloor/Printer_01<br/>translate (−1.45, 2.4, 0) · rotateZ −90"]:::new -. reference .-> P["printer_01.usda<br/>serialNumber"]
  P -. reference .-> T["printer_type.usda"]
  T -. reference .-> D["assets/printer_detailed.usda"]
  F -. "payload (Environment)" .-> E["assets/shopfloor/<br/>Shopfloor_environment.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

And this is the composed result:

```text
--8<-- "outputs/03_tree.txt"
```

## Try it yourself

```powershell
uv run scripts/inspect_bindings.py checkpoints/03/shopfloor.usda --tree 4
usdview checkpoints/03/shopfloor.usda
```

**You should see** the printer standing at x = −1.45 m, y = 2.4 m, its door towards −y. The serial number arrives at `/World/Shopfloor/Printer_01` through two nested references. The geometry bounds move from about (−0.5, −0.5, 0) … (0.52, 0.5, 1.65) to (−1.95, 1.88, 0) … (−0.95, 2.9, 1.65).

In usdview the printer stands in the room. To see the stage as the scripts see it, start usdview with `--unloaded` and load `/World/Shopfloor/Environment` by hand. Here is the printer at its station, rendered with ovrtx through one of the room's cameras; the empty duct on the right waits for the second printer of chapter 17:

![The SimReady printer at its station against the back wall of the shop floor, rendered with ovrtx](img/render_03_shopfloor.png)

<a href="../files/checkpoints/03/shopfloor.usda" download>Download shopfloor.usda</a>

## Where we are

We now have a type, a physical printer and a scene, and we didn't touch `printer_type.usda` or `printer_01.usda` to get there. Placement is a property of the scene, not of the printer: moving the printer edits only `shopfloor.usda`. The room is a payload that viewers load and our scripts leave alone. Next, let's record how the first external system, the fleet manager, knows this printer.

!!! question "Discussion"
    The reference target is `/Printer` (via `defaultPrim`), but the prim on the shop floor is named `Printer_01`. Which of the two names would an ERP or fleet system ever know?
