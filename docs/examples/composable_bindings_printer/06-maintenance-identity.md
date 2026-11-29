# 06 · Third external identity

![Chapter 06 illustration](img/06.svg)

**Question.** A third system, maintenance, knows the printer as `M-0815`. What has to change?

**Start:** `checkpoints/05/`. **Result:** `checkpoints/06/`.

## Participant exercise

Before looking at the solution, write `maintenance_binding.usda` yourself: dictionary `maintenance`, ID `M-0815`. Then put it into `twin.usda` above the ERP layer.

??? success "Solution"

    ```usda title="checkpoints/06/maintenance_binding.usda"
    --8<-- "checkpoints/06/maintenance_binding.usda"
    ```

    ```usda title="checkpoints/06/twin.usda"
    --8<-- "checkpoints/06/twin.usda"
    ```

## Composition

```mermaid
flowchart TB
  R["twin.usda"] -- 1 --> M["maintenance_binding.usda<br/>maintenance/M-0815"]:::new
  R -- 2 --> E["erp_binding.usda"]
  R -- 3 --> B["fleet_binding.usda"]
  R -- 4 --> F["factory.usda"]
  F -. reference .-> P["printer_01.usda"] -. reference .-> T["printer_type.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

## Composed result

```text
--8<-- "outputs/06_inspect.txt"
```

## Try it

```powershell
uv run scripts/inspect_bindings.py checkpoints/06/twin.usda
```

**Expected:** three source IDs and the serial on `Printer_01`.

**Unchanged:** no existing source layer and no asset needed editing. Only the root got one more sublayer entry. `validate_examples.py` confirms that `printer_type.usda`, `printer_01.usda` and `factory.usda` are byte-identical to checkpoint 03.

There is **no maintenance data integration** yet. The identity is in place before any data flows, and Part 2 relies on that.

!!! question "Discussion"
    Who should own `twin.usda`, the one file that every new integration touches? What would a team need to agree on before adding a fourth system?
