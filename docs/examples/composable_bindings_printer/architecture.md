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
  ROOT -- sublayer --> FA["factory.usda"]
  FA -. reference .-> P1["printer_01.usda<br/>serial"]
  P1 -. reference .-> PT["printer_type.usda"]
  PT -- "{representation}" --> REP["detailed · simplified · simulation"]
  CLIENT["OpenUSD client"] == writes ==> SES
```

| Concern | Owner | Where |
|---|---|---|
| What a printer of this model looks like | product publisher | `printer_type.usda` + representation assets |
| Which printer this is | asset owner | `printer_01.usda` (`serialNumber`) |
| Where it stands | scene integrator | `factory.usda` |
| How each system names it | each integration | one binding layer per system |
| How an application wants to see it | the application | `planning_view.usda` or session |
| What it measures right now | runtime | session layer, never saved |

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
