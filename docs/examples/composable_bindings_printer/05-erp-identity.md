---
hide:
  - toc
---

# 05 · Second external identity

![Chapter 05 illustration](img/05.svg)

In the last chapter we bound the printer to the fleet manager. Now the ERP system calls the same printer `EQ-4711`. Let's add that identity and check whether a second integration overwrites the first.

**You start with:** `checkpoints/04/`. **You end with:** `checkpoints/05/`.

## Add the ERP binding layer

Let's write `erp_binding.usda` with the same `over` hierarchy, this time with dictionary `erp`:

```usda title="checkpoints/05/erp_binding.usda"
--8<-- "checkpoints/05/erp_binding.usda"
```

Then we add it to the root **above** the fleet layer:

```usda title="checkpoints/05/twin.usda"
--8<-- "checkpoints/05/twin.usda"
```

## See how it composes

The root now has three sublayers:

```mermaid
flowchart TB
  R["twin.usda"] -- sublayer 1 --> E["erp_binding.usda<br/>erp/EQ-4711"]:::new
  R -- sublayer 2 --> B["fleet_binding.usda<br/>print_farm/PRN-01"]
  R -- sublayer 3 --> F["shopfloor.usda"]
  F -. reference .-> P["printer_01.usda · serial"]
  classDef new stroke:#2563eb,stroke-width:3px
```

Let's look at the composed result. Dictionaries compose key by key:

```text
--8<-- "outputs/05_inspect.txt"
```

`assetInfo` is a dictionary-valued metadata field, and OpenUSD composes dictionaries **recursively**: each key is resolved on its own. `sourceIds.erp` comes from the ERP layer, `sourceIds.print_farm` from the fleet layer, and `serialNumber` through the references. Nothing is lost.

Layer strength only matters when two layers author **the same leaf**, for example both set `sourceIds.print_farm.id`. Then the stronger one wins (we'll try it in chapter 07).

!!! warning "Not the same as JSON fragment validation"
    Later, the reference sample combines JSON contract fragments with `configure --add`. That is **not** OpenUSD composition: there is no strength ordering, and a conflicting fragment is **rejected** rather than overridden. Keep the two mechanisms apart.

## Try it yourself

```powershell
uv run scripts/inspect_bindings.py checkpoints/05/twin.usda
```

**You should see** two source IDs plus the serial on one prim.

<a href="../files/checkpoints/05/erp_binding.usda" download>erp_binding.usda</a>

## Where we are

The printer now carries two source identities side by side. We didn't edit `fleet_binding.usda` or anything below `shopfloor.usda`. Now that the pattern is clear, let's add a third system in the next chapter, and this time you write the layer yourself.

!!! question "Discussion"
    The ERP layer is stronger than the fleet layer. Does that order matter today? When would it start to matter, and who should decide it?
