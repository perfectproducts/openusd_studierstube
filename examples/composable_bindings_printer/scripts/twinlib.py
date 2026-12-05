"""Small helpers shared by the tutorial scripts.

Nothing here knows a particular printer, prim path or source system: identities
are always read from the composed stage, and events are always decoded from the
public CloudEvents envelope that the composable-bindings reference sample emits.
"""
from datetime import datetime
from pxr import Sdf, Usd

SOURCE_PREFIX = "urn:example:source:"  # reference sample v0.3.0, service.py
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


# --------------------------------------------------------------------------
# Chapter 12: decode the reference sample's public event
# --------------------------------------------------------------------------
def _attributes(items):
    return {a["key"]: a["value"]["stringValue"] for a in items}


def decode_event(event):
    """Return (system, source_id, time, {metric: (value, unit)}, {metric: alarm}).

    Mirrors the envelope documented by the reference sample: CloudEvents
    ``source`` = urn:example:source:<system>, ``subject`` = source-issued ID,
    data = one OTLP-shaped resource whose gauges carry the values. Alarm gauges
    (``<metric>.alarm`` with attribute kind=condition) are decided by the edge;
    this client never evaluates thresholds itself.
    """
    if event.get("specversion") != "1.0":
        raise ValueError("Not a CloudEvents 1.0 envelope")
    source = event["source"]
    if not source.startswith(SOURCE_PREFIX):
        raise ValueError(f"Unexpected event source {source!r}")
    system, source_id = source[len(SOURCE_PREFIX):], event["subject"]
    (resource,) = event["data"]["resourceMetrics"]
    identity = _attributes(resource["resource"]["attributes"])
    if (identity.get("source.name"), identity.get("source.id")) != (system, source_id):
        raise ValueError("Envelope and resource identity disagree")
    values, alarms = {}, {}
    for scope in resource["scopeMetrics"]:
        for metric in scope["metrics"]:
            (point,) = metric["gauge"]["dataPoints"]
            attributes = _attributes(point.get("attributes", []))
            value = None if point.get("flags", 0) & 1 else point.get("asDouble")
            if attributes.get("kind") == "condition":
                alarms[attributes["metric"]] = None if value is None else bool(value)
            else:
                values[metric["name"]] = (value, metric["unit"])
    return system, source_id, event["time"], values, alarms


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


def gradient_color(value, spec):
    """view.json display_color with mode=gradient: linear RGB, clamped to the range."""
    colors = spec["colors"]
    if value is None:
        return tuple(colors["unknown"])
    low, high = spec["range"]
    fraction = max(0.0, min(1.0, (value - low) / (high - low)))
    return tuple(a + fraction * (b - a) for a, b in zip(colors["low"], colors["high"]))


def set_status_color(stage, path, rgb, target="StatusLight"):
    """Author displayColor on <bound prim>/StatusLight in the presentation layer."""
    light = stage.GetPrimAtPath(path).GetChild(target)
    if not light:
        return None
    with Usd.EditContext(stage, presentation_layer(stage)):
        light.GetAttribute("primvars:displayColor").Set([tuple(float(c) for c in rgb)])
    return light.GetPath()


def iso_time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))
