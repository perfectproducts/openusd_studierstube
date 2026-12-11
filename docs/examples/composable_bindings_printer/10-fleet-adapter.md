---
hide:
  - toc
---

# 10 · Fleet adapter

![Chapter 10 illustration](img/10.svg)

In the last chapter we wrote a value into the session layer by hand. Now let's get real readings. Our fleet manager speaks its own JSON, so we need to bring its records into a common pipeline, and keep the adapter that does this as small as possible.

**You start with:** `checkpoints/09/` (OpenUSD layers stay unchanged in Part 2 until chapter 17). **New:** the mapping [`contracts/adapters/print_farm.json`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/contracts/adapters/print_farm.json); the apps [`fleet_manager.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/fleet_manager.py), [`live_adapter.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/live_adapter.py) and [`edge_monitor.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/edge_monitor.py).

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

## Start the fleet manager

Our fleet manager is a small mock app with a web page. Let's start it, together with the adapter and the edge monitor. There is no edge service yet (that's chapter 11), so the adapter only maps the records and sends them nowhere:

```powershell
uv run scripts/run_live.py --no-edge --open
```

On Windows you can also start each part in its own window: `live_monitor.bat`, `live_adapter.bat --dry-run` and `live_fleet.bat`.

<figure markdown>
  ![The mock fleet manager: three printer cards, PRN-01 at 54 °C, PRN-02 at 42 °C and PRN-07 on the test bench at 35 °C, each with a chamber setpoint slider, and below them the export log of native records](img/live_fleet_manager.jpg)
  <figcaption>The fleet manager at <a href="http://127.0.0.1:8710/">http://127.0.0.1:8710/</a>. Each card is a printer of our farm; the export log below lists every record it publishes, in its own format, and what the webhook answered. (This picture is from chapter 17, when the edge already accepts two of the printers.)</figcaption>
</figure>

It simulates three printers. `PRN-01` and `PRN-02` are the two large-format printers of our shop floor. `PRN-07` is a test printer in the back room: the fleet manager knows it, but our twin doesn't, and it never will. Each printer reports every few seconds, and you control what it reports: the **setpoint** slider sets the chamber temperature it heads for, **Heat spike** adds 12 °C at once, **Printing** lets it cool down to room temperature, and **Publishing** stops its reports.

The fleet manager publishes each record to one webhook, `http://127.0.0.1:8711/records/chamber`. It doesn't know who listens there. In our shop, it's the adapter.

## Look at the native source data

Here is a record as the fleet manager publishes it, recorded from a run. All values are **simulated**:

```json title="contracts/readings/ch10_print_farm.jsonl"
--8<-- "contracts/readings/ch10_print_farm.jsonl"
```

`printer` is the fleet manager's ID for the printer, `chamber_temp` the reading in °C. Besides these two, the reference sample's ingestion contract **requires** an occurrence ID (`reading`), used for deduplication and unique within the source, and a timezone-qualified observation time (`observed_at`). A real feed must supply both. The adapter does not invent them.

## Write the mapping

The reference sample ships a generic JSON adapter ([`json_source.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/reference_sample/source/composable_bindings/reference/json_source.py)). We configure it with a mapping file, not with code:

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

Our live adapter uses this mapping with the sample's own `adapt()` function, unchanged. It differs from the sample's command-line adapter, [`reference.py adapt`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/reference_sample/reference.py), in only two ways. It takes its records from a webhook instead of a file, and it keeps running when the edge rejects one, because a live source keeps sending. To make the flow visible, it also reports every record to the edge monitor.

## Watch the ingestion requests

Open the edge monitor at <http://127.0.0.1:8720/>. Each row is one record: on the left as the fleet manager sent it, in the middle the **ingestion request** the adapter made of it. Click a row to see both in full. Here is the one for the record above:

```json
--8<-- "outputs/10_ingest.txt"
```

This is the request body the adapter posts to the edge service's `/ingest` endpoint, plus the current `config_revision`, which the adapter fetches from the edge first. Today the right-hand column says **not sent**: we started the adapter with `--dry-run`, and there is no edge yet.

Now move `PRN-01`'s setpoint slider. The value in the next requests follows. The `source_id` doesn't: it is `PRN-01` in every request, exactly as the fleet manager wrote it.

**The adapter knows nothing about OpenUSD.** No prim path, no stage, no colors. It also does not convert units silently: if the farm reported Fahrenheit, converting to the declared unit would be the adapter's explicit job.

??? example "Without the live apps: the same mapping, from a file"

    [`offline_edge.py --ingest-only`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/offline_edge.py) maps the recorded record with the same mapping and prints the request. It reads the contract but checks nothing against it in this mode:

    ```powershell
    uv run scripts/offline_edge.py --contract contracts/base_11 --mapping contracts/adapters/print_farm.json --input contracts/readings/ch10_print_farm.jsonl --ingest-only
    ```

## See how it composes: data, not layers

This time nothing is composed in OpenUSD. The new piece is a data flow:

```mermaid
flowchart LR
  F["fleet manager<br/>native record {printer, chamber_temp, ...}"] -- webhook --> A["adapter<br/>print_farm.json mapping"]:::new
  A --> I["ingestion request<br/>source · source_id · event_id · time · values"]
  I -.-> E["edge service (chapter 11)"]
  classDef new stroke:#2563eb,stroke-width:3px
```

All OpenUSD layers stay unchanged.

## Where we are

We now have readings in a common shape, keyed by `(print_farm, PRN-01)`. But nobody has decided yet which readings are acceptable: `PRN-07`'s requests look just as good as `PRN-01`'s. Stop the apps with Ctrl+C. In the next chapter, let's write the measurement contract and start the edge that checks it.

!!! question "Discussion"
    The adapter copies `PRN-01` verbatim. What would break if it "helpfully" translated fleet IDs to ERP IDs?
