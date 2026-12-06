"""Read and decode the edge's public events. No OpenUSD in here.

Every consumer of the tutorial uses this module: the OpenUSD client
(live_state.py, through twinlib), the dashboard and the historian. It knows the
public event format and nothing else: no stage, no prim path, no threshold.

Events come either from a JSON Lines file written by scripts/offline_edge.py,
or live from a running reference-sample service (GET /events, server-sent events).
"""
import json
import urllib.request
from datetime import datetime
from pathlib import Path

SOURCE_PREFIX = "urn:example:source:"  # reference sample v0.3.0, service.py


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
    no consumer ever evaluates thresholds itself.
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


def event_attributes(event):
    """Return {metric: {name: text}}: the text attributes declared on each measurement.

    A tutorial extension of the sample v0.3.0 event format: text travels as OTLP data
    point attributes next to the number (for example material="PLA"). The format's own
    attributes (quality, and the provenance of alarm gauges) are left out.
    """
    texts = {}
    (resource,) = event["data"]["resourceMetrics"]
    for scope in resource["scopeMetrics"]:
        for metric in scope["metrics"]:
            (point,) = metric["gauge"]["dataPoints"]
            attributes = _attributes(point.get("attributes", []))
            if attributes.get("kind") != "condition":
                texts[metric["name"]] = {k: v for k, v in attributes.items() if k != "quality"}
    return texts


def gradient_color(value, spec):
    """view.json display_color with mode=gradient: linear RGB, clamped to the range."""
    colors = spec["colors"]
    if value is None:
        return tuple(colors["unknown"])
    low, high = spec["range"]
    fraction = max(0.0, min(1.0, (value - low) / (high - low)))
    return tuple(a + fraction * (b - a) for a, b in zip(colors["low"], colors["high"]))


def status_color(spec, value, alarm):
    """The status colour view.json assigns: a gradient over the value, or one colour per alarm state."""
    if spec.get("mode", "state") == "gradient":
        return gradient_color(value, spec)
    state = "unknown" if alarm is None else ("alarm" if alarm else "normal")
    return tuple(spec["colors"][state])


def iso_time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


# --------------------------------------------------------------------------
# Where events come from: a file, or the live stream
# --------------------------------------------------------------------------
def file_events(*paths):
    """Yield the public events of JSON Lines files (SSE packets and tutorial directives are skipped)."""
    for path in paths:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            if "specversion" in item:
                yield item
            elif item.get("kind") == "event":
                yield item["event"]
            elif item.get("kind") == "snapshot":
                yield from item["events"]


def stream_packets(state):
    """Yield the packets of a running reference-sample service: snapshots and single events.

    ``state`` is the service's --state directory; its client.json holds the URL and token.
    A heartbeat (about four per second) yields None, so a caller can stop on time.
    """
    credentials = json.loads((Path(state) / "client.json").read_text(encoding="utf-8"))
    request = urllib.request.Request(credentials["url"] + "/events",
                                     headers={"Authorization": "Bearer " + credentials["token"]})
    with urllib.request.urlopen(request, timeout=10) as stream:
        while True:
            line = stream.readline()
            if not line:
                return
            if line.startswith(b"data: "):
                yield json.loads(line[6:])
            elif line.startswith(b":"):
                yield None  # heartbeat
