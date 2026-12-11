---
hide:
  - toc
---

# 17 · Second physical printer

![Chapter 17 illustration](img/17.svg)

In the last chapter we connected a second system to our one printer. Now a second printer of the same model arrives. Let's find out what we can reuse and what is genuinely new.

**You start with:** `checkpoints/16/`. **You end with:** `checkpoints/17/`, contracts `base_17` and `erp_17`.

## Add one more physical asset

On the OpenUSD side, let's start with the new printer's own file:

```usda title="checkpoints/17/printer_02.usda"
--8<-- "checkpoints/17/printer_02.usda"
```

It references **the same** `printer_type.usda`, which is why we kept the type identity-free back in chapter 02. Next, we place it at the second station on the shop floor, 2 m further along x and turned the same way, and give each binding layer one more `over`:

=== "shopfloor.usda"

    ```usda
    --8<-- "checkpoints/17/shopfloor.usda"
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

## Declare the new device in the contract

Now let's tell the edge about it. `PRN-02` must be added to the **existing** chamber event's asset list. A fragment cannot extend an existing event, so this is a base change (`contracts/base_17`), and the ERP fragment gets `EQ-4712` (`contracts/erp_17`). `--set` clears additions, so we re-add them. Because the catalog changes, we pass the new `bindings.json` explicitly: otherwise `configure --set` keeps the catalog path it used before.

With the shop of chapter 16 still running:

```powershell
uv run python reference_sample/reference.py configure --set contracts/base_17 --bindings contracts/base_17/bindings.json --state .runtime/printer
uv run python reference_sample/reference.py configure --add contracts/extruder_15 --state .runtime/printer
uv run python reference_sample/reference.py configure --add contracts/erp_17 --state .runtime/printer
```

On Windows: `live_contract.bat base_17` (it passes the catalog for you), `live_contract.bat +extruder_15` and `live_contract.bat +erp_17`.

Now watch the edge monitor. `PRN-02` has been reporting all along, and every one of its chamber readings was rejected since chapter 11. From the next report on, they are **published**, and the latest-state panel shows a second printer. Nothing changed in the fleet manager or the adapter. In the ERP, release the next order of `EQ-4712`, `SO-2042` (150 g of PLA): this time it's accepted, and `EQ-4712` resolves to `Printer_02`, just as `EQ-4711` resolves to `Printer_01`. `PRN-07` is still rejected: it is not ours to show.

**No new adapter code:** the same mapping carries `PRN-02` because the adapter copies the ID verbatim.

## Compare the two printers

Let's look at both on the stage, with the OpenUSD client on this chapter's checkpoint (stop it with Ctrl+C after a few seconds), and, if you have an RTX GPU, in the live viewer:

```powershell
uv run scripts/live_state.py listen checkpoints/17/twin.usda --state .runtime/printer
.venv-viewer/Scripts/python ovui_viewer/viewer.py checkpoints/17/twin.usda --state .runtime/printer     # Windows: live_3d.bat
```

Set `PRN-01` to 65 °C and leave `PRN-02` at 42 °C, and you get the picture below.

??? example "Without the live apps: the readings from recorded files"

    [`make_events.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/make_events.py) prints the [`offline_edge.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/offline_edge.py) commands it runs. With only the edge running, `reference.py adapt` sends `contracts/readings/ch17_print_farm.jsonl` (mapping `print_farm.json`) and `ch17_erp.jsonl` (mapping `erp.json`).

    ```powershell
    uv run scripts/make_events.py 17
    uv run scripts/live_state.py apply checkpoints/17/twin.usda out/ch17_events.jsonl --view contracts/base_17/view.json --snapshot out/ch17_snapshot
    ```

    ```text
    --8<-- "outputs/17_apply.txt"
    ```

| | Printer_01 | Printer_02 |
|---|---|---|
| Geometry | same product type | same product type |
| Serial | SN-2026-001 | SN-2026-002 |
| Fleet / ERP | PRN-01 / EQ-4711 | PRN-02 / EQ-4712 |
| Chamber (simulated) | 65 °C → red, alarm | 42 °C → mostly blue, no alarm |

Here is the chapter 17 snapshot, rendered with ovrtx. Two identical printers, two identities, two lights: `Printer_01` on the left is red (65 °C), `Printer_02` on the right is blue (42 °C):

![Two identical printers with a red and a blue StatusLight, rendered from the chapter 17 snapshot](img/render_17_two_printers.png)

Let's give each printer its own reading:

<div class="twin-widget" data-widget="fleet"></div>

*A browser simulation of the same logic, so you can explore it before running the scripts.*


Same geometry, different entities. [`validate_examples.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_examples.py) asserts identical geometry signatures, distinct identities, distinct temperatures and distinct status-light colors.

!!! note "References are not native instancing"
    Both printers are plain references to the same files: every prim is a full, editable prim. With `instanceable = true`, OpenUSD could share the composed geometry as an instance prototype, but prims inside an instance cannot be edited per printer, and the status lights must differ. Instancing is an optimization to choose deliberately, not something a reference implies.

## See how it composes

The shop floor now references two physical assets, and both reference one type:

```mermaid
flowchart TB
  F["shopfloor.usda"] -. reference .-> P1["printer_01.usda · SN-2026-001"]
  F -. reference .-> P2["printer_02.usda · SN-2026-002"]:::new
  P1 -. reference .-> T["printer_type.usda (one type)"]
  P2 -. reference .-> T
  classDef new stroke:#2563eb,stroke-width:3px
```

**Unchanged:** `printer_type.usda`, `printer_01.usda`, `maintenance_binding.usda`, `twin.usda`, all adapter mappings and the extruder fragment.

## Where we are

We now have two printers of one type, each with its own identity, readings and status color, and we didn't write any new code to get there. This was *same type, different entities*. In the next chapter, let's turn it around: *same entity, different representations*.

!!! question "Discussion"
    Chapter 17 is *same type, different entities*. Chapter 18 will be *same entity, different representations*. Which OpenUSD mechanism would you pick for each before reading on?
