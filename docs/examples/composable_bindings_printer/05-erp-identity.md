# 05 · Second external identity

![Chapter 05 illustration](img/05.svg)

**Question.** The ERP system calls the same printer `EQ-4711`. Does a second integration overwrite the first?

**Start:** `checkpoints/04/`. **Result:** `checkpoints/05/`.

## What we add

`erp_binding.usda` has the same `over` hierarchy, with dictionary `erp`:

```usda title="checkpoints/05/erp_binding.usda"
--8<-- "checkpoints/05/erp_binding.usda"
```

It goes into the root **above** the fleet layer:

```usda title="checkpoints/05/twin.usda"
--8<-- "checkpoints/05/twin.usda"
```

## Composition

```mermaid
flowchart TB
  R["twin.usda"] -- sublayer 1 --> E["erp_binding.usda<br/>erp/EQ-4711"]:::new
  R -- sublayer 2 --> B["fleet_binding.usda<br/>print_farm/PRN-01"]
  R -- sublayer 3 --> F["factory.usda"]
  F -. reference .-> P["printer_01.usda · serial"]
  classDef new stroke:#2563eb,stroke-width:3px
```

## Composed result: dictionaries compose key by key

```text
--8<-- "outputs/05_inspect.txt"
```

`assetInfo` is a dictionary-valued metadata field, and OpenUSD composes dictionaries **recursively**: each key is resolved on its own. `sourceIds.erp` comes from the ERP layer, `sourceIds.print_farm` from the fleet layer, and `serialNumber` through the references. Nothing is lost.

Layer strength only matters when two layers author **the same leaf**, for example both set `sourceIds.print_farm.id`. Then the stronger one wins (chapter 07 tries it).

!!! warning "Not the same as JSON fragment validation"
    Later, the reference sample combines JSON contract fragments with `configure --add`. That is **not** OpenUSD composition: there is no strength ordering, and a conflicting fragment is **rejected** rather than overridden. Keep the two mechanisms apart.

## Try it

```powershell
uv run scripts/inspect_bindings.py checkpoints/05/twin.usda
```

**Expected:** two source IDs plus the serial on one prim.

**Unchanged:** `fleet_binding.usda` and everything below `factory.usda`.

<a href="../files/checkpoints/05/erp_binding.usda" download>erp_binding.usda</a>

!!! question "Discussion"
    The ERP layer is stronger than the fleet layer. Does that order matter today? When would it start to matter, and who should decide it?
