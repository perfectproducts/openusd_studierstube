---
hide:
  - toc
---

# 06 · Third external identity

![Chapter 06 illustration](img/06.svg)

In the last chapter we saw two integrations live side by side. Now a third system, maintenance, knows the printer as `M-0815`. Let's find out what has to change.

**You start with:** `checkpoints/05/`. **You end with:** `checkpoints/06/`.

## Write the maintenance layer yourself

Before looking at the solution, let's write `maintenance_binding.usda` ourselves: dictionary `maintenance`, ID `M-0815`. Then we put it into `twin.usda` above the ERP layer.

Work in a copy of chapter 05 **next to the other checkpoints**, for example `checkpoints/my06/`: `shopfloor.usda` references the geometry as `../../assets/…`, so the copy has to sit at the same depth. In PowerShell: `Copy-Item checkpoints/05 checkpoints/my06 -Recurse`; in bash: `cp -r checkpoints/05 checkpoints/my06`. Check your result with [`uv run scripts/inspect_bindings.py checkpoints/my06/twin.usda`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/inspect_bindings.py).

??? success "Solution"

    ```usda title="checkpoints/06/maintenance_binding.usda"
    --8<-- "checkpoints/06/maintenance_binding.usda"
    ```

    ```usda title="checkpoints/06/twin.usda"
    --8<-- "checkpoints/06/twin.usda"
    ```

## See how it composes

The root now stacks three binding layers on top of the shop floor:

```mermaid
flowchart TB
  R["twin.usda"] -- 1 --> M["maintenance_binding.usda<br/>maintenance/M-0815"]:::new
  R -- 2 --> E["erp_binding.usda"]
  R -- 3 --> B["fleet_binding.usda"]
  R -- 4 --> F["shopfloor.usda"]
  F -. reference .-> P["printer_01.usda"] -. reference .-> T["printer_type.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

And this is the composed result:

```text
--8<-- "outputs/06_inspect.txt"
```

## Try it yourself

```powershell
uv run scripts/inspect_bindings.py checkpoints/06/twin.usda
```

**You should see** three source IDs and the serial on `Printer_01`.

## Where we are

Adding a third system needed no edit to any existing source layer or asset. Only the root got one more sublayer entry. [`validate_examples.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_examples.py) confirms that `printer_type.usda`, `printer_01.usda` and `shopfloor.usda` are byte-identical to checkpoint 03.

There is **no maintenance data integration** yet. The identity is in place before any data flows, and Part 2 relies on that.

With three layers contributing to one prim, it's time to look behind the composed result. In the next chapter, let's inspect where each opinion comes from and switch integrations off by muting their layers.

!!! question "Discussion"
    Who should own `twin.usda`, the one file that every new integration touches? What would a team need to agree on before adding a fourth system?
