"""The source adapters, live: webhook in, ingestion request out.

It receives the native records of the fleet manager and the ERP on a webhook
(one topic per record kind), maps them with the
reference sample's own adapter code (``json_source.adapt`` and ``submit``, unchanged)
and the mapping files in contracts/adapters/, and posts them to the edge service's
/ingest. Unlike ``reference.py adapt``, it keeps running when the edge rejects a
record, because a live source keeps sending.

The edge answers a rejection with a bare HTTP 400. To make the flow visible, this
adapter reports every record to the edge monitor: the native record, the ingestion
request and the edge's answer. For a rejection it adds its OWN explanation, worked
out from the producer contract that the edge publishes on /producer-config. That
explanation is the adapter's reading of the contract, not a message from the edge.

    uv run scripts/live_adapter.py --state .runtime/printer
    uv run scripts/live_adapter.py --dry-run      # chapter 10: map only, send nothing
"""
import argparse
import json
import sys
import threading
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import weblib

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "reference_sample" / "source"))
from composable_bindings.reference.json_source import adapt, submit, validate_mapping  # noqa: E402
from composable_bindings.reference.transport import request  # noqa: E402

TOPICS = {"chamber": "contracts/adapters/print_farm.json",              # fleet manager
          "extruder": "contracts/adapters/print_farm_extruder.json",    # fleet manager, chapter 15
          "erp": "contracts/adapters/erp.json"}                         # ERP, chapter 16


def explain(credentials, raw):
    """The adapter's own reading of why the edge may have refused this request."""
    try:
        with request(credentials, "/producer-config") as response:
            definitions = json.load(response)["definitions"]
    except (OSError, ValueError, KeyError):
        return "the edge gives no reason"
    events = {e["type"]: e for e in definitions["events"]}
    spec = events.get(raw["event_type"])
    if spec is None:
        return f"the contract declares no event type {raw['event_type']}"
    assets = {(a["source"], a["id"]) for a in definitions["assets"]}
    if (raw["source"], raw["source_id"]) not in assets:
        return f"{raw['source']}/{raw['source_id']} is not in the contract"
    if raw["source_id"] not in spec["assets"]:
        return f"{raw['source_id']} may not send {raw['event_type']}"
    unknown = set(raw["values"]) - {m["name"] for m in spec["metrics"]}
    if unknown:
        return "undeclared metric " + ", ".join(sorted(unknown))
    return "the edge gives no reason (time, value or attribute check)"


class Adapter:
    def __init__(self, state, monitor, dry_run):
        self.producer = Path(state) / "producer.json"
        self.monitor = monitor.rstrip("/") if monitor else None
        self.dry_run = dry_run
        self.mappings = {topic: validate_mapping(json.loads((HERE / path).read_text(encoding="utf-8")))
                         for topic, path in TOPICS.items()}

    def report(self, entry):
        if not self.monitor:
            return

        def post():
            try:
                urlopen(Request(self.monitor + "/api/report", data=json.dumps(entry).encode(),
                                headers={"Content-Type": "application/json"}), timeout=2).close()
            except OSError:
                pass
        threading.Thread(target=post, daemon=True).start()

    def handle(self, topic, record):
        entry = {"topic": topic, "mapping": TOPICS.get(topic), "native": record}
        mapping = self.mappings.get(topic)
        if mapping is None:
            entry.update(stage="adapter", outcome="rejected", reason=f"no mapping for topic {topic}")
            self.report(entry)
            return 404, {"edge": entry["reason"]}
        try:
            raw = adapt(record, mapping)
        except (ValueError, TypeError) as error:
            entry.update(stage="adapter", outcome="rejected", reason=str(error))
            self.report(entry)
            return 422, {"edge": "not mapped: " + str(error)}
        entry["request"] = raw
        if self.dry_run:
            entry.update(stage="adapter", outcome="mapped", reason="dry run: not sent to the edge")
        else:
            try:
                credentials = json.loads(self.producer.read_text(encoding="utf-8"))
                result = submit(credentials, raw)
                entry.update(stage="edge", outcome="accepted" if result.get("accepted") else "duplicate",
                             status=202)
            except FileNotFoundError:
                entry.update(stage="edge", outcome="unreachable", reason=f"no {self.producer}: is the service running?")
            except HTTPError as error:
                entry.update(stage="edge", outcome="rejected", status=error.code,
                             reason=explain(credentials, raw) if error.code == 400 else f"HTTP {error.code}")
            except (URLError, OSError, ValueError) as error:
                entry.update(stage="edge", outcome="unreachable", reason=str(getattr(error, "reason", error)))
        self.report(entry)
        return 202, {"edge": entry["outcome"] + (": " + entry["reason"] if entry.get("reason") else "")}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", type=int, default=8711)
    p.add_argument("--state", default=str(HERE / ".runtime" / "printer"), help="the service's --state directory")
    p.add_argument("--monitor", default="http://127.0.0.1:8720", help="edge monitor to report to ('' for none)")
    p.add_argument("--dry-run", action="store_true", help="map records but do not send them to the edge")
    a = p.parse_args()
    adapter = Adapter(a.state, a.monitor, a.dry_run)

    def records(h, body):
        return adapter.handle(h.path.rsplit("/", 1)[-1], body)

    class H(weblib.Handler):
        routes = {("POST", "/records/"): records}
    mode = "dry run, nothing is sent" if a.dry_run else f"posting to the edge of {a.state}"
    print(f"live adapter: webhook /records/<topic> ({', '.join(TOPICS)}); {mode}", flush=True)
    weblib.serve(a.port, H, "live adapter")


if __name__ == "__main__":
    main()
