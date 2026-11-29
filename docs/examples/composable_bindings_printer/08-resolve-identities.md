# 08 · Resolve identities generically

![Chapter 08 illustration](img/08.svg)

**Question.** A message says "`print_farm` reports for `PRN-01`". Which prim is that, without a lookup table someone has to maintain?

**Start / result:** `checkpoints/08/` (layers unchanged since 06). No live transport yet: the event key is a mock.

## Build the index from composition

The smallest version:

```python title="scripts/ch08_index.py"
--8<-- "scripts/ch08_index.py"
```

```text
--8<-- "outputs/08_index.txt"
```

**Expected:** `[Sdf.Path('/World/Factory/Printer_01')]`. An unknown key is *unmatched*; the code never guesses from a similar ID or a prim name.

The checked version, `twinlib.build_index`, is used by every later script:

```python title="scripts/twinlib.py (excerpt)"
--8<-- "scripts/twinlib.py:17:39"
```

Design rules:

* **Several prims per key.** One physical entity may be placed several times (an overview and a detail scene, for example), so the index maps a key to a *list* of paths.
* **No hard-coded mapping.** The source-to-prim relation comes only from composed `assetInfo`. Mute a binding layer and the key disappears from the index.
* **Malformed entries are reported**, not repaired (for example `sourceIds.print_farm` authored as a string instead of a dictionary).
* **Rebuild after relevant stage changes**: muting, variant switches, new layers. Chapter 12 does this when a binding disappears.
* **Instance proxies.** `Stage.Traverse()` does not visit prims inside instances. Bind on the assembly prim, as here, not on instanced geometry. (The SimReady printer's meshes *are* instanced.)

`validate_examples.py` additionally checks multiple matches (a second prim given the same key in the session layer) and reports a malformed entry.

## Composition

```mermaid
flowchart LR
  K(["event key<br/>(print_farm, PRN-01)"]):::new --> I["index built from<br/>composed assetInfo"]:::new
  I --> P["/World/Factory/Printer_01"]
  S["twin.usda + all sublayers<br/>and references"] --> I
  classDef new stroke:#2563eb,stroke-width:3px
```

## Try it

```powershell
uv run scripts/ch08_index.py checkpoints/08/twin.usda
uv run scripts/inspect_bindings.py checkpoints/08/twin.usda --resolve maintenance M-0815
```

**Unchanged:** all layers. The index is runtime data, never authored.

!!! question "Discussion"
    The key is `(system, id)`, not just `id`. Find two plausible systems in your company that could issue the same ID text for different things.
