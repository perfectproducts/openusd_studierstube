---
hide:
  - toc
---

# Architecture: the whole picture

![Architecture](img/architecture.svg)

Two halves meet in exactly one place: the OpenUSD client joins an event key `(source system, source ID)` to the composed `assetInfo.sourceIds` and writes **transient** state into the session layer.

## The live half (composable bindings)

```mermaid
flowchart LR
  subgraph Sources
    PF["print_farm"]
    ERP["erp"]
  end
  PF --> AD["adapters<br/>field mapping only"]
  ERP --> AD
  AD --> EDGE["edge service<br/>composed JSON contract<br/>validate · alarm rules · CloudEvents"]
  EDGE --> BUS["event bus<br/>SSE snapshot + live"]
  BUS --> CON["console / dashboard"]
  BUS --> LOG["capture log"]
  BUS --> USD["OpenUSD client"]
```

* **Adapters** map native fields to the ingestion contract and know nothing about OpenUSD.
* The **edge** accepts only what the composed contract declares. It decides alarms once and publishes CloudEvents with OTLP-shaped gauges.
* **JSON fragments are additive and validated** (`configure --add`). They are not OpenUSD composition arcs: there is no strength ordering, and conflicts are rejected.
* **Dashboard and log** consume the same stream without any OpenUSD dependency. An event that is unmatched in OpenUSD is still delivered to them.

## The spatial half (OpenUSD)

```mermaid
flowchart TB
  SES["session layer<br/>live:* · StatusLight color · runtime variant selection"] --> ROOT["twin.usda (root)"]
  ROOT -- sublayer --> MB["maintenance_binding.usda"]
  ROOT -- sublayer --> EB["erp_binding.usda"]
  ROOT -- sublayer --> FB["fleet_binding.usda"]
  ROOT -- sublayer --> PV["planning_view.usda"]
  ROOT -- sublayer --> FA["shopfloor.usda"]
  FA -. reference .-> P1["printer_01.usda<br/>serial"]
  P1 -. reference .-> PT["printer_type.usda"]
  PT -- "{representation}" --> REP["detailed · simplified · simulation"]
  CLIENT["OpenUSD client"] == writes ==> SES
```

| Concern | Owner | Where |
|---|---|---|
| What a printer of this model looks like | product publisher | `printer_type.usda` + representation assets |
| Which printer this is | asset owner | `printer_01.usda` (`serialNumber`) |
| Where it stands | scene integrator | `shopfloor.usda` |
| How each system names it | each integration | one binding layer per system |
| How an application wants to see it | the application | `planning_view.usda` or session |
| What it measures right now | runtime | session layer, never saved |

## Two kinds of composition, side by side

Both halves are "composable", but in different ways. Let's put them next to each other:

| | OpenUSD composition | Integration contract |
|---|---|---|
| What it composes | representations, identities, placement, transient state | what each system may send: events, rules, views, bindings |
| Mechanism | references, sublayers, variant sets, metadata dictionaries | additive JSON fragments (`configure --add`) |
| Conflicts | resolved by composition strength: the stronger opinion wins, silently | rejected: a conflicting fragment is not activated |
| Where live state lives | session layer, never saved | event stream: SSE snapshot + live |

They meet through **shared identities**: the pair `(source system, source ID)` appears in the binding layers on one side and in the contract and events on the other.

## Six levels of composability

Looking back over the 18 chapters, the printer was composed on six levels:

1. **Asset composition**: one product type, referenced by every physical printer (chapters 01, 17).
2. **Spatial composition**: the shop floor places the asset (chapter 03).
3. **Identity composition**: each system contributes its own ID in its own layer (chapters 04–06).
4. **Semantic composition**: contracts add metrics, rules and views without touching OpenUSD (chapters 11–16).
5. **State composition**: live values and colors arrive in the session layer (chapters 09, 12–14).
6. **Representation independence**: the geometry can switch while the identity stays (chapter 18).

The physical printer never changed geometrically. What changed is our ability to understand it.

## What OpenUSD is not

* **Not the event bus.** Values arrive through the service; the stage only reflects the latest one.
* **Not the historian.** Session state disappears with the stage. "Temperature yesterday at 14:32" is a query to the *source system's* history through the same `(system, ID)` pair. The reference sample preserves that identity but does **not** implement a history lookup.
* **Capture ≠ history.** The sample's capture/replay records *its own live stream* for debugging and demos. That is different from authoritative source history.

## The two "same/different" chapters

| | [17 · Second printer](17-second-printer.md) | [18 · Representations](18-variants.md) |
|---|---|---|
| Same | product type | physical entity |
| Different | entities (serial, IDs, temperatures) | geometry (detailed / simplified / collision) |
| Mechanism | two references to one type | one variant set |

## Closing

The digital twin is not a monolithic model. It is an extensible composition of independently maintained representations, identities, knowledge and state. OpenUSD supplies spatial and asset composition; composable bindings connect the represented physical entity to authoritative information systems. Geometry can change without changing identity, and new information can be added without rebuilding geometry.
