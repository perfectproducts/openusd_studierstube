# 05 · The CDU's missing ID

![Chapter 05 illustration](img/05.svg)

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

These are exactly the identities of the repository's public minimal scene, prim for prim. `validate_examples.py` compares them. The difference is that ours arrive from five owners' layers, like in the full hall.

## Try it yourself

```powershell
uv run scripts/inspect_scene.py checkpoints/05/two_pump_bindings.usda --ids
uv run scripts/inspect_scene.py checkpoints/05/two_pump_bindings.usda --stack /AIF/Hall1/WhiteSpace/Pod1/CDU_01 --mute bms_overlay.usda
```

<a href="../files/checkpoints/05/bms_overlay.usda" download>bms_overlay.usda</a> · <a href="../files/checkpoints/05/two_pump_bindings.usda" download>two_pump_bindings.usda</a>

## Where we are

Three entities carry BMS IDs: two pumps (one of them in two placements) and the CDU. That completes Part 1: from here on, no layer changes until chapter 12. In Part 2 let's tell the edge service which readings it may accept.

!!! question "Discussion"
    The overlay could have gone into `as_built.usda`. What does keeping it in a separate layer buy the integrator, and what does it cost the commissioning team?
