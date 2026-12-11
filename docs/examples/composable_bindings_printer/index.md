---
hide:
  - toc
---

# From a 3D Printer to a Composable Digital Twin

In this tutorial we run a small 3D print shop. We'll take one of our printers and build its digital twin in eighteen small steps. In each chapter we add **exactly one** composition or capability. We start with plain OpenUSD and finish with live, validated measurements that find their way to the right prim, without a hard-coded mapping anywhere.

<figure markdown>
  ![Left: a real large-format resin 3D printer on a lab stand. Right: the SimReady printer, rendered with ovrtx](img/real_vs_twin.jpg)
  <figcaption>The physical world and its counterpart. <strong>Left:</strong> a comparable real large-format resin printer in a university lab (photo: <a href="https://commons.wikimedia.org/wiki/File:BMES_Make-A-Thon_2025_-_54278645492.jpg">UC Davis College of Engineering</a>, <a href="https://creativecommons.org/licenses/by/2.0">CC BY 2.0</a>, via Wikimedia Commons, cropped). <strong>Right:</strong> the NVIDIA SimReady printer we use as its digital twin, rendered with ovrtx. The SimReady asset does not model this exact product, and all identifiers in this tutorial are fictional.</figcaption>
</figure>

By the end, the printer on the right will know which machine it stands for, what three information systems call it, and how hot it is right now.

![The running example: one printer, growing one layer at a time](img/04.svg)

