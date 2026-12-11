"""A minimal historian: one more consumer of the edge's public events.

It stores every reading it receives, with the alarm decision that came with it,
in a SQLite file, and answers questions about the past. It knows nothing about
OpenUSD: no stage, no prim path. A reading is filed under its binding key
(source system, source ID), exactly as the event carries it.

    # record events: from files written by offline_edge.py ...
    uv run scripts/historian.py record out/shift_events.jsonl
    # ... or live, from a running reference-sample service
    uv run scripts/historian.py listen --state .runtime/printer --duration 60

    # what was the chamber temperature of PRN-01 at 14:32?
    uv run scripts/historian.py at print_farm PRN-01 printer.chamberTemperature 2026-11-26T14:32:00Z
    # every reading of an afternoon, and when the alarm was on
    uv run scripts/historian.py range print_farm PRN-01 printer.chamberTemperature 2026-11-26T13:30:00Z 2026-11-26T15:30:00Z

    # play the record back as public events, e.g. into the OpenUSD client
    uv run scripts/historian.py replay --until 2026-11-26T14:30:00Z --output out/replay_1430.jsonl

Recording is idempotent: an event that arrives twice (a replay, a reconnect) is
stored once, because its occurrence ID is part of the key. This is a teaching
historian, not a time-series database.
"""
import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eventlib  # noqa: E402  (no OpenUSD in here)

DEFAULT_DB = Path(__file__).resolve().parent.parent / "out" / "historian.sqlite"

# --8<-- [start:schema]
SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (
    system    TEXT NOT NULL,   -- the issuing system, e.g. print_farm
    source_id TEXT NOT NULL,   -- that system's own ID, e.g. PRN-01
    metric    TEXT NOT NULL,   -- e.g. printer.chamberTemperature
    time      TEXT NOT NULL,   -- observation time, ISO 8601 UTC
    value     REAL,            -- NULL: the source reported no value
    unit      TEXT,
    alarm     INTEGER,         -- the edge's decision: 1, 0, or NULL (no rule for this metric)
    event_id  TEXT NOT NULL,   -- the occurrence ID, unique within the source
    attributes TEXT,           -- the reading's text attributes as JSON, e.g. {"material": "PLA"}
    PRIMARY KEY (system, event_id, metric)
);
CREATE INDEX IF NOT EXISTS by_key_and_time ON readings (system, source_id, metric, time);
"""
# --8<-- [end:schema]


def connect(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    columns = [row[1] for row in db.execute("PRAGMA table_info(readings)")]
    if "attributes" not in columns:  # a file written before readings carried text attributes
        db.execute("ALTER TABLE readings ADD COLUMN attributes TEXT")
    return db


def store(db, event):
    """File one public event's readings under its binding key. Returns the number of new rows."""
    system, source_id, observed, values, alarms = eventlib.decode_event(event)
    texts = eventlib.event_attributes(event)
    new = 0
    for metric, (value, unit) in values.items():
        alarm = alarms.get(metric)
        cursor = db.execute("INSERT OR IGNORE INTO readings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                            (system, source_id, metric, utc(observed), value, unit,
                             None if alarm is None else int(alarm), event["id"],
                             json.dumps(texts[metric]) if texts.get(metric) else None))
        new += cursor.rowcount
    return new


# --8<-- [start:rebuild]
REPLAY_TYPE = "org.example.historian.replay.v1"


def rebuild_events(db, until=None):
    """The recorded readings as public events again, one per occurrence ID, in time order.

    A rebuilt event carries what the historian kept: the binding key, the values with
    their units and text attributes, and the edge's alarm decisions. It is not the
    original envelope: its type says it comes from the historian, and the alarm gauges
    lack the rule details. Consumers don't need them; they never evaluate rules.
    """
    rows = db.execute("""SELECT system, source_id, metric, time, value, unit, alarm, event_id, attributes
                         FROM readings WHERE time <= ? ORDER BY time, rowid""", (until or "9999",)).fetchall()
    events = {}
    for system, source_id, metric, observed, value, unit, alarm, event_id, texts in rows:
        event = events.setdefault((system, event_id), {
            "specversion": "1.0", "id": event_id, "source": eventlib.SOURCE_PREFIX + system, "subject": source_id,
            "type": REPLAY_TYPE, "time": observed, "datacontenttype": "application/json",
            "data": {"resourceMetrics": [{"resource": {"attributes": [_text("source.name", system), _text("source.id", source_id)]},
                                          "scopeMetrics": [{"scope": {"name": "historian-replay"}, "metrics": []}]}]}})
        metrics = event["data"]["resourceMetrics"][0]["scopeMetrics"][0]["metrics"]
        texts = [_text(k, v) for k, v in json.loads(texts or "{}").items()]
        metrics.append({"name": metric, "unit": unit, "gauge": {"dataPoints": [_point(value, texts)]}})
        if alarm is not None:
            metrics.append({"name": metric + ".alarm", "unit": "1", "gauge": {"dataPoints": [
                _point(float(alarm), [_text("kind", "condition"), _text("metric", metric)])]}})
    return list(events.values())


def _text(key, value):
    return {"key": key, "value": {"stringValue": value}}


