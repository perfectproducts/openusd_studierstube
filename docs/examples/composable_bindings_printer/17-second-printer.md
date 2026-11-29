# 17 · Second physical printer

![Chapter 17 illustration](img/17.svg)

**Question.** A second printer of the same model arrives. What is reused, and what is new?

**Start:** `checkpoints/16/`. **Result:** `checkpoints/17/`, contracts `base_17` and `erp_17`.

## OpenUSD: one more physical asset

```usda title="checkpoints/17/printer_02.usda"
--8<-- "checkpoints/17/printer_02.usda"
```

It references **the same** `printer_type.usda`, which is why the type had to stay identity-free (chapter 02). The factory places it 2 m further along x, and each binding layer gets one more `over`:

=== "factory.usda"

    ```usda
    --8<-- "checkpoints/17/factory.usda"
    ```

=== "fleet_binding.usda"

    ```usda
    --8<-- "checkpoints/17/fleet_binding.usda"
    ```

=== "erp_binding.usda"

    ```usda
    --8<-- "checkpoints/17/erp_binding.usda"
    ```

(The maintenance system has no ID for printer 2 yet, so its layer is unchanged.)

```text
--8<-- "outputs/17_inspect.txt"
```

## Contract: declare the new device

`PRN-02` must be added to the **existing** chamber event's asset list. A fragment cannot extend an existing event, so this is a base change (`contracts/base_17`), and the ERP fragment gets `EQ-4712` (`contracts/erp_17`). `--set` clears additions, so re-add them. Because the catalog changes, pass the new `bindings.json` explicitly: otherwise `configure --set` keeps the catalog path it used before.

```powershell
python $CB/reference.py configure --set contracts/base_17 --bindings contracts/base_17/bindings.json --state .runtime/printer
python $CB/reference.py configure --add contracts/nozzle_15 --state .runtime/printer
python $CB/reference.py configure --add contracts/erp_17 --state .runtime/printer
python $CB/reference.py adapt --mapping contracts/adapters/print_farm.json --input contracts/readings/ch17_print_farm.jsonl --state .runtime/printer
```

**No new adapter code:** the same mapping carries `PRN-02` because the adapter copies the ID verbatim.

## Same geometry, different entities

```text
--8<-- "outputs/17_apply.txt"
```

| | Printer_01 | Printer_02 |
|---|---|---|
| Geometry | same product type | same product type |
| Serial | SN-2026-001 | SN-2026-002 |
| Fleet / ERP | PRN-01 / EQ-4711 | PRN-02 / EQ-4712 |
| Chamber (simulated) | 65 °C → red, alarm | 42 °C → mostly blue, no alarm |

`validate_examples.py` asserts identical geometry signatures, distinct identities, distinct temperatures and distinct status-light colors.

!!! note "References are not native instancing"
    Both printers are plain references to the same files: every prim is a full, editable prim. With `instanceable = true`, OpenUSD could share the composed geometry as an instance prototype, but prims inside an instance cannot be edited per printer, and the status lights must differ. Instancing is an optimization to choose deliberately, not something a reference implies.

## Composition

```mermaid
flowchart TB
  F["factory.usda"] -. reference .-> P1["printer_01.usda · SN-2026-001"]
  F -. reference .-> P2["printer_02.usda · SN-2026-002"]:::new
  P1 -. reference .-> T["printer_type.usda (one type)"]
  P2 -. reference .-> T
  classDef new stroke:#2563eb,stroke-width:3px
```

**Unchanged:** `printer_type.usda`, `printer_01.usda`, `maintenance_binding.usda`, `twin.usda`, all adapter mappings and the nozzle fragment.

!!! question "Discussion"
    Chapter 17 is *same type, different entities*. Chapter 18 will be *same entity, different representations*. Which OpenUSD mechanism would you pick for each before reading on?
