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
  ![The two printers at eye level, with the inspection station's screen on the right](img/shopfloor_eye_level.png)
  <figcaption>The same room at eye level. The two printers are the twin we build in this tutorial, as it stands after chapter 18, with the readings of chapter 17 applied: printer 1 is at 65 °C, an alarm, so its status light is red; printer 2 is at 42 °C, so its light is blue.</figcaption>
</figure>

Like any business of our size, we already run several information systems, and each of them knows our printers in its own way:

| Our system | What we use it for | Printer 1 is called | What it sends in this tutorial |
|---|---|---|---|
| **Fleet manager** (print farm) | running print jobs on the machines and watching their state | `PRN-01` | chamber temperature (chapters 10–14), nozzle temperature (chapter 15) |
| **ERP** | purchasing, accounting, our equipment records | `EQ-4711` | the purchase price (chapter 16) |
| **Maintenance** | planning service and keeping service records | `M-0815` | nothing yet: the ID is bound, but no data is connected |

The printers themselves come from a **manufacturer**, the one party outside our organization. It describes the model once for all its customers; NVIDIA's SimReady printer plays that part here.

None of our systems knows about 3D, and none of them knows the others' IDs. What we want is **one 3D view of our shop floor** in which each printer shows what our systems know about it right now: which machine it is, how hot it is, whether that's a problem. We want it without building yet another system that copies their data, and without a mapping table that someone has to keep up to date by hand.

## What we want to show

The print shop is the setting; the subject is how to connect a 3D scene to the systems an organization already has. Along the way we want to show:

* **One printer, many names.** The same machine is `SN-2026-001` on its type plate, `PRN-01` in the fleet manager, `EQ-4711` in the ERP, `M-0815` in maintenance and `/World/Factory/Printer_01` on the stage. Each system adds its own ID in its own layer, and none overwrites another. *Chapters 02–08.*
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
| **Spatial representation**: where it stands in a scene | `factory.usda` | `/World/Factory/Printer_01` at (2, 1, 0) m |

On top of that, **integrators** contribute source identities (one layer per system), and the **runtime** owns transient state (the session layer). A *binding* is the pair **(source system, source ID)**, for example `(print_farm, PRN-01)`. It is not a prim path and not a network endpoint.

## Identifiers used throughout

All identifiers are **fictional exercise values**, not manufacturer or company records. All readings are **simulated**.

| | Printer 1 | Printer 2 (from chapter 17) |
|---|---|---|
| Serial number | `SN-2026-001` | `SN-2026-002` |
| Fleet manager | `(print_farm, PRN-01)` | `(print_farm, PRN-02)` |
| ERP | `(erp, EQ-4711)` | `(erp, EQ-4712)` |
| Maintenance | `(maintenance, M-0815)` | – |
| Stage path | `/World/Factory/Printer_01` | `/World/Factory/Printer_02` |

## Where we're going

We'll start by meeting the people behind each layer, then work through four parts. First we model the printer in plain OpenUSD. Then we connect it to live data. After that we extend it, purely by composition. Finally we step back and look at the whole picture.

| Part | Chapters | We add |
|---|---|---|
| 0 · The project | [00](00-who-brings-what.md) | the roles, the phases and the hand-offs |
| 1 · OpenUSD first | [01](01-product-asset.md)–[09](09-session-state.md) | product type, identity, placement, three binding layers, muting, an index, session state |
| 2 · Connect to the physical world | [10](10-fleet-adapter.md)–[14](14-presentation.md) | adapter, measurement contract, live events on the stage, alarm rule, status color |
| 3 · Extend by composition | [15](15-additional-measurement.md)–[18](18-variants.md) | a second metric, a second system, a second printer, alternative representations |
| 4 · Synthesis | [Architecture](architecture.md), [Hands-on recap](exercises.md) | the whole picture and a final exercise |

## Who brings what

Even one printer brings nine parties together across five phases: the printer manufacturer, the asset owner, the layout planner, the fleet, ERP and maintenance teams, the twin integrator, operations and a planning application. All but the manufacturer belong to our own print shop. [Chapter 00](00-who-brings-what.md) introduces them, and shows which layer or file each one brings.

## Set up your workspace

Let's get the files and tools ready first. Everything lives in [`examples/composable_bindings_printer`](https://github.com/perfectproducts/openusd_studierstube/tree/main/examples/composable_bindings_printer) of this repository. You can also <a href="composable_bindings_printer.zip" download>download it as a zip</a>. The OpenUSD part needs only Python and [uv](https://docs.astral.sh/uv/):

```powershell
cd examples/composable_bindings_printer   # from the zip: cd composable_bindings_printer
uv sync                                   # usd-core 26.11, Python 3.11-3.13
uv run scripts/validate_examples.py       # 294 checks over all checkpoints
```

Run every command in this tutorial from that folder (`examples/composable_bindings_printer` in the repository, `composable_bindings_printer` from the zip). The commands work the same way in PowerShell and in bash, including Git Bash on Windows. The live part of chapters 10–17 calls the reference sample as `uv run python reference_sample/reference.py`, so it runs with the example's own Python (from `uv sync`) whatever `python` points at on your machine, for example a pyenv shim with no version set.

**Checkpoints.** `checkpoints/01` … `checkpoints/18` are cumulative and complete: each folder contains every layer written up to that chapter, so you can open any chapter without doing the earlier ones. Shared geometry lives once in `assets/`. All OpenUSD files are generated by `scripts/generate_checkpoints.py`, and the pages include them verbatim.

**Viewing.** `usd-core` has no viewer. If you have `usdview` (from a full OpenUSD build or NVIDIA's prebuilt binaries) or an Omniverse Kit app, open any `twin.usda`. The pages show the composed results as text output captured from real runs of the scripts.

### The printer geometry

For the "detailed" geometry we use NVIDIA's **SimReady 3D printer**. Let's fetch it next:

```powershell
uv run scripts/fetch_assets.py                    # OpenUSD layers + MDL, ~30 MB, no textures
uv run scripts/fetch_assets.py --textures         # optional: plus ~0.9 GB of textures
```

If you skip this step, or are working offline, the repository falls back to a **procedural printer** (`assets/procedural_printer.usda`): boxes in the same frame and size as the real asset. You can switch to it at any time with `uv run scripts/fetch_assets.py --use procedural`.

The script downloads `equipment_3d_printer_a01` from the Hugging Face dataset [nvidia/simready-assets](https://huggingface.co/datasets/nvidia/simready-assets) into `assets/vendor/` (git-ignored) and rewrites `assets/printer_detailed.usda`.

![The SimReady 3D printer, rendered with ovrtx](img/render_simready_front.png)

!!! info "Attribution"
    3D printer model: **NVIDIA SimReady Assets, `equipment_3d_printer_a01`**, licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) (license file and `com.nvidia.simready.packaging.json` in the downloaded package, package id `…equipment_3d_printer_a01.2026.10.09…`). The asset is not redistributed in this repository.

Captured outputs on these pages were produced with the SimReady asset (textures not downloaded). With the procedural fallback, prim counts and names under `Geometry` differ; everything else is the same.

### The shop floor (optional)

The room in the pictures above is in `assets/shopfloor/`. The tutorial doesn't need it; it is there to look at and to build on. Its furniture is SimReady too, and `--shopfloor` fetches it together with the printer:

```powershell
uv run scripts/fetch_assets.py --shopfloor              # printer and furniture, ~120 MB without textures
uv run scripts/fetch_assets.py --shopfloor --textures   # with all textures, ~1.5 GB
```

Then open `scenes/shopfloor_twin.usda` in `usdview` or an Omniverse Kit app. That file is the scene in the pictures: it sublayers the twin of chapter 18 and the room, turns off the room's placeholder printers and puts ours in their place, all without changing either. The room on its own, with its placeholder printers, is `assets/shopfloor/Shopfloor_printer_fit.usda`.

The status lights in the pictures come from live data. Once you have worked through chapter 17, the same command as there applies its readings to the shop floor, because the readings find their printers by identity, not by path:

```powershell
uv run scripts/live_state.py apply scenes/shopfloor_twin.usda out/ch17_events.jsonl --view contracts/base_17/view.json --snapshot out/shopfloor_snapshot
```

Then open `out/shopfloor_snapshot/view.usda`.

Furniture: NVIDIA SimReady Assets `table_metal_stainless_a03`, `storage_shelf_basic_a01`, `equipment_mechanic_tool_cart_g01` and `wasteManagement_trashBin_wheeled_a01`, [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/), not redistributed here. The room, props and filament spools were modelled for this tutorial. See `assets/shopfloor/README.md` for the files and what is changed.

### The reference sample (Part 2 onwards)

Chapters 10–17 use NVIDIA's [composable-bindings reference sample](https://github.com/NVIDIA-Omniverse/omniverse-labs/tree/main/samples/composable-bindings-reference-sample) v0.3.0. It comes with the example, in `reference_sample/`: an unmodified copy of the parts the tutorial runs (service, edge, adapter, console client), under the sample's Apache-2.0 license. It needs Python 3.9+ and no pip install, so there is nothing to set up. Let's check that it starts:

```powershell
uv run python reference_sample/reference.py --help
```

`reference_sample/UPSTREAM.md` names the upstream commit (`4d41d90`, 2026-11-18) and lists what was left out (the Kit and dashboard clients, the docs and the tests). To explore those, clone the sample from GitHub.

Each OpenUSD step of Part 2 can also be followed **without** the service: `scripts/offline_edge.py` is a clearly labeled offline stand-in that turns native records into public events in the sample's envelope. The [validation report](validation.md) states exactly what was run and what was not.

## Reference sample vs. this tutorial

| From the reference sample (v0.3.0) | Pedagogical extension of this tutorial |
|---|---|
| `assetInfo.sourceIds.<system>.id` convention (inspired by [OpenUSD-proposals#105](https://github.com/PixarAnimationStudios/OpenUSD-proposals/pull/105), not a standardized schema) | one binding layer per source system, sublayered into `twin.usda` |
| `events.json`, `rules.json`, `view.json`, `bindings.json`, `configure --add/--set`, `adapt` | the printer contracts and adapter mappings in `contracts/` |
| CloudEvents + OTLP-shaped gauge envelope, SSE snapshot/live stream | `scripts/live_state.py`, a small OpenUSD client |
| Kit client colors all renderable descendants of a bound prim in a session sublayer | this client writes `live:*` floats and colors only `<prim>/StatusLight` |
| – | `assetInfo.serialNumber`, the `representation` variant set, the asset-local binding refactor |

**Diagram conventions.** In the composition diagrams, solid arrows are **sublayers** (one layer stack), dashed arrows are **references** (a new layer stack is composed onto a prim), and blue outlines mark what is new in a chapter. The figure at the top of each chapter is conceptual, not an OpenUSD render. On the left it shows the layer stack, strongest on top, with one color per owner. On the right it shows what is composed on `Printer_01` and, from chapter 10 on, the edge contract. A **NEW** badge marks what the chapter adds. The printer images inside the chapters are real ovrtx renders of the checkpoint files.

Once `validate_examples.py` passes, you're ready. Let's start with [who brings what](00-who-brings-what.md), then [chapter 01](01-product-asset.md), where we describe what every printer of this model has in common.
