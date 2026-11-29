# 09 · Temporary state in a session layer

![Chapter 09 illustration](img/09.svg)

**Question.** A temperature changes every few seconds. Where can it live on the stage without ending up in any file?

**Start / result:** `checkpoints/09/` (layers unchanged since 06).

!!! info "A teaching extension"
    Writing measurements as `live:*` attributes is a convention of this tutorial. It is not a standardized telemetry schema, and the reference sample does not require it. The sample's Kit client keeps values in its UI and writes only display colors (chapter 14).

## Author a simulated value by hand

Every stage has a **session layer**: an anonymous, in-memory layer that is stronger than the root layer stack and is never saved by `Stage.Save()`.

```python
from pxr import Usd, Sdf
stage = Usd.Stage.Open("checkpoints/09/twin.usda")
prim = stage.GetPrimAtPath("/World/Factory/Printer_01")
with Usd.EditContext(stage, stage.GetSessionLayer()):
    prim.CreateAttribute("live:chamberTemperature", Sdf.ValueTypeNames.Float, custom=True).Set(65.0)
```

`scripts/live_state.py session` runs this and then checks the consequences:

```text
--8<-- "outputs/09_session.txt"
```

**Expected (and observed):**

* the value exists in **this** running stage only;
* it was authored in the anonymous session layer;
* the SHA-256 of every file used by the stage is unchanged;
* a freshly opened stage does not see it, because the session layer is gone with its stage;
* removing the property spec clears the opinion.

`validate_examples.py` also calls `stage.Save()` and confirms the files are still unchanged.

## Composition

```mermaid
flowchart TB
  S["session layer (anonymous)<br/>live:chamberTemperature = 65"]:::new --> R["twin.usda"]
  R -- sublayers --> L["maintenance · erp · fleet · factory"]
  classDef new stroke:#d97706,stroke-width:3px
```

## How the reference sample does it

The sample's Kit client composes **its own anonymous sublayer under the session layer** and writes only `primvars:displayColor` there. Removing that private layer restores the asset's colors, and other session edits are untouched. Chapter 14 uses the same structure for the status light.

## Try it

```powershell
uv run scripts/live_state.py session checkpoints/09/twin.usda
```

**Unchanged:** every file on disk.

!!! question "Discussion"
    If transient values are never saved, how would you show "the temperature at 14:32 yesterday"? (Hint: that is a question for the source system's history, not for OpenUSD. See [Architecture](architecture.md).)
