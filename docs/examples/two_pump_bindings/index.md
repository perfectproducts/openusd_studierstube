---
hide:
  - toc
---

# Two-Pump Composable Bindings

!!! warning "Under construction"
    This example is still being written. Chapters, code and figures may change, and not every step has been checked end to end yet. For a complete, validated walkthrough of the pattern, start with the [3D printer tutorial](../composable_bindings_printer/index.md).

In the [3D printer tutorial](../composable_bindings_printer/index.md) we built a digital twin from scratch, one printer and one layer at a time. Now let's take the same pattern into a plant that already exists and has many owners: the cooling loop of an AI factory.

![The running example: a duty pump, a standby pump and a CDU, with a P&ID symbol](img/11.svg)

In Hall 1, the facility water (FWS) loop feeds a coolant distribution unit, **CDU-01**, which cools four GB300 NVL72 racks. Two pumps serve the loop: **P-101** runs (duty), **P-102** waits (standby). At 60 s the IT load steps from 40 % to 100 %. At 180 s P-101 trips. After a 15 s standby delay P-102 takes over, and in between the rack supply temperature overshoots its 45 °C limit, peaking at 53.7 °C.

The live data comes from a **building management system (BMS)**. Here it is replayed from a co-simulation of the loop. In fourteen chapters we'll follow one question: how does a BMS reading for device `fws-bms:device/2101` find its way to the pump prim, in a scene that half a dozen parties have authored? And at the end, where does the pump's other ID, its physical unit, lead: to its Digital Product Passport.

<figure markdown>
  <div style="display:flex; gap:1rem; align-items:center; justify-content:center; flex-wrap:wrap">
    <img src="img/wilo_stratos_giga.jpg" alt="A Wilo-Stratos GIGA inline pump: green cast pump housing with two flanges, silver motor and electronics module with a display and a red button" style="width:260px">
    <img src="img/render_10_t190_pumps.png" alt="The two pumps of the tutorial as boxes at t = 190 s: P-101 red (tripped), P-102 green (running)" style="width:420px">
  </div>
  <figcaption>The physical world and its counterpart. <strong>Left:</strong> a Wilo-Stratos GIGA inline pump, the predecessor of the Stratos GIGA2.0 in our loop (photo: WILO SE, <a href="https://commons.wikimedia.org/wiki/File:Wilo_giga.jpg">Wilo giga.jpg</a>, <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>, via Wikimedia Commons, resized). <strong>Right:</strong> the same two pumps in this tutorial: boxes, because the manufacturer's geometry is not public. P-101 has tripped (red), P-102 has taken over (green). All identifiers in this tutorial are synthetic.</figcaption>
</figure>

## What we build on

Everything runs on public material:

| | What | Where |
|---|---|---|
| **The code** | NVIDIA's [composable-bindings reference sample v0.3.0](https://github.com/NVIDIA-Omniverse/omniverse-labs/tree/main/samples/composable-bindings-reference-sample), adapted to the cooling loop. The edge, event bus, composition and matching modules are unchanged; a BMS adapter, fault codes, a headless USD client and an HTML dashboard are added | [perfectproducts/two-pump-bindings](https://github.com/perfectproducts/two-pump-bindings), Apache-2.0, commit `a701d93` |
| **The data** | `sim/out/results.csv`: 600 s of the loop at 0.5 s steps, from an FMU co-simulation | same repository |
| **The scene** | the repository's public minimal stand-in of the hall: the real prim paths and identifier conventions, box geometry, **synthetic IDs** | rebuilt here layer by layer, in `checkpoints/` |

!!! info "The full hall is not part of this tutorial"
    The project this example comes from composes Hall 1 from 28 layers, including the pump manufacturer's own assets. That scene is not public. We rebuild its *structure* from the public minimal stand-in: the same owners and paths, boxes instead of vendor geometry. All identifiers are **synthetic**: the `id.example-wilo.com` URLs, the serial numbers and the BMS device IDs are exercise values, not manufacturer or plant records. "Wilo-Stratos GIGA2.0-I" is used as a product name only.

## Before we start: what's new compared with the printer

