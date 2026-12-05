---
hide:
  - toc
---

# 04 · First external identity

![Chapter 04 illustration](img/04.svg)

In the last chapter we placed the printer on the shop floor. Now the print-farm fleet manager comes along, and it knows this printer as `PRN-01`. Let's record that without touching the geometry, the physical asset or the shop floor.

**You start with:** `checkpoints/03/`. **You end with:** `checkpoints/04/`.

## Write a binding layer and a root

We need two new files:

1. First, `fleet_binding.usda`, a layer **owned by the fleet integration**. It contains only `over` specs down to the printer and one dictionary entry:

    ```usda title="checkpoints/04/fleet_binding.usda"
    --8<-- "checkpoints/04/fleet_binding.usda"
    ```

2. Then `twin.usda`, our new **root**. It has no prims of its own, only a layer stack (strongest first):

    ```usda title="checkpoints/04/twin.usda"
    --8<-- "checkpoints/04/twin.usda"
    ```

`over` means "if this prim exists, add these opinions"; it never creates geometry. The key under `sourceIds` names the **issuing system**, and `id` is that system's own identifier, taken verbatim. This is the convention of the reference sample (`assetInfo.sourceIds.<source>.id`), inspired by [OpenUSD-proposals#105](https://github.com/PixarAnimationStudios/OpenUSD-proposals/pull/105). It is not a ratified OpenUSD schema.

!!! info "What `assetInfo` is in OpenUSD"
    `assetInfo` is a standard metadata dictionary that any prim or property can carry. The [OpenUSD glossary entry *AssetInfo*](https://openusd.org/release/glossary.html#usdglossary-assetinfo) describes it: it is meant for asset identification and management, it survives composition and even flattening, and it is **advisory**, so the OpenUSD core never reads it while composing a stage. The glossary names four core keys (`identifier`, `name`, `payloadAssetDependencies`, `version`), which [`UsdModelAPI`](https://openusd.org/release/api/class_usd_model_a_p_i.html#Usd_Model_AssetInfo) gives their own accessors. Any other key is allowed, which is what lets us add `serialNumber` (chapter 02) and `sourceIds`. We read and write the dictionary with [`UsdObject.GetAssetInfo`, `GetAssetInfoByKey` and `SetAssetInfoByKey`](https://openusd.org/release/api/class_usd_object.html). Each layer authors only its own keys, and composition merges the dictionaries key by key, as the next section shows.

We're not adding telemetry yet: this chapter is only about identity.

## See how it composes

This is where sublayers meet references:

```mermaid
flowchart TB
  R["twin.usda (root)"] -- sublayer 1 --> B["fleet_binding.usda<br/>over Printer_01 · print_farm/PRN-01"]:::new
  R -- sublayer 2 --> F["shopfloor.usda"]
  F -. reference .-> P["printer_01.usda"] -. reference .-> T["printer_type.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

The binding layer and the shop floor form **one layer stack**, so their opinions for `/World/Shopfloor/Printer_01` are combined directly, and the binding layer is stronger. The serial still comes in through the references.

```text
--8<-- "outputs/04_inspect.txt"
```

## Try it yourself

```powershell
uv run scripts/inspect_bindings.py checkpoints/04/twin.usda
```

**You should see** `Printer_01` carrying both `serialNumber` (from the physical asset) and `sourceIds.print_farm.id = PRN-01` (from the fleet layer).

<a href="../files/checkpoints/04/fleet_binding.usda" download>fleet_binding.usda</a> · <a href="../files/checkpoints/04/twin.usda" download>twin.usda</a>

## Where we are

The printer now has its first source identity, and `printer_type.usda`, `printer_01.usda` and `shopfloor.usda` are unchanged. Open `shopfloor.usda` alone and it still has no source IDs. Next, let's add a second system, the ERP, and see whether it overwrites the first.

!!! question "Discussion"
    The fleet layer refers to `/World/Shopfloor/Printer_01`, a path in *this* shop-floor scene. What happens to the binding if the printer is moved to another hall? (Chapter 07 tests it.)
