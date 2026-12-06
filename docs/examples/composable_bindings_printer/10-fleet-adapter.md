---
hide:
  - toc
---

# 10 · Fleet adapter

![Chapter 10 illustration](img/10.svg)

In the last chapter we wrote a value into the session layer by hand. Now let's get real readings. The fleet manager speaks its own JSON, so we need to bring its records into a common pipeline, and keep the adapter that does this as small as possible.

**You start with:** `checkpoints/09/` (OpenUSD layers stay unchanged in Part 2 until chapter 17). **New:** [`contracts/adapters/print_farm.json`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/contracts/adapters/print_farm.json), [`contracts/readings/ch10_print_farm.jsonl`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/contracts/readings/ch10_print_farm.jsonl).

## Meet the fleet manager

A print shop with more than a handful of printers doesn't send jobs to each machine by hand. It runs a **fleet manager**: print-farm software, either the printer vendor's cloud service or a self-hosted tool, that is connected to every printer of the farm. It does the day-to-day work of the farm:

* **Job queue and dispatch:** it takes print jobs, picks a free printer that has the right material loaded, and sends the job to it.
* **Monitoring:** it watches each printer while it prints (progress, temperatures, errors, door and filament sensors) and stops or reschedules a job when something goes wrong.
* **Fleet housekeeping:** firmware updates, utilisation statistics, filament usage, and which printer is idle, busy or offline.

To do that, the fleet manager polls or receives telemetry from every printer anyway, every few seconds. Its operators look at it in the fleet manager's own dashboard. Our twin is just **one more consumer** of data the fleet manager already has.

That's why it emits records. Most fleet managers can publish what they observe to other systems, through an export, a webhook, a message broker or a stream. Each **record** is one observation, in the fleet manager's own format: "printer `PRN-01` reported a chamber temperature of 54 °C at 09:00". It is the same `PRN-01` we bound in [chapter 04](04-fleet-identity.md), because that is the name the fleet manager uses for this printer.

The chamber temperature is a good first value to connect. Many materials warp or crack if the enclosure is too cold or too hot, so the operators care about it, and in chapter 13 it gets an alarm.

Two things are worth noticing:

* **The fleet manager doesn't know about the twin.** It doesn't know OpenUSD, prim paths or our serial number, and it shouldn't have to. It publishes records, and whoever subscribes decides what to do with them.
* **Its format is its own.** Field names, units and IDs are whatever its vendor chose. Another fleet manager, or the next version of this one, may name them differently. That is the job of the adapter in this chapter: translating *field names* into a common shape, while leaving the *values*, and above all the ID, untouched.

In this tutorial there is no real fleet manager. A JSON Lines file stands in for its output.

## Look at the native source data

Let's look at a fleet record as the fleet manager might emit it. All values are **simulated**:

```json title="contracts/readings/ch10_print_farm.jsonl"
--8<-- "contracts/readings/ch10_print_farm.jsonl"
```

`printer` is the fleet manager's ID for the printer, `chamber_temp` the reading in °C. Besides these two, the reference sample's ingestion contract **requires** an occurrence ID (`reading`), used for deduplication and unique within the source, and a timezone-qualified observation time (`observed_at`). A real feed must supply both. The adapter does not invent them.

## Write the mapping

The reference sample ships a generic JSON Lines adapter ([`reference.py adapt`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/reference_sample/reference.py), in [`json_source.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/reference_sample/source/composable_bindings/reference/json_source.py)). We configure it with a mapping file, not with code:

```json title="contracts/adapters/print_farm.json"
--8<-- "contracts/adapters/print_farm.json"
```

| Native field | Ingestion field |
|---|---|
| (fixed) | `source = "print_farm"`, the issuing system |
| `printer` | `source_id = "PRN-01"`, verbatim, no translation |
| `reading` | `event_id` |
| `observed_at` | `time` |
| `chamber_temp` | `values["printer.chamberTemperature"] = 54` |
| (fixed) | `event_type = "org.example.printfarm.chamber.v1"` |

## Check the resulting ingestion request

Here is what comes out of the mapping:

```json
--8<-- "outputs/10_ingest.txt"
```

This is the request body that [`reference.py adapt`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/reference_sample/reference.py) posts to the service's `/ingest` endpoint, plus the current `config_revision`, which the adapter fetches first ([`json_source.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/reference_sample/source/composable_bindings/reference/json_source.py)). The output above comes from the offline stand-in (`--ingest-only`), which uses the same mapping semantics.

**The adapter knows nothing about OpenUSD.** No prim path, no stage, no colors. It also does not convert units silently: if the farm reported Fahrenheit, converting to the declared unit would be the adapter's explicit job.

## See how it composes: data, not layers

This time nothing is composed in OpenUSD. The new piece is a data flow:

```mermaid
flowchart LR
  N["native record<br/>{printer, chamber_temp, ...}"] --> A["adapter<br/>print_farm.json mapping"]:::new
  A --> I["ingestion request<br/>source · source_id · event_id · time · values"]
  I -.-> E["edge service (chapter 11)"]
  classDef new stroke:#2563eb,stroke-width:3px
```

## Try it yourself

Without the service, let's run the offline stand-in:

```powershell
uv run scripts/offline_edge.py --contract contracts/base_11 --mapping contracts/adapters/print_farm.json --input contracts/readings/ch10_print_farm.jsonl --ingest-only
```

With the sample, we'll send this record in chapter 11, **after** the contract is active: an undeclared metric or device is rejected (chapter 11 shows both).

All OpenUSD layers stay unchanged.

## Where we are

We now have readings in a common shape, keyed by `(print_farm, PRN-01)`. But nobody has decided yet which readings are acceptable. In the next chapter, let's write the measurement contract that the edge validates against.

!!! question "Discussion"
    The adapter copies `PRN-01` verbatim. What would break if it "helpfully" translated fleet IDs to ERP IDs?
