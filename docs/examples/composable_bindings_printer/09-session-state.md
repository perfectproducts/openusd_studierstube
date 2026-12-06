---
hide:
  - toc
---

# 09 · Temporary state in a session layer

![Chapter 09 illustration](img/09.svg)

In the last chapter we built an index that finds the prim for a `(system, id)` key. Now that we know *where* a reading belongs, let's decide *how* to store it. A temperature changes every few seconds, so it needs a place on the stage that never ends up in any file.

**You start with:** `checkpoints/09/` (layers unchanged since 06). **You end with:** the same files, untouched, and a value that exists only in memory.

!!! info "A teaching extension"
    Writing measurements as `live:*` attributes is a convention of this tutorial. It is not a standardized telemetry schema, and the reference sample does not require it. The sample's Kit client keeps values in its UI and writes only display colors (chapter 14).

## Author a simulated value by hand

Every stage has a **session layer**: an anonymous, in-memory layer that is stronger than the root layer stack and is never saved by `Stage.Save()`. Let's write a value into it:

```python
from pxr import Usd, Sdf
stage = Usd.Stage.Open("checkpoints/09/twin.usda")
prim = stage.GetPrimAtPath("/World/Shopfloor/Printer_01")
with Usd.EditContext(stage, stage.GetSessionLayer()):
    prim.CreateAttribute("live:chamberTemperature", Sdf.ValueTypeNames.Float, custom=True).Set(65.0)
```

## Check the consequences

[`scripts/live_state.py session`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/live_state.py) runs exactly this and then checks what happened:

```text
--8<-- "outputs/09_session.txt"
```

**You should see** (and the run confirms):

* the value exists in **this** running stage only;
* it was authored in the anonymous session layer;
* the SHA-256 of every file used by the stage is unchanged;
* a freshly opened stage does not see it, because the session layer is gone with its stage;
* removing the property spec clears the opinion.

[`validate_examples.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_examples.py) also calls `stage.Save()` and confirms the files are still unchanged.

Let's play with it. Move the temperature and switch the session layer off and on:

<div class="twin-widget" data-widget="session"></div>

*A browser simulation of the same logic, so you can explore it before running the scripts.*

## See how it composes

The session layer sits above everything we have authored so far:

```mermaid
flowchart TB
  S["session layer (anonymous)<br/>live:chamberTemperature = 65"]:::new --> R["twin.usda"]
  R -- sublayers --> L["maintenance · erp · fleet · shopfloor"]
  classDef new stroke:#d97706,stroke-width:3px
```

## Compare with the reference sample

The sample's Kit client composes **its own anonymous sublayer under the session layer** and writes only `primvars:displayColor` there. Removing that private layer restores the asset's colors, and other session edits are untouched. We'll use the same structure for the status light in chapter 14.

## Try it yourself

```powershell
uv run scripts/live_state.py session checkpoints/09/twin.usda
```

Every file on disk stays unchanged.

## Where we are

We now have the whole OpenUSD side: identities, an index, and a place for transient state. What's missing is real data. In the next chapter, let's start [Part 2](part2.md) and bring a reading from the fleet manager into a common pipeline with an adapter.

!!! question "Discussion"
    If transient values are never saved, how would you show "the temperature at 14:32 yesterday"? (Hint: that is a question for the source system's history, not for OpenUSD. See [Architecture](architecture.md).)