| | 3D printer tutorial | Two-pump tutorial |
|---|---|---|
| Scene | written for the tutorial, one owner | an existing plant with several owners per prim |
| Identities | one binding layer per system | the IDs already arrive from planning and commissioning; we add exactly one |
| Data | simulated JSON records via the sample's JSON adapter | a BMS replay: a point list, unit conversion, alarms decided by the BMS |
| Alarms | one edge rule | edge rule **and** source-owned alarms, plus shared fault codes |
| Placements | one prim per entity | the same pump as a 3D prim **and** a P&ID symbol |
| Clients | our own small OpenUSD client | the repository's console, HTML and headless USD clients |

## Identifiers used throughout

| | P-101 (duty) | P-102 (standby) | CDU-01 |
|---|---|---|---|
| BMS device (live binding) | `fws-bms:device/2101` | `fws-bms:device/2102` | `fws-bms:device/3001` |
| Location | `AIF-01/FWS/L1/P-101` | `AIF-01/FWS/L1/P-102` | `AIF-01/WS/POD1/CDU-01` |
| Physical unit (passport key) | `…/asset/2204744/SN-A1001` | `…/asset/2204744/SN-A1002` | – |
| Product type | `…/type/2204744` | `…/type/2204744` | – |
| Stage path | `/AIF/Hall1/FWS/Loop1/P_101` | `/AIF/Hall1/FWS/Loop1/P_102` | `/AIF/Hall1/WhiteSpace/Pod1/CDU_01` |

## Who brings what

The scene, the data and the passport come from eight different parties across six project phases: the pump manufacturer, the plant planner, the P&ID drafter, the simulation engineer, commissioning with the BMS integrator, the twin integrator, facility operations and service. [Chapter 00](00-who-brings-what.md) introduces them, and every chapter opens with a box that says whose piece it is, when it arrives, and why.

![Swimlanes: who brings which layer or file in which project phase](img/workflow.svg)

## Where we're going

| Part | Chapters | We add |
|---|---|---|
| 0 · The project | [00](00-who-brings-what.md) | the roles, the phases and the hand-offs |
| 1 · The scene and its identities | [01](01-pump-type.md)–[05](05-cdu-overlay.md) | a pump type, the planned hall, a P&ID symbol, the as-built IDs, the one ID that was missing |
| 2 · The live half | [06](06-contract.md)–[10](10-values-and-colors.md) | the contract, the BMS adapter, alarm owners, fault codes, live values and colors on the prims |
| 3 · The trip, what survives, the passport | [11](11-pump-trip.md)–[14](14-outlook.md) | a live four-process run, rename and replacement tests, a Digital Product Passport from IDTA submodel templates, an outlook |
| 4 · Synthesis | [Architecture](architecture.md), [Hands-on recap](exercises.md) | the whole picture and a final exercise |

## Setup

The tutorial files live in [`examples/two_pump_bindings`](https://github.com/perfectproducts/openusd_studierstube/tree/main/examples/two_pump_bindings) (or <a href="two_pump_bindings.zip" download>download them as a zip</a>). Part 1 needs only Python and [uv](https://docs.astral.sh/uv/):

```powershell
cd examples/two_pump_bindings
uv sync                                     # usd-core 26.11
uv run scripts/validate_examples.py         # OpenUSD checks over all checkpoints
```

From Part 2 on we also need the repository. It is standard-library Python plus `usd-core`:

```powershell
git clone https://github.com/perfectproducts/two-pump-bindings.git
cd two-pump-bindings
git checkout a701d93        # the commit this tutorial was written against
```

The pages call that folder `$TP`. Our scripts find it through the `TWO_PUMP_REPO` variable:

```powershell
$env:TWO_PUMP_REPO = "C:\path\to\two-pump-bindings"     # PowerShell
# export TWO_PUMP_REPO=/path/to/two-pump-bindings       # bash
```

Run every `uv run scripts/...` command from `examples/two_pump_bindings`. Run every `python $TP/reference.py ...` command with the uv environment's Python (`uv run python $TP/reference.py ...`), because the USD client needs `usd-core`.

**Checkpoints.** `checkpoints/01` … `checkpoints/14` are cumulative: each folder holds every layer written up to that chapter. They are generated by `scripts/generate_checkpoints.py`, and the pages include them verbatim. Every output shown on a page was captured from a real run by `scripts/capture_outputs.py`.

**Diagram conventions.** In the composition diagrams, solid arrows are **sublayers**, dashed arrows are **references**, and blue outlines mark what's new in a chapter. The illustration at the top of each chapter is conceptual.

Let's start with [who brings what](00-who-brings-what.md), then [chapter 01](01-pump-type.md).
