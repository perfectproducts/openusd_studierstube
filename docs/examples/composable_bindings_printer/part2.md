---
hide:
  - toc
---

# Part 2 · Connect to the physical world

At the end of Part 1 our twin knows a lot about the printer. It knows the model, which machine it is, where it stands, and what each of our three systems calls it. But everything it knows was authored by someone at some point. It is a **model** of the printer, not a view of it: whether the printer is printing, idle, overheating or switched off, the twin cannot tell.

<figure markdown>
  ![The two printers at eye level, printer 1 with a red status light, printer 2 with a blue one](img/render_17_two_printers.png)
  <figcaption>Where Part 2 takes us: live chamber temperatures from the fleet manager, shown on the printers that measured them. Printer 1 is too hot, printer 2 is fine.</figcaption>
</figure>

## Why we want live data in the twin

Our systems already have this data: the fleet manager watches every printer, every few seconds. So why bring it into a 3D scene at all?

* **State in its place.** "PRN-01: 65 °C, alarm" is a line in a fleet dashboard. A red printer at the back wall, next to the door, is something a shift lead takes in at a glance, and walks to without looking up which machine `PRN-01` is.
* **Context that no single system has.** The room is part of the twin since chapter 03. When both printers under the same extraction duct heat up together, the duct is the likely suspect, not the printers. The fleet manager knows the temperatures, but not that the two printers share a duct.
* **One view across systems.** The fleet manager, the ERP and maintenance each show their own slice of the printer. In the twin they meet on one prim: its loaded spool next to the material its next order needs (chapter 16), and its service ID.
* **A starting point for more.** Remote support sees the machine and its readings at the same time. Planning and simulation can work with real utilisation instead of assumptions. Training can replay real situations. All of this needs a twin that knows what is happening now.

A twin that is never connected goes stale the day it is finished. Connecting it is what makes it a *digital twin* rather than a 3D model of the shop floor.

## What we want to avoid

Connecting a scene to live data is easy to do badly. The usual shortcuts are the ones that make a twin hard to keep running:

* **Hard-coded paths or mapping tables:** "`PRN-01` is `/World/Shopfloor/Printer_01`", maintained by hand in some script. It breaks the day a printer is renamed, moved or replaced.
* **Live values in scene files:** temperatures written into the layers, so that every save mixes facts about the printer with readings that were out of date a second later.
* **Logic in every client:** each viewer deciding for itself when 60 °C is too hot, and in which colour, so that the 3D view and the dashboard disagree.

Part 1 already prepared the way around the first two: readings find their prim through the composed bindings (chapter 08), and live values go into the session layer (chapter 09). Part 2 adds the rest.

## A star, not a web