The tutorial follows the pattern described in the Microsoft/NVIDIA white paper [*Composable Bindings: Simplified System Integration*](https://aka.ms/ComposableBindings) (Christoph Berlin and Aaron Luk, November 2025). It uses NVIDIA's [composable-bindings reference sample v0.3.0](https://github.com/NVIDIA-Omniverse/omniverse-labs/tree/main/samples/composable-bindings-reference-sample) for the live half (contracts, edge service, events).

## The scenario: our print shop

Throughout this tutorial, **we are the people running a print shop**. Customers send us 3D print jobs; we print them on our own machines and deliver the parts. We buy the printers, set them up on our shop floor, run them and keep them running.

<figure markdown>
  ![Our shop floor from above: preparation tables at the windows, two printers against the back wall, an inspection station, a rack and a tool cart](img/shopfloor_overview.png)
  <figcaption>Our shop floor, rendered with ovrtx: two printers in the additive-manufacturing area, preparation tables at the windows, the inspection station at the back right.</figcaption>
</figure>

<figure markdown>
  ![The two printers at eye level, with the inspection station's screen on the right](img/render_17_two_printers.png)
  <figcaption>The same room at eye level. The two printers are the twin we build in this tutorial, as it stands after chapter 17, with that chapter's readings applied: printer 1 is at 65 °C, an alarm, so its status light is red; printer 2 is at 42 °C, so its light is blue.</figcaption>
</figure>

Like any business of our size, we already run several information systems, and each of them knows our printers in its own way:

| Our system | What we use it for | Printer 1 is called | What it sends in this tutorial |
|---|---|---|---|
| **Fleet manager** (print farm) | running print jobs on the machines and watching their state | `PRN-01` | chamber temperature (chapters 10–14), nozzle temperature and the loaded spool (chapter 15) |
| **ERP** | purchasing, accounting, our equipment records | `EQ-4711` | the next order and the filament it needs (chapter 16) |
| **Maintenance** | planning service and keeping service records | `M-0815` | nothing yet: the ID is bound, but no data is connected |

In this tutorial our systems are small mock apps that run on your machine: a fleet manager and an ERP, each with its own web page. Here is the fleet manager, with a card for each printer of our farm and, below, every record it publishes in its own format. You set the temperatures yourself, and from Part 2 on you watch the readings flow into the twin:

<figure markdown>
  ![The mock fleet manager: three printer cards, PRN-01 at 54 °C, PRN-02 at 42 °C and PRN-07 on the test bench at 35 °C, each with a chamber setpoint slider and buttons, and below them the export log of native records with the webhook's answers](img/live_fleet_manager.jpg)
  <figcaption>The mock fleet manager. Each card is a printer with a setpoint slider; the export log lists every record it publishes and whether it was accepted. <code>PRN-07</code>, a test printer, is rejected: the twin doesn't know it.</figcaption>
</figure>

The printers themselves come from a **manufacturer**, the one party outside our organization. It describes the model once for all its customers; NVIDIA's SimReady printer plays that part here.

None of our systems knows about 3D, and none of them knows the others' IDs. What we want is **one 3D view of our shop floor** in which each printer shows what our systems know about it right now: which machine it is, how hot it is, whether that's a problem. We want it without building yet another system that copies their data, and without a mapping table that someone has to keep up to date by hand.

## What we want to show

The print shop is the setting; the subject is how to connect a 3D scene to the systems an organization already has. Along the way we want to show:

* **One printer, many names.** The same machine is `SN-2026-001` on its type plate, `PRN-01` in the fleet manager, `EQ-4711` in the ERP, `M-0815` in maintenance and `/World/Shopfloor/Printer_01` on the stage. Each system adds its own ID in its own layer, and none overwrites another. *Chapters 02–08.*
* **A star, not a web.** Each system connects once, to one integration layer in the middle, instead of to every other system. Three sources and three consumers need six connections, not nine, and meaning (what's valid, what's an alarm, which colour) is defined once and is the same everywhere. This is the core idea of the white paper. *[Part 2](part2.md#a-star-not-a-web), chapters 10–13.*
* **Readings find their printer by identity, not by path.** A reading for `(print_farm, PRN-01)` reaches the right prim through the composed bindings. No system ever needs to know a prim path. *Chapters 08 and 12.*
* **Live values stay out of the files.** A temperature lives in the session layer and is never saved into a scene file. *Chapters 09 and 12.*
* **Meaning is decided once.** When a chamber temperature counts as an alarm, and which colour it shows, is decided in one place, so every client, the 3D view included, agrees. *Chapters 13 and 14.*
* **The shop grows without rebuilding.** A new sensor, ERP data, a second printer and a planning view each arrive as new files next to the existing ones. *Chapters 15–18.*

What we leave out: customer orders and the print jobs themselves are not modelled, the systems are simulated, and every identifier and reading is fictional. Running the shop is not the point; connecting it is.

## Before we start: three things that are easy to mix up

| | Lives in | Example |
|---|---|---|
| **Product type**: what every printer of this model looks like | `printer_type.usda` | geometry, a status light |
| **Physical entity**: *this* printer, with its own identity | `printer_01.usda` | serial `SN-2026-001` |
| **Spatial representation**: where it stands in a scene | `shopfloor.usda` | `/World/Shopfloor/Printer_01` at (-1.45, 2.4, 0) m |

On top of that, **integrators** contribute source identities (one layer per system), and the **runtime** owns transient state (the session layer). A *binding* is the pair **(source system, source ID)**, for example `(print_farm, PRN-01)`. It is not a prim path and not a network endpoint.

## Identifiers used throughout

All identifiers are **fictional exercise values**, not manufacturer or company records. All readings are **simulated**.

| | Printer 1 | Printer 2 (from chapter 17) |
|---|---|---|
| Serial number | `SN-2026-001` | `SN-2026-002` |
| Fleet manager | `(print_farm, PRN-01)` | `(print_farm, PRN-02)` |
| ERP | `(erp, EQ-4711)` | `(erp, EQ-4712)` |
| Maintenance | `(maintenance, M-0815)` | – |
| Stage path | `/World/Shopfloor/Printer_01` | `/World/Shopfloor/Printer_02` |

## Where we're going

We'll start by meeting the people behind each layer, then work through four parts. First we model the printer in plain OpenUSD. Then we connect it to live data. After that we extend it, purely by composition. Finally we step back and look at the whole picture.

| Part | Chapters | We add |
|---|---|---|
| 0 · The project | [00](00-who-brings-what.md) | the roles, the phases and the hand-offs |
| 1 · OpenUSD first | [01](01-product-asset.md)–[09](09-session-state.md) | product type, identity, placement, three binding layers, muting, an index, session state |
| 2 · Connect to the physical world | [10](10-fleet-adapter.md)–[14](14-presentation.md), [consumers](consumers.md) | a live print shop (mock fleet manager, edge service, edge monitor), adapter, measurement contract, live events on the stage, alarm rule, status color, a dashboard and a historian |
| 3 · Extend by composition | [15](15-additional-measurement.md)–[18](18-variants.md) | a second metric, a second system, a second printer, alternative representations |
| 4 · Synthesis | [Architecture](architecture.md), [Hands-on recap](exercises.md) | the whole picture and a final exercise |

## Who brings what

Even one printer brings nine parties together across five phases: the printer manufacturer, the asset owner, the layout planner, the fleet, ERP and maintenance teams, the twin integrator, operations and a planning application. All but the manufacturer belong to our own print shop. [Chapter 00](00-who-brings-what.md) introduces them, and shows which layer or file each one brings.

## Set up your workspace

Python, uv, the example files, usdview and the SimReady assets: [Set up your workspace](setup.md) gets everything ready in a few minutes.

## Reference sample vs. this tutorial

| From the reference sample (v0.3.0) | Pedagogical extension of this tutorial |
|---|---|
| `assetInfo.sourceIds.<system>.id` convention (inspired by [OpenUSD-proposals#105](https://github.com/PixarAnimationStudios/OpenUSD-proposals/pull/105), not a standardized schema) | one binding layer per source system, sublayered into `twin.usda` |
| `events.json`, `rules.json`, `view.json`, `bindings.json`, `configure --add/--set`, `adapt` | the printer contracts and adapter mappings in `contracts/` |
| CloudEvents + OTLP-shaped gauge envelope, SSE snapshot/live stream | [`scripts/live_state.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/live_state.py), a small OpenUSD client |
| Kit client colors all renderable descendants of a bound prim in a session sublayer | this client writes `live:*` floats and colors only `<prim>/StatusLight` |
| – | `assetInfo.serialNumber`, the `representation` variant set, the asset-local binding refactor |
| `reference.py adapt` (reads a file, stops at the first rejection) | the live print shop: mock fleet manager and ERP with web pages, a webhook adapter using the sample's `adapt()`, an edge monitor ([`run_live.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/run_live.py)) |

**Diagram conventions.** In the composition diagrams, solid arrows are **sublayers** (one layer stack), dashed arrows are **references** (a new layer stack is composed onto a prim), and blue outlines mark what is new in a chapter. The figure at the top of each chapter is conceptual, not an OpenUSD render. In Part 1 and chapter 18 it shows the layer stack on the left, strongest on top, with one color per owner, and what is composed on `Printer_01` on the right; a **NEW** badge marks what the chapter adds. From chapter 10 to 17 it shows the event flow instead, from left to right: a source system's native record, the adapter, the edge service, the public event and the OpenUSD client with what it writes into the session layer. Blue marks what the chapter adds. The printer images inside the chapters are real ovrtx renders of the checkpoint files.

Once [`validate_examples.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_examples.py) passes, you're ready. Let's start with [who brings what](00-who-brings-what.md), then [chapter 01](01-product-asset.md), where we describe what every printer of this model has in common.