def _point(value, attributes):
    # flags=1: the source reported no value (OTLP's "no recorded value")
    return {"attributes": attributes, **({"flags": 1} if value is None else {"asDouble": value})}
# --8<-- [end:rebuild]


def utc(text):
    """Normalise an ISO time to ...Z, so that text comparison is time comparison."""
    return eventlib.iso_time(text).strftime("%Y-%m-%dT%H:%M:%SZ")


def cmd_record(a):
    db = connect(a.db)
    events = list(eventlib.file_events(*a.events))
    new = sum(store(db, e) for e in events)
    db.commit()
    total = db.execute("SELECT COUNT(*) FROM readings").fetchone()[0]
    print(f"recorded {new} new readings from {len(events)} events; {total} readings in {Path(a.db).name}")


def cmd_listen(a):
    db = connect(a.db)
    deadline = time.monotonic() + a.duration if a.duration else float("inf")
    new = 0
    try:
        for packet in eventlib.stream_packets(a.state):
            if time.monotonic() >= deadline:
                break
            if packet is None:
                continue  # heartbeat
            events = packet["events"] if packet["kind"] == "snapshot" else [packet["event"]]
            new += sum(store(db, e) for e in events)
            db.commit()
    except KeyboardInterrupt:
        pass  # Ctrl+C: every reading so far is committed
    print(f"recorded {new} new readings")


def cmd_at(a):
    db = connect(a.db)
    row = db.execute("""SELECT time, value, unit, alarm, attributes FROM readings
                        WHERE system = ? AND source_id = ? AND metric = ? AND time <= ?
                        ORDER BY time DESC LIMIT 1""",
                     (a.system, a.source_id, a.metric, utc(a.time))).fetchone()
    if row is None:
        print(f"({a.system}, {a.source_id}) {a.metric} at {utc(a.time)}: no reading recorded before that time")
        return
    observed, value, unit, alarm, texts = row
    age = (eventlib.iso_time(utc(a.time)) - eventlib.iso_time(observed)).total_seconds() / 60
    print(f"({a.system}, {a.source_id}) {a.metric} at {utc(a.time)}:")
    print(f"  {describe(value, unit, alarm, texts)}, last reading before that time, observed at {observed} ({age:.0f} min earlier)")


def cmd_range(a):
    db = connect(a.db)
    rows = db.execute("""SELECT time, value, unit, alarm, attributes FROM readings
                         WHERE system = ? AND source_id = ? AND metric = ? AND time BETWEEN ? AND ?
                         ORDER BY time""",
                      (a.system, a.source_id, a.metric, utc(a.start), utc(a.end))).fetchall()
    print(f"({a.system}, {a.source_id}) {a.metric}, {utc(a.start)} .. {utc(a.end)}: {len(rows)} readings")
    for observed, value, unit, alarm, texts in rows:
        print(f"  {observed}  {describe(value, unit, alarm, texts)}")
    periods, start, last = [], None, None
    for observed, _, _, alarm, _ in rows:
        if alarm and start is None:
            start = observed
        if not alarm and start is not None:
            periods.append((start, last))
            start = None
        last = observed
    if start is not None:
        periods.append((start, last))
    for first, final in periods:
        print(f"alarm on from {first} to {final} (readings with the edge's alarm decision)")
    if not periods:
        print("no alarm in this period")


def cmd_replay(a):
    events = rebuild_events(connect(a.db), utc(a.until) if a.until else None)
    text = "".join(json.dumps(e, separators=(",", ":")) + "\n" for e in events)
    if a.output:
        Path(a.output).write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {len(events)} events to {a.output}")
    else:
        sys.stdout.write(text)


def describe(value, unit, alarm, texts=None):
    text = "no value" if value is None else f"{value:.1f} {unit}"
    text += "".join(f"  {k}={v}" for k, v in json.loads(texts or "{}").items())
    return text + {1: "  ALARM", 0: "", None: ""}[alarm]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--db", default=DEFAULT_DB, help=f"SQLite file (default: {DEFAULT_DB.relative_to(DEFAULT_DB.parent.parent).as_posix()})")
    sub = p.add_subparsers(dest="command", required=True)
    r = sub.add_parser("record", help="store the events of JSON Lines files")
    r.add_argument("events", nargs="+")
    r.set_defaults(run=cmd_record)
    li = sub.add_parser("listen", help="store the events of a running reference-sample service")
    li.add_argument("--state", required=True, help="the service's --state directory")
    li.add_argument("--duration", type=float, default=0)
    li.set_defaults(run=cmd_listen)
    rp = sub.add_parser("replay", help="write the record as public events (JSON Lines)")
    rp.add_argument("--until", help="only readings observed up to this time")
    rp.add_argument("--output", "-o", help="file to write (default: standard output)")
    rp.set_defaults(run=cmd_replay)
    for name, run, extra in (("at", cmd_at, ("time",)), ("range", cmd_range, ("start", "end"))):
        q = sub.add_parser(name)
        q.add_argument("system")
        q.add_argument("source_id")
        q.add_argument("metric")
        for arg in extra:
            q.add_argument(arg)
        q.set_defaults(run=run)
    a = p.parse_args()
    a.run(a)


if __name__ == "__main__":
    main()
