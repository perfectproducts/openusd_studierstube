---
hide:
  - toc
---

# 05 · The CDU's missing ID

![Chapter 05 illustration](img/05.svg)

!!! abstract "In the project: Twin integrator · phase 4, Integrate"
    Connecting live data, the integrator finds a gap: the CDU has no BMS ID. Commissioning has moved on, so the integrator fills it in an overlay of its own, and hands the finding back. This chapter's workflow section is about exactly that hand-back. See [who brings what](00-who-brings-what.md).

In the last chapter commissioning gave the pumps their BMS IDs. The CDU has a location but no BMS ID, yet the BMS reports its supply temperature. This is the situation of the dryer in the sample's `line_gateway` example: a source sends data for an entity that the scene doesn't bind yet. Let's author that one identity ourselves, without touching anyone else's layer.

**You start with:** `checkpoints/04/`. **You end with:** `checkpoints/05/` with `bms_overlay.usda` and `two_pump_bindings.usda`.

## The overlay

```usda title="checkpoints/05/bms_overlay.usda"
--8<-- "two_pump_bindings/checkpoints/05/bms_overlay.usda"
```

One `over`, one key. This file has the same content as `usd/bms_overlay.usda` in the repository: it is **the only OpenUSD identity the integration authors**. The BMS device ID itself, `fws-bms:device/3001`, is synthetic. A real project would take it from the BMS point list, never invent it in the scene pipeline.

## A root for the integration

The hall stays as it is. The integration gets its own root, which puts the overlay on top of the hall:

```usda title="checkpoints/05/two_pump_bindings.usda"
--8<-- "two_pump_bindings/checkpoints/05/two_pump_bindings.usda"
```

This is the same structure the repository uses: `usd/two_pump_bindings.usda` sublayers the overlay and the hall. `AIF_Hall1.usda` is sublayered as a whole layer stack, so all of its sublayers come along.

## See how it composes

```mermaid
flowchart TB
  B["two_pump_bindings.usda"] -- 1 --> O["bms_overlay.usda<br/>CDU_01 · bms = fws-bms:device/3001"]:::new
  B -- 2 --> H["AIF_Hall1.usda"]
  H -- 1 --> AB["as_built.usda"]
  H -- 2 --> S["schematics.usda"]
  H -- 3 --> P["as_planned.usda"]
  P -. reference .-> T["pump_type.usda"]
  classDef new stroke:#2563eb,stroke-width:3px
```

```text
--8<-- "two_pump_bindings/outputs/05_stack.txt"
```

Mute the overlay and the CDU is unbound again, with no other change:

```text
--8<-- "two_pump_bindings/outputs/05_muted.txt"
```

## The composed result

```text
--8<-- "two_pump_bindings/outputs/05_ids.txt"
```

Rendered as it is now, with no live data yet, the loop is just two pumps in the type's own color:

