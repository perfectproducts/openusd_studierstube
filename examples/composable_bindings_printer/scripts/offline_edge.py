"""OFFLINE STAND-IN for the reference sample's adapter + edge - not the sample itself.

Use it to follow the OpenUSD side of chapters 12-17 without running the
composable-bindings service. It maps native JSON Lines records with an
``adapter.json`` (same fields as the sample's ``reference.py adapt``), checks
them against the composed contract (events.json + rules.json of a base and its
additions) and prints public events in the envelope the sample v0.3.0 emits
(CloudEvents 1.0 + OTLP-shaped gauges, schema urn:example:composable:metrics:2).

It performs only the checks needed for the exercises. The authoritative
validation, enrichment, deduplication and delivery are the sample's; with the
service running, use ``reference.py adapt`` and ``scripts/live_state.py listen``.

    uv run scripts/offline_edge.py --contract contracts/base_13 \
        --mapping contracts/adapters/print_farm.json --input contracts/readings/ch13_print_farm.jsonl
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

SCHEMA = "urn:example:composable:metrics:2"


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_contract(base, additions):
    assets, events, rules = [], [], {}
    for directory in [base, *additions]:
        definitions = read(Path(directory) / "events.json")
        assets += definitions.get("assets", [])
        events += definitions["events"]
        rules.update({r["metric"]: r["threshold"] for r in read(Path(directory) / "rules.json")["rules"]})
    return {(a["source"], a["id"]) for a in assets}, {e["type"]: e for e in events}, rules


def field(record, path, optional=False):
    value = record
    for key in path.split("."):
        if not isinstance(value, dict) or key not in value:
            if optional:
                return None
            raise ValueError("Missing source field: " + path)
        value = value[key]
    return value


def adapt(record, mapping):
    raw = {"source": mapping["source"], "source_id": field(record, mapping["id_field"]),
            "event_id": field(record, mapping["event_id_field"]),
            "time": field(record, mapping["time_field"]), "event_type": mapping["event_type"],
            "values": {n: field(record, p, True) for n, p in mapping["values"].items()},
            "alarms": {n: field(record, p, True) for n, p in mapping["alarms"].items()}}
    if "attributes" in mapping:  # tutorial extension of the sample: text fields, verbatim
        raw["attributes"] = {n: {k: field(record, p, True) for k, p in fields.items()}
                             for n, fields in mapping["attributes"].items()}
    return raw


def attrs(**values):
    return [{"key": k, "value": {"stringValue": str(v)}} for k, v in values.items()]


def transform(raw, assets, events, rules):
    spec = events.get(raw["event_type"])
    if spec is None:
        raise ValueError(f"Undeclared event type {raw['event_type']}")
    if (raw["source"], raw["source_id"]) not in assets or raw["source_id"] not in spec["assets"]:
        raise ValueError(f"Event type is not applicable to {raw['source']}/{raw['source_id']}")
    if set(raw["values"]) - {m["name"] for m in spec["metrics"]}:
        raise ValueError("Unknown source metric")
    texts = raw.get("attributes", {})
    declared = {m["name"]: set(m.get("attributes", ())) for m in spec["metrics"]}
    if any(n not in declared or set(given) - declared[n] for n, given in texts.items()):
        raise ValueError("Undeclared attribute")
    if any(t is not None and (not isinstance(t, str) or not 1 <= len(t) <= 256) for g in texts.values() for t in g.values()):
        raise ValueError("Attribute values must be short strings")
    observed = datetime.fromisoformat(raw["time"].replace("Z", "+00:00")).timestamp()
    nanos = str(round(observed * 1e9))
    metrics = []
    for m in spec["metrics"]:
        value = raw["values"].get(m["name"])
        given = {k: v for k, v in texts.get(m["name"], {}).items() if v is not None}
        point = {"timeUnixNano": nanos, "attributes": attrs(quality="missing" if value is None else "good", **given)}
        point.update({"flags": 1} if value is None else {"asDouble": float(value)})
        metrics.append({"name": m["name"], "unit": m["unit"], "gauge": {"dataPoints": [point]}})
        if m["name"] in rules or m.get("alarm") == "source":
            if m.get("alarm") == "source":
                decision = raw["alarms"].get(m["name"])
                provenance = attrs(kind="condition", metric=m["name"], rule="source", owner=raw["source"])
            else:
                limit = rules[m["name"]]
                decision = None if value is None else value > limit  # strictly above
                provenance = attrs(kind="condition", metric=m["name"], rule="above", threshold=limit)
            alarm = {"timeUnixNano": nanos, "attributes": provenance}
            alarm.update({"flags": 1} if decision is None else {"asDouble": float(decision)})
            metrics.append({"name": m["name"] + ".alarm", "unit": "1", "gauge": {"dataPoints": [alarm]}})
    return {"specversion": "1.0", "id": raw["event_id"], "source": "urn:example:source:" + raw["source"],
            "subject": raw["source_id"], "type": spec["type"], "time": raw["time"],
            "dataschema": SCHEMA, "datacontenttype": "application/json",
            "data": {"resourceMetrics": [{
                "resource": {"attributes": attrs(**{"source.name": raw["source"], "source.id": raw["source_id"]})},
                "scopeMetrics": [{"scope": {"name": "offline-edge"}, "metrics": metrics}]}]}}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--contract", required=True, help="base contract directory")
    p.add_argument("--add", action="append", default=[], help="additional fragment directory (repeatable)")
    p.add_argument("--mapping", required=True)
    p.add_argument("--input", required=True, action="append", help="native JSON Lines file (repeatable)")
    p.add_argument("--output", help="write events to this file (UTF-8) instead of stdout")
    p.add_argument("--ingest-only", action="store_true",
                   help="print the adapter's ingestion request instead of the public event")
    a = p.parse_args()
    assets, events, rules = load_contract(a.contract, a.add)
    mapping = read(a.mapping)
    status = 0
    lines = [line for path in a.input for line in Path(path).read_text(encoding="utf-8").splitlines()]
    if a.output:
        Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    output = open(a.output, "w", encoding="utf-8", newline="\n") if a.output else sys.stdout
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            raw = adapt(json.loads(line), mapping)
            print(json.dumps(raw if a.ingest_only else transform(raw, assets, events, rules)), file=output)
        except (ValueError, KeyError) as error:
            print(f"record {number} rejected: {error}", file=sys.stderr)
            status = 1
    if a.output:
        output.close()
    return status


if __name__ == "__main__":
    sys.exit(main())
