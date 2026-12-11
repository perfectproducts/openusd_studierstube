---
hide:
  - toc
---

# 16 · Second information system

![Chapter 16 illustration](img/16.svg)

In the last chapter the fleet manager started reporting the loaded spool: how much filament is left, and which material. The ERP identity, however, has been on the prim since chapter 05 without any data behind it. The ERP knows something the fleet manager doesn't: **which order this printer runs next, and what it needs for it.** Let's see what it takes to let ERP data flow, and what happens when both systems meet on one prim.

**You start with:** chapter 15, the shop still running (`base_14` plus `extruder_15`, extruder export on). **New:** fragment `contracts/erp_16/`, mapping [`contracts/adapters/erp.json`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/contracts/adapters/erp.json), and the mock ERP, [`erp_mock.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/erp_mock.py).

## Write the ERP fragment

=== "events.json"

    ```json
    --8<-- "contracts/erp_16/events.json"
    ```

=== "bindings.json"

    ```json
    --8<-- "contracts/erp_16/bindings.json"
    ```

=== "view.json"

    ```json
    --8<-- "contracts/erp_16/view.json"
    ```

=== "rules.json"

    ```json
    --8<-- "contracts/erp_16/rules.json"
    ```

Unlike the extruder fragment, this one brings its **own asset** `(erp, EQ-4711)` and therefore its own `bindings.json` entry. The sample requires a catalog label for every declared asset.

The metric `erp.nextOrderFilament` is the amount of filament the next order needs, in grams. Like the spool in chapter 15, it carries text attributes, here two: the **material** the order needs, and the **order** number. A material is text, and so is an order number, `SO-2041`, so neither fits a numeric gauge on its own (chapter 15 explains the extension). There is no rule: the ERP doesn't decide alarms.

## Release an order in the ERP

Our ERP is running already: `run_live.py` started it with the other apps (on Windows on its own: `live_erp.bat`). Open it at <http://127.0.0.1:8730/>. It shows our two printers as the ERP knows them: equipment `EQ-4711` and `EQ-4712`, with a description, a location, a cost centre, and the **next order** planned on each. The ERP has never heard of `PRN-01`.

Production planning has scheduled order `SO-2041` on `EQ-4711`, a housing that needs 380 g of carbon-fibre filled PETG (`PETG-CF`). Click **Save and release** for `EQ-4711`. The ERP publishes a change record for the equipment, in its own format, to the adapter's webhook (topic `erp`):

```json title="contracts/readings/ch16_erp.jsonl (a recorded ERP change record, simulated)"
--8<-- "contracts/readings/ch16_erp.jsonl"
```

![The mock ERP: equipment EQ-4711 with next order SO-2041, 380 g PETG-CF, and EQ-4712 with SO-2042, 150 g PLA; below, the change record sent for EQ-4711, rejected because the contract declares no ERP order event type](img/live_erp.jpg)

The record is **rejected**: the contract doesn't know ERP orders yet. The adapter already has a mapping for them:

```json title="contracts/adapters/erp.json"
--8<-- "contracts/adapters/erp.json"
```

Let's add the fragment to the running configuration and release the order again:

```powershell
uv run python reference_sample/reference.py configure --add contracts/erp_16 --state .runtime/printer
```

(On Windows: `live_contract.bat +erp_16`.) Now the ERP's log says **accepted**, and the edge monitor shows a new binding in its latest-state panel: `erp/EQ-4711`, with 380 g and the attributes *material PETG-CF · order SO-2041*. Release an order for `EQ-4712` too: it is rejected, because the fragment declares only `EQ-4711`. Its turn comes with the second printer in chapter 17.

## Change the spool

At the printer, someone has to compare. In the fleet manager, `PRN-01`'s card says **Spool: PLA, 2xx g left** (the fleet manager started it with 240 g, and printing uses some). The next order needs 380 g of PETG-CF: wrong material, and not enough of it. The worker swaps the spool. In the fleet manager, pick **PETG-CF** next to `PRN-01`'s spool and click **Load new spool**. The printer reads the new spool's tag, and the fleet manager reports it right away, like any other extruder reading:

```json title="contracts/readings/ch16_spool_swap.jsonl (recorded, simulated)"
--8<-- "contracts/readings/ch16_spool_swap.jsonl"
```

This reading is the **acknowledgement**: nobody has to tick a box in the ERP, the printer itself says that PETG-CF is now loaded. Notice that the fleet manager knows nothing about orders, and the ERP knows nothing about spools. Neither system can make the comparison on its own.

## Watch two systems land on one prim

Let's look at the prim. Start the OpenUSD client on this chapter's checkpoint, give it a few seconds, and stop it with Ctrl+C. Its last lines show the composed state of `Printer_01`:

```powershell
uv run scripts/live_state.py listen checkpoints/16/twin.usda --state .runtime/printer
```

??? example "Without the live apps: the same story from recorded files"

    [`make_events.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/make_events.py) prints the [`offline_edge.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/offline_edge.py) commands it runs. For chapter 16 it chains the last chamber reading, the extruder readings of chapter 15, the ERP record and the spool swap into one stream. With only the edge running, `reference.py adapt` sends the same files, with the mappings `erp.json` and `print_farm_extruder.json`.

    ```powershell
    uv run scripts/make_events.py 16
    uv run scripts/live_state.py apply checkpoints/16/twin.usda out/ch16_events.jsonl --view contracts/base_14/view.json
    ```

    ```text
    --8<-- "outputs/16_apply.txt"
    ```

Fleet events (`urn:example:source:print_farm`, `PRN-01`) and the ERP event (`urn:example:source:erp`, `EQ-4711`) arrive independently and resolve to **the same prim**, because both IDs are composed on it (chapters 04 and 05). **Source ownership is preserved:** each value keeps its issuing system in the event, and neither system learns the other's ID.

**There is no cross-system lookup table in the client.** "PRN-01 is EQ-4711" is never written down anywhere except as two `sourceIds` entries on one prim, each owned by its integration.

That is why the comparison happens here, and nowhere else. The edge sees a fleet event for `PRN-01` and an ERP event for `EQ-4711`; it doesn't know they are the same machine. On the composed prim they are next to each other:

```text
live:filamentRemaining:material  = "PETG-CF"    from the fleet manager (the spool the printer reports)
live:nextOrderFilament:material  = "PETG-CF"    from the ERP (what order SO-2041 needs)
live:filamentRemaining           = 1000         >= live:nextOrderFilament = 380
```

Before the swap, the first line said `"PLA"` and the third about `220`. A worker's tablet, or the 3D view, can show the mismatch by reading two attributes of one prim. Matching the two systems was done once, in the binding layers, not in the screen that shows it.

## See how it composes

Both event streams go through the same index and end up on the same prim:

```mermaid
flowchart LR
  F["print_farm event · PRN-01"] --> I["index"]
  E["erp event · EQ-4711"]:::new --> I
  I --> P["/World/Shopfloor/Printer_01<br/>sourceIds.print_farm · sourceIds.erp"]
  classDef new stroke:#2563eb,stroke-width:3px
```

**Unchanged:** `erp_binding.usda` (written in chapter 05, now used for the first time), every other layer, the fleet contract and adapter.

## Where we are

Our printer now receives data from two independent systems, and the only thing connecting them is the composed prim. Now that we can add metrics and systems, let's add something bigger: a second physical printer of the same model.

!!! question "Discussion"
    Muting `erp_binding.usda` would make ERP events unmatched in OpenUSD but still visible in the console. Is that the right failure mode for order data?

!!! question "Discussion"
    Where should the check "loaded material = material of the next order" run: in the edge, in the ERP, in the fleet manager, or in a consumer of the composed twin? Who would have to know that `PRN-01` and `EQ-4711` are the same printer in each case?
