# 04 · First external identity

![Chapter 04 illustration](img/04.svg)

**Question.** The print-farm fleet manager knows this printer as `PRN-01`. How do we record that without touching the geometry, the physical asset or the factory?

**Start:** `checkpoints/03/`. **Result:** `checkpoints/04/`.

## What we add

1. `fleet_binding.usda` is a layer **owned by the fleet integration**. It contains only `over` specs down to the printer and one dictionary entry:

    ```usda title="checkpoints/04/fleet_binding.usda"
    --8<-- "checkpoints/04/fleet_binding.usda"
    ```

2. `twin.usda` is the new **root**. It has no prims of its own, only a layer stack (strongest first):

    ```usda title="checkpoints/04/twin.usda"
    --8<-- "checkpoints/04/twin.usda"
    ```

`over` means "if this prim exists, add these opinions"; it never creates geometry. The key under `sourceIds` names the **issuing system**, and `id` is that system's own identifier, taken verbatim. This is the convention of the reference sample (`assetInfo.sourceIds.<source>.id`), inspired by [OpenUSD-proposals#105](https://github.com/PixarAnimationStudios/OpenUSD-proposals/pull/105). It is not a ratified OpenUSD schema.

No telemetry yet: this chapter is only about identity.

## Composition: sublayers meet references

```mermaid
flowchart TB
  R["twin.usda (root)"] -- sublayer 1 --> B["fleet_binding.usda<br/>over Printer_01 · print_farm/PRN-01"]:::new
  R -- sublayer 2 --> F["factory.usda"]
  F -. reference .-> P["printer_01.usda"] -. reference .-> T["printer_type.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

The binding layer and the factory form **one layer stack**, so their opinions for `/World/Factory/Printer_01` are combined directly, and the binding layer is stronger. The serial still comes in through the references.

## Composed result

```text
--8<-- "outputs/04_inspect.txt"
```

## Try it

```powershell
uv run scripts/inspect_bindings.py checkpoints/04/twin.usda
```

**Expected:** `Printer_01` carries both `serialNumber` (from the physical asset) and `sourceIds.print_farm.id = PRN-01` (from the fleet layer).

**Unchanged:** `printer_type.usda`, `printer_01.usda`, `factory.usda`. Open `factory.usda` alone and it still has no source IDs.

<a href="../files/checkpoints/04/fleet_binding.usda" download>fleet_binding.usda</a> · <a href="../files/checkpoints/04/twin.usda" download>twin.usda</a>

!!! question "Discussion"
    The fleet layer refers to `/World/Factory/Printer_01`, a path in *this* factory scene. What happens to the binding if the printer is moved to another hall? (Chapter 07 tests it.)
