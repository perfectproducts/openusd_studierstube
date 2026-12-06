"""Small helpers shared by the tutorial scripts.

Nothing here knows a particular printer, prim path or source system: identities
are always read from the composed stage, and events are always decoded from the
public CloudEvents envelope that the composable-bindings reference sample emits.
"""
from pxr import Sdf, Usd

# Decoding public events needs no OpenUSD; it lives in eventlib, which the
# dashboard and the historian share. Re-exported here for the OpenUSD client.
from eventlib import SOURCE_PREFIX, decode_event, event_attributes, gradient_color, iso_time  # noqa: F401

LIVE_NAMESPACE = "live:"              # teaching convention of this tutorial
ENVIRONMENT = "Environment"           # teaching convention: the room, brought in as a payload


# --------------------------------------------------------------------------
# Chapter 03: open a stage without its environment
# --------------------------------------------------------------------------
# --8<-- [start:open_stage]
def open_stage(path):
    """Open a stage with every payload loaded except the environment's.

    Identities, bindings and live state never live in the room, so the tools
    of this tutorial don't load it. Other payloads (the SimReady printer keeps
    its geometry in one) are loaded as usual.
    """
    layer = path if isinstance(path, Sdf.Layer) else Sdf.Layer.FindOrOpen(str(path))
    stage = Usd.Stage.Open(layer, Usd.Stage.LoadNone)
    rules = Usd.StageLoadRules.LoadAll()
    for prim in stage.TraverseAll():  # Traverse() would skip the (still unloaded) payload prims
        if prim.GetName() == ENVIRONMENT and prim.HasAuthoredPayloads():
            rules.AddRule(prim.GetPath(), Usd.StageLoadRules.NoneRule)
    stage.SetLoadRules(rules)
    return stage
# --8<-- [end:open_stage]


# --------------------------------------------------------------------------
# Chapter 08: resolve (source system, source ID) -> prims, from composition
# --------------------------------------------------------------------------
# --8<-- [start:build_index]
def build_index(stage):
    """Return ({(system, id): [prim paths]}, [problems]).

    Several prims may share one key (several placements of one entity). Entries
    that are not a dictionary with a nonempty string ``id`` are reported, not
    guessed. Usd.Stage.Traverse() does not visit instance proxies; bindings
    are expected on assembly prims, not inside instanced geometry.
    """
    index, problems = {}, []
    for prim in stage.Traverse():
        source_ids = prim.GetAssetInfoByKey("sourceIds")
        if source_ids is None:
            continue
        if not isinstance(source_ids, dict):
            problems.append(f"{prim.GetPath()}: sourceIds is not a dictionary")
            continue
        for system, entry in sorted(source_ids.items()):
            source_id = entry.get("id") if isinstance(entry, dict) else None
            if not isinstance(source_id, str) or not source_id:
                problems.append(f"{prim.GetPath()}: sourceIds.{system} has no string id")
                continue
            # setdefault returns the list stored under the key, creating an empty one
            # for a key seen for the first time; append adds this prim's path to it
            index.setdefault((system, source_id), []).append(prim.GetPath())
    return index, problems
# --8<-- [end:build_index]


def resolve(index, system, source_id):
    """Exact lookup. An unknown key returns [] - never a best guess."""
    return list(index.get((system, source_id), []))


def layer_by_name(stage, name):
    """Find a used layer by file name and return its *resolved identifier*."""
    identifiers = [layer.identifier for layer in stage.GetUsedLayers()] + list(stage.GetMutedLayers())
    for identifier in identifiers:  # muted layers are no longer "used", so search both
        if identifier.replace("\\", "/").split("/")[-1] == name:
            return identifier
    raise KeyError(f"No layer named {name} in this stage")


def attribute_name(metric):
    """printer.chamberTemperature -> live:chamberTemperature (tutorial convention)."""
    return LIVE_NAMESPACE + metric.split(".", 1)[-1]


# --------------------------------------------------------------------------
# Chapters 09, 12, 14: transient state in the session layer
# --------------------------------------------------------------------------
def set_live_value(stage, path, metric, value):
    """Author a transient float on the bound prim, in the session layer only."""
    prim = stage.GetPrimAtPath(path)
    with Usd.EditContext(stage, stage.GetSessionLayer()):
        attr = prim.CreateAttribute(attribute_name(metric), Sdf.ValueTypeNames.Float, custom=True)
        if value is None:
            attr.Block()  # missing reading: explicit "no value", not the previous one
        else:
            attr.Set(float(value))


def set_live_text(stage, path, metric, name, text):
    """Author a transient string next to a live value, e.g. live:filamentRemaining:material."""
    prim = stage.GetPrimAtPath(path)
    with Usd.EditContext(stage, stage.GetSessionLayer()):
        prim.CreateAttribute(f"{attribute_name(metric)}:{name}", Sdf.ValueTypeNames.String, custom=True).Set(text)


def clear_live_values(stage, path):
    """Remove every session-layer live opinion from one prim."""
    session = stage.GetSessionLayer()
    spec = session.GetPrimAtPath(path)
    if spec is None:
        return []
    removed = [name for name in list(spec.properties.keys()) if name.startswith(LIVE_NAMESPACE)]
    for name in removed:
        spec.RemoveProperty(spec.properties[name])
    return removed


def presentation_layer(stage):
    """Private anonymous sublayer *under* the session layer, like the sample's SceneColors."""
    session = stage.GetSessionLayer()
    for identifier in session.subLayerPaths:
        layer = Sdf.Layer.Find(identifier)
        if layer is not None and layer.anonymous and "presentation" in identifier:
            return layer
    layer = Sdf.Layer.CreateAnonymous("presentation")
    session.subLayerPaths.append(layer.identifier)
    return layer


def set_status_color(stage, path, rgb, target="StatusLight"):
    """Author displayColor on <bound prim>/StatusLight in the presentation layer."""
    light = stage.GetPrimAtPath(path).GetChild(target)
    if not light:
        return None
    with Usd.EditContext(stage, presentation_layer(stage)):
        light.GetAttribute("primvars:displayColor").Set([tuple(float(c) for c in rgb)])
    return light.GetPath()