All three shortcuts have the same root: each consumer is wired to each source on its own. That is what the white paper [*Composable Bindings: Simplified System Integration*](https://aka.ms/ComposableBindings) sets out to replace. It describes today's integrations as "brittle, point-to-point pipelines: custom scripts to reshape data, manual mappings to align bespoke schemas, and ongoing maintenance to keep the connections alive as assets, schemas, or visualization requirements evolve."

Count the connections in our print shop. We have three sources (fleet manager, ERP, maintenance) and, sooner or later, at least three consumers (a dashboard, the 3D twin, a historian or a report). Wired point to point, every consumer gets its own connection to every source: **3 × 3 = 9 integrations**, each with its own copy of the field mapping, the ID mapping, the alarm threshold and the colours. Every new source adds a connection to each consumer, every new consumer one to each source. And the nine copies drift apart: the dashboard calls 60 °C an alarm, the twin doesn't.

```mermaid
flowchart LR
  subgraph web ["Point to point: n × m"]
    direction LR
    F1["fleet manager"] --> D1["dashboard"] & T1["3D twin"] & H1["historian"]
    E1["ERP"] --> D1 & T1 & H1
    M1["maintenance"] --> D1 & T1 & H1
  end
```

The paper's answer is an integration layer in the middle that every system connects to once. In its words, composable bindings "ingest telemetry in its native form, enrich it with metadata, and harmonize it into a semantic model that preserves context", and publish the result to "multiple consumers". Each source needs one adapter, and each consumer one subscription: **3 + 3 = 6 connections**, and each new system adds exactly one.

```mermaid
flowchart LR
  subgraph star ["Star: n + m"]
    direction LR
    F2["fleet manager"] --> A2["adapter"]
    E2["ERP"] --> B2["adapter"]
    M2["maintenance"] --> C2["adapter"]
    A2 & B2 & C2 --> H["edge service<br/>contract · alarm rules<br/>one event format"]
    H --> D2["dashboard"] & T2["3D twin"] & R2["historian"]
  end
```

At the end of Part 2 we [build all three consumers](consumers.md) and check that they agree.

Fewer connections is the smaller win. The bigger one is that **meaning is defined once, in the middle, and is the same everywhere**:

* **Harmonize once.** The adapter translates a source's own format into the common shape once (chapter 10). No consumer ever parses fleet-manager JSON.
* **Validate once.** The contract decides once which readings, printers and units are accepted (chapter 11). Every consumer gets the same, already validated events.
* **Decide once.** The alarm rule runs once, at the edge, and the decision travels with the reading (chapter 13). The paper puts "business logic such as temperature thresholds" exactly there. The dashboard and the twin cannot disagree, because neither of them decides.
* **Publish once, consume many.** The edge sends one event format (CloudEvents with an OpenTelemetry-shaped payload, as in the paper) to every subscriber. A new consumer subscribes. It doesn't need a new integration, and no source has to change for it.

The same idea holds on the OpenUSD side, for identity. The fleet manager, the ERP and maintenance never learn each other's IDs: there is no table mapping `PRN-01` to `EQ-4711`. Each system binds its own ID to the prim once, in its own layer (chapters 04–06), and the composed prim is the hub where they meet. That is why the adapter must copy IDs verbatim (chapter 10): translating them would put a hidden point-to-point mapping back in.

Each system now depends only on the hub, not on the others. In the paper's words, the systems "can evolve independently, while the composable binding ensures they remain interoperable."

## What we build in Part 2

We follow one reading, the chamber temperature of `PRN-01`, from the fleet manager to the status light in the scene:

```mermaid
flowchart LR
  FM["fleet manager<br/>native record"] --> A["adapter<br/>(10)"]
  A --> E["edge service:<br/>contract (11)<br/>alarm rule (13)"]
  E --> EV["public event"]
  EV --> C["OpenUSD client (12)"]
  C --> S["session layer<br/>live value · status colour (14)"]
  EV --> D["console / dashboard"]
```

| Chapter | We add | It answers |
|---|---|---|
| [10](10-fleet-adapter.md) | an adapter for the fleet manager's records | How does a system's own data format get into a common pipeline? |
| [11](11-measurement-contract.md) | a measurement contract at the edge | Which readings do we accept, from which printers, in which unit? |
| [12](12-event-to-stage.md) | an OpenUSD client | How does an event find its prim, and what happens when it can't? |
| [13](13-alarm-rule.md) | an alarm rule | Who decides when a temperature is too hot, and where? |
| [14](14-presentation.md) | a status colour | How should a temperature look in 3D, and who decides that? |
| [Publish once, consume many](consumers.md) | a dashboard and a historian | Do three independent consumers really show the same thing? |

Two things stay out of scope. The twin only **reads**: it never sends commands back to a printer, which would need a very different level of safety and authorization. And the OpenUSD stage holds only the **current** state: live values are never saved (see the discussion of chapter 09). History belongs to a store that records the events, and at the end of this part we [build one, a historian](consumers.md#the-historian), as one more consumer.

## Our print shop, live

In this part we don't read readings from files: we run the shop. The example brings small mock versions of our systems, each a little web app, and NVIDIA's edge service in the middle. All of it runs on your machine, and every reading is simulated:

* The **fleet manager** simulates three printers. You set their chamber temperatures with a slider, provoke a heat spike or switch a printer off, and it publishes a record for each printer every few seconds, in its own format. It knows one printer more than the twin does: `PRN-07`, a test printer in the back room that nobody bound.
* The **ERP** keeps our equipment records, `EQ-4711` and `EQ-4712`, and the next production order planned on each machine. When planning releases an order, it publishes a change record. We connect it in [chapter 16](16-second-system.md), in Part 3; until then it runs alongside and waits.
* The **adapter** receives the records of both systems on a webhook, maps them (chapter 10) and posts them to the edge.
* The **edge service** of the [reference sample](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/reference_sample/reference.py) validates, decides and publishes:

!!! note "What the edge service does"
    * It **receives** the ingestion requests that the adapters send, on `POST /ingest`, guarded by a token.
    * It **validates** each request against the contract and rejects what the contract doesn't declare: unknown event types, unbound printers, undeclared metrics, values that aren't numbers, observations from the future.
    * It **turns** each accepted request into a public event: a CloudEvent with OpenTelemetry-shaped gauges, units and a quality flag. The source's own format ends here.
    * It **decides** the alarms once, with the rule from the contract, and attaches each decision to the event.
    * It **publishes** the events as a stream: a new subscriber first gets a snapshot of the latest state, then every event as it comes.

    It knows nothing about OpenUSD: prim paths only appear in the clients.

* The **edge monitor** shows the middle of the star at work: each record as the source sent it, the ingestion request the adapter made of it, and what the edge did with it, published or rejected. Next to that it shows the active contract and the latest state of every binding.

<figure markdown>
  ![The mock fleet manager: three printer cards, PRN-01 at 54 °C, PRN-02 at 42 °C and PRN-07 on the test bench at 35 °C, each with a chamber setpoint slider and buttons, and below them the export log of native records with the webhook's answers](img/live_fleet_manager.jpg)
  <figcaption>The fleet manager, where the readings start. You set each printer's temperature; the export log lists every record it publishes, in its own format, and what came back. (This picture is from chapter 17, when the contract accepts both shop-floor printers.)</figcaption>
</figure>

<figure markdown>
  ![The mock ERP: equipment EQ-4711 with its description, location, cost centre and next order SO-2041 (380 g PETG-CF), a form to schedule and release the next order, the same for EQ-4712, and below the change records sent](img/live_erp.jpg)
  <figcaption>The ERP, the second system, at <a href="http://127.0.0.1:8730/">http://127.0.0.1:8730/</a>. It knows our printers as equipment <code>EQ-4711</code> and <code>EQ-4712</code>, never as <code>PRN-01</code>. Here the change record for <code>EQ-4711</code> is rejected, because the contract of chapter 11 doesn't declare ERP orders yet.</figcaption>
</figure>

<figure markdown>
  ![The edge monitor: a flow from the sources through the adapters and the edge to the event stream with counters, the active contract, the latest chamber temperature of PRN-01, and a list of records, PRN-01's published, PRN-02's and PRN-07's rejected](img/live_monitor_11.jpg)
  <figcaption>The edge monitor in chapter 11. Every two seconds, each printer reports. Only <code>PRN-01</code> is in the contract, so its readings are published; <code>PRN-02</code> and <code>PRN-07</code> are rejected.</figcaption>
</figure>

[Set up your workspace](setup.md#the-live-print-shop-part-2-onwards) lists the apps, their addresses and a batch file for each. Each chapter says which contract to run. Without the service, you can follow every OpenUSD step from recorded files instead: [`scripts/offline_edge.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/offline_edge.py) maps, validates and decides like the edge and writes the public events into a file. It checks less than the sample (no deduplication, no check for readings from the future), and of course nothing moves. Each chapter has the offline commands in a collapsed box.

Let's open the fleet manager: [chapter 10](10-fleet-adapter.md).
