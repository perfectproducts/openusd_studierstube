---
hide:
  - toc
---

# 08 · Resolve identities generically

![Chapter 08 illustration](img/08.svg)

In the last chapter we inspected where each opinion comes from and saw how muting a layer takes a system's IDs away. Now let's put those composed IDs to work. Suppose a message says "`print_farm` reports for `PRN-01`". Which prim is that, without a lookup table that someone has to maintain?

**You start with:** `checkpoints/08/` (layers unchanged since 06). **You end with:** the same layers, plus an index built at runtime. There is no live transport yet, so the event key is a mock.

## Build the index from composition

Let's start with the smallest version that works:

```python title="scripts/ch08_index.py"
--8<-- "scripts/ch08_index.py"
```

```text
--8<-- "outputs/08_index.txt"
```

**You should see** `[Sdf.Path('/World/Shopfloor/Printer_01')]`. An unknown key is *unmatched*; the code never guesses from a similar ID or a prim name.

## Switch to the checked version

From here on, every script uses a more careful version, `twinlib.build_index`:

```python title="scripts/twinlib.py (excerpt)"
--8<-- "scripts/twinlib.py:build_index"
```

It follows a few design rules:

* **Several prims per key.** One physical entity may be placed several times (an overview and a detail scene, for example), so the index maps a key to a *list* of paths.
* **No hard-coded mapping.** The source-to-prim relation comes only from composed `assetInfo`. Mute a binding layer and the key disappears from the index.
* **Malformed entries are reported**, not repaired (for example `sourceIds.print_farm` authored as a string instead of a dictionary).
* **Rebuild after relevant stage changes**: muting, variant switches, new layers. Chapter 12 does this when a binding disappears.
* **Instance proxies.** `Stage.Traverse()` does not visit prims inside instances. Bind on the assembly prim, as here, not on instanced geometry. (The SimReady printer's meshes *are* instanced.)

[`validate_examples.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_examples.py) additionally checks multiple matches (a second prim given the same key in the session layer) and reports a malformed entry.

## See how it composes

The index sits between an incoming key and the stage. It is built from everything the stage composes:

```mermaid
flowchart LR
  K(["event key<br/>(print_farm, PRN-01)"]):::new --> I["index built from<br/>composed assetInfo"]:::new
  I --> P["/World/Shopfloor/Printer_01"]
  S["twin.usda + all sublayers<br/>and references"] --> I
  classDef new stroke:#2563eb,stroke-width:3px
```

## Try it yourself

```powershell
uv run scripts/ch08_index.py checkpoints/08/twin.usda
uv run scripts/inspect_bindings.py checkpoints/08/twin.usda --resolve maintenance M-0815
```

Note that we didn't touch a single layer: the index is runtime data, never authored.

## Where we are

Now that we can turn a `(system, id)` key into prim paths, we have somewhere to put incoming values. In the next chapter, let's find a place on the stage where a changing temperature can live without ending up in any file.

!!! question "Discussion"
    The key is `(system, id)`, not just `id`. Find two plausible systems in your company that could issue the same ID text for different things.
