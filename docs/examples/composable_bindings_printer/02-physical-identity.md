# 02 · Individual physical identity

![Chapter 02 illustration](img/02.svg)

**Question.** We bought one printer. Where does *its* identity go?

**Start:** `checkpoints/01/`. **Result:** `checkpoints/02/`.

## What we add

`printer_01.usda` is the **physical asset**: it references the product type and authors the serial number on its root.

```usda title="checkpoints/02/printer_01.usda"
--8<-- "checkpoints/02/printer_01.usda"
```

`assetInfo` is the standard OpenUSD metadata dictionary for asset information. `serialNumber` is a **custom key** in it, a convention of this tutorial, not a standard serial-number schema.

## Composition

```mermaid
flowchart LR
  P["printer_01.usda<br/>/Printer · serialNumber"]:::new -. reference .-> T["printer_type.usda<br/>/Printer"]
  T -. reference .-> D["assets/printer_detailed.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

## Composed result

```text
--8<-- "outputs/02_tree.txt"
```

## Try it

```powershell
uv run scripts/inspect_bindings.py checkpoints/02/printer_01.usda --tree 2
```

**Expected:** the same geometry and status light as in 01, plus `serialNumber=SN-2026-001` on `/Printer`.

## Why not on the product type?

If the serial were authored in `printer_type.usda`, **every** printer referencing the type would inherit `SN-2026-001`. A second printer could override it, but then the type would carry an identity that is wrong for all printers except one, and forgetting the override would go unnoticed. Identity belongs to the entity, so we keep the type identity-free. Chapter 17 relies on this.

**Unchanged:** `printer_type.usda` is byte-identical to checkpoint 01.

<a href="../files/checkpoints/02/printer_01.usda" download>Download printer_01.usda</a>

!!! question "Discussion"
    Which other facts are "per physical printer" (purchase date, firmware, location)? Which of them should be authored in OpenUSD at all, and which should stay in their source system?
