---
hide:
  - toc
---

# 02 · Individual physical identity

![Chapter 02 illustration](img/02.svg)

In the last chapter we described what every printer of this model has in common. Now we've bought one printer, so let's find out where *its* identity goes.

**You start with:** `checkpoints/01/`. **You end with:** `checkpoints/02/`.

## Create the physical asset

Let's write `printer_01.usda`, the **physical asset**. It references the product type and authors the serial number on its root:

```usda title="checkpoints/02/printer_01.usda"
--8<-- "checkpoints/02/printer_01.usda"
```

We use `assetInfo`, the standard OpenUSD metadata dictionary for asset information. `serialNumber` is a **custom key** in it, a convention of this tutorial, not a standard serial-number schema.

## See how it composes

Our new file sits on top of the chain we built in chapter 01:

```mermaid
flowchart LR
  P["printer_01.usda<br/>/Printer · serialNumber"]:::new -. reference .-> T["printer_type.usda<br/>/Printer"]
  T -. reference .-> D["assets/printer_detailed.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

And this is the composed result:

```text
--8<-- "outputs/02_tree.txt"
```

## Try it yourself

```powershell
uv run scripts/inspect_bindings.py checkpoints/02/printer_01.usda --tree 2
```

**You should see** the same geometry and status light as in 01, plus `serialNumber=SN-2026-001` on `/Printer`.

<a href="../files/checkpoints/02/printer_01.usda" download>Download printer_01.usda</a>

## Why not put the serial on the product type?

You might ask why we didn't simply add the serial to `printer_type.usda`. If we did, **every** printer referencing the type would inherit `SN-2026-001`. A second printer could override it, but then the type would carry an identity that is wrong for all printers except one, and forgetting the override would go unnoticed. Identity belongs to the entity, so we keep the type identity-free. Chapter 17 relies on this.

## Where we are

We now have one physical printer with its own serial number, and `printer_type.usda` is byte-identical to checkpoint 01. The printer still doesn't stand anywhere, though. In the next chapter, let's deliver it to the factory and give it a place in a scene.

!!! question "Discussion"
    Which other facts are "per physical printer" (purchase date, firmware, location)? Which of them should be authored in OpenUSD at all, and which should stay in their source system?