![P-101 and P-102 in the pump type's blue, rendered with ovrtx](img/render_05_loop.png)

*Rendered with a local ovrtx render service by `scripts/render_scenes.py`. The pumps float 0.3 m above the floor because that is where the public minimal scene places them.*

These are exactly the identities of the repository's public minimal scene, prim for prim. `validate_examples.py` compares them. The difference is that ours arrive from five owners' layers, like in the full hall.

## Is a separate layer the right pattern?

Mostly yes, but where the layer sits and how long it lives deserve a decision. Let's look at the overlay from the pipeline's point of view, not just the stage's.

### What the separate layer buys

* **Ownership stays clear.** The integration needs one identity that nobody provided, and it adds it without editing a layer it doesn't own. `as_built.usda` remains commissioning's file.
* **The change is small and visible.** One `over`, one key. It can be reviewed, diffed, muted (as above) or deleted, and nothing else moves.
* **It can't damage other keys.** `sourceIds` is a dictionary, and dictionaries compose key by key, so a layer that only authors `bms` can't remove `aif_location` or any other key.
* **It matches how projects work.** Whoever integrates live data is rarely the team that owns the plant layers, and they usually need an ID before the plant model has one.

### Strong or weak?

The repository, and this checkpoint, put the overlay **above** the hall:

```usda
subLayers = [@./bms_overlay.usda@, @./AIF_Hall1.usda@]   # overlay strong
```

Today that makes no difference. It does once commissioning catches up and authors a BMS ID for the CDU in `as_built.usda`, which is where it belongs. `scripts/overlay_order.py` simulates exactly that, with an in-memory update stacked on `as_built.usda`, and composes both orders:

```text
--8<-- "two_pump_bindings/outputs/05_overlay_order.txt"
```

* **today:** both orders give the overlay's ID. The overlay is needed.
* **later, same ID:** both orders agree. The overlay is now redundant and should go.
* **later, a different ID:** the orders disagree. With the strong overlay, **the integration's ID silently beats commissioning's**, and the live binding stays on a device ID the plant no longer uses. With the weak overlay, commissioning wins.

Because `sourceIds` composes per key, the overlay works just as well as the *weakest* layer:

```usda
subLayers = [@./AIF_Hall1.usda@, @./bms_overlay.usda@]   # overlay weak: only fills gaps
```

A weak overlay contributes only while nobody else has authored the key. That is the right default for a layer whose job is to *fill a gap*. Make it strong only when it has to *correct* an existing value, and then as a deliberate, reviewed decision, because from then on it overrides the plant's owners. The tutorial's checkpoint keeps the repository's strong order so the two stay identical; the recommendation stands anyway.

### A layer with an expiry date

Treat the overlay as a **request** to the owner of the information, not as its permanent home:

1. **Source the ID, don't invent it.** The value must come from the BMS point list, the same list the adapter uses in chapter 07. Here `fws-bms:device/3001` is synthetic, which is fine for a tutorial and never fine for a plant.
2. **Report it upstream.** Ask commissioning to add the ID to `as_built.usda`.
3. **Check it in the pipeline.** On every new delivery of the hall, compose the hall *without* the overlay and compare. That is the audit column above: *overlay needed*, *REDUNDANT* or *CONFLICT*. A conflict should fail the build, not be decided silently by layer order.
4. **Delete the overlay** when the hall provides the key. Until then, the overlay documents a gap in the plant model.

### Two more things to keep in mind

* **The overlay is path-keyed.** It says `over ".../CDU_01"`. If the planner renames the CDU in `as_planned.usda`, the overlay's `over` no longer matches anything, and the CDU silently loses its binding. Chapter 12 shows the same trap for `as_built.usda`. A renamed hall delivery is another reason for the check in step 3.
* **There are now two roots.** `AIF_Hall1.usda` is the plant's view; `two_pump_bindings.usda` is the integration's view, and only it binds the CDU. Consumers of live data must open the integration's root. Anyone opening the hall alone sees an unbound CDU, which is correct for the hall, but worth writing down.

| Pipeline question | Answer in this example |
|---|---|
| Who owns the overlay? | the integration |
| Where does its value come from? | the BMS point list (synthetic here) |
| Where in the stack? | weakest, unless it deliberately corrects a value |
| When is it obsolete? | when the hall provides the same key (audit: REDUNDANT) |
| What must stop a delivery? | the hall and the overlay disagree (audit: CONFLICT), or the overlay's prim path no longer exists |

## Try it yourself

```powershell
uv run scripts/inspect_scene.py checkpoints/05/two_pump_bindings.usda --ids
uv run scripts/inspect_scene.py checkpoints/05/two_pump_bindings.usda --stack /AIF/Hall1/WhiteSpace/Pod1/CDU_01 --mute bms_overlay.usda
uv run scripts/overlay_order.py checkpoints/05
```

<a href="../files/checkpoints/05/bms_overlay.usda" download>bms_overlay.usda</a> · <a href="../files/checkpoints/05/two_pump_bindings.usda" download>two_pump_bindings.usda</a>

## Where we are

Three entities carry BMS IDs: two pumps (one of them in two placements) and the CDU. That completes Part 1: from here on, no layer changes until chapter 12. In Part 2 let's tell the edge service which readings it may accept.

!!! question "Discussion"
    The overlay could have gone into `as_built.usda` directly. Who would have to approve that change in your organization, and how long would the live integration have to wait for it? Is a weak overlay plus an audit a fair compromise?
