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

!!! note "A simplification: in practice the serial comes from the manufacturer"
    A printer's serial number is normally assigned by the **manufacturer**, and delivered with the unit in its **digital product passport**: the record of that one physical unit, which the manufacturer is responsible for. For simplicity, and to keep this tutorial on composition, our print shop authors the serial number itself, here in its own layer.

    To see how a passport fits into the composition, look at the [two-pump tutorial's chapter 13](../two_pump_bindings/13-passport.md). There, the manufacturer's serial passport is a layer of its own, and the scene reaches it through the physical unit's ID.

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

We now have one physical printer with its own serial number, and `printer_type.usda` is byte-identical to checkpoint 01. The printer still doesn't stand anywhere, though. In the next chapter, let's deliver it to our shop floor and give it a place in a scene.

!!! question "Discussion"
    Which other facts are "per physical printer" (purchase date, firmware, location)? Which of them should be authored in OpenUSD at all, and which should stay in their source system?
