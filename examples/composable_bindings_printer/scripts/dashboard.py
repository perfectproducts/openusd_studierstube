"""A minimal dashboard: one more consumer of the edge's public events.

It shows, for every binding key (source system, source ID), the latest reading
of each metric, the alarm decision that came with it, a trend, and the colour
that view.json assigns. It knows nothing about OpenUSD: no stage, no prim path,
and it never evaluates a threshold. Titles, ranges and colours come from the same
view.json files the OpenUSD client uses; alarms come from the events.

    # a static snapshot, from events written by offline_edge.py (here: the shift as of 14:30)
    uv run scripts/dashboard.py render out/shift_events.jsonl --view contracts/base_17/view.json --until 2026-11-26T14:30:00Z

    # a live page at http://127.0.0.1:8050, replaying a file (two readings per second) ...
    uv run scripts/dashboard.py serve --events out/shift_events.jsonl --view contracts/base_17/view.json
    # ... or subscribed to a running reference-sample service
    uv run scripts/dashboard.py serve --state .runtime/printer --view contracts/base_17/view.json

Several --view files are combined (a base and its fragments). This is a teaching
dashboard, not the reference sample's console or ovui client.
"""
import argparse
import html
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eventlib  # noqa: E402  (no OpenUSD in here)

HERE = Path(__file__).resolve().parent.parent
TREND = 80  # readings per metric kept for the trend line


class Board:
    """Latest state per binding key, built only from public events."""

    def __init__(self, views):
        self.displays, self.colors = {}, {}
        for path in views:
            view = json.loads(Path(path).read_text(encoding="utf-8"))
            self.displays.update({d["metric"]: d for d in view.get("displays", [])})
            self.colors.update({(s["source"], s["id"]): s["display_color"] for s in view.get("scene", [])})
        self.keys, self.events = {}, 0
        self.lock = threading.Lock()

    def apply(self, event):
        system, source_id, observed, values, alarms = eventlib.decode_event(event)
        with self.lock:
            self.events += 1
            entry = self.keys.setdefault((system, source_id), {"time": observed, "metrics": {}})
            entry["time"] = max(entry["time"], observed)
            for metric, (value, unit) in values.items():
                m = entry["metrics"].setdefault(metric, {"trend": []})
                m.update(value=value, unit=unit, alarm=alarms.get(metric), time=observed)
                m["trend"] = (m["trend"] + [(value, alarms.get(metric))])[-TREND:]

    def body(self):
        with self.lock:
            cards = "".join(self.card(key, entry) for key, entry in sorted(self.keys.items()))
            count = self.events
        return f'<p class="meta">{count} events received</p><div class="cards">{cards or "<p>No events yet.</p>"}</div>'

    def card(self, key, entry):
        rows = "".join(self.row(metric, m) for metric, m in sorted(entry["metrics"].items()))
        swatch = ""
        spec = self.colors.get(key)
        metric = spec and spec.get("metric")
        if spec and spec.get("mode") == "gradient":
            value = entry["metrics"].get(metric, {}).get("value")
            r, g, b = (round(255 * c) for c in eventlib.gradient_color(value, spec))
            swatch = f'<span class="swatch" style="background:rgb({r},{g},{b})" title="view.json colour for {html.escape(metric)}"></span>'
        alarm = any(m.get("alarm") for m in entry["metrics"].values())
        return (f'<section class="card{" alarm" if alarm else ""}"><h2>{swatch}{html.escape(key[1])}'
                f'<small>{html.escape(key[0])}</small></h2><table>{rows}</table>'
                f'<p class="meta">last reading {html.escape(entry["time"])}</p></section>')

    def row(self, metric, m):
        display = self.displays.get(metric, {})
        decimals = display.get("decimals", 1)
        value = "–" if m["value"] is None else f'{m["value"]:.{decimals}f}'
        badge = {True: '<span class="badge on">ALARM</span>', False: '<span class="badge off">ok</span>',
                 None: '<span class="badge none" title="no alarm rule for this metric">–</span>'}[m["alarm"]]
        trend = sparkline(m["trend"]) if display.get("kind", "gauge") == "gauge" else ""
        return (f'<tr><th>{html.escape(display.get("title", metric))}</th>'
                f'<td class="value">{value} <small>{html.escape(m["unit"] or "")}</small></td>'
                f'<td>{badge}</td><td>{trend}</td></tr>')


def sparkline(trend, width=150, height=40, pad=4):
    """The recent readings, scaled to their own range. Red dots: readings the edge flagged as alarms."""
    points = [v for v, _ in trend if v is not None]
    if len(points) < 2:
        return ""
    low, high = min(points), max(points)
    step = (width - 2 * pad) / (len(trend) - 1)

    def xy(i, v):
        return pad + i * step, pad + (height - 2 * pad) * (1 - (v - low) / ((high - low) or 1))
    line = " ".join("%.1f,%.1f" % xy(i, v) for i, (v, _) in enumerate(trend) if v is not None)
    dots = "".join('<circle cx="%.1f" cy="%.1f" r="2.5"/>' % xy(i, v)
                   for i, (v, alarm) in enumerate(trend) if v is not None and alarm)
    return (f'<svg class="trend" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
            f'<polyline points="{line}"/>{dots}</svg>')


STYLE = """
body{font-family:system-ui,sans-serif;margin:24px;background:#f4f6f8;color:#1f2937}
h1{font-size:20px;margin:0 0 4px}.meta{color:#6b7280;font-size:12px;margin:4px 0}
.cards{display:flex;flex-wrap:wrap;gap:16px;margin-top:16px}
.card{background:white;border-radius:8px;padding:14px 18px;flex:0 0 auto;box-sizing:border-box;box-shadow:0 1px 3px #0002;border-top:4px solid #16a34a}
.card.alarm{border-top-color:#dc2626}
h2{font-size:18px;margin:0 0 8px;display:flex;align-items:center;gap:8px}h2 small{color:#6b7280;font-weight:normal;font-size:12px}
.swatch{width:14px;height:14px;border-radius:50%;display:inline-block;border:1px solid #0003}
table{border-collapse:collapse}th{text-align:left;font-weight:normal;color:#4b5563;padding:4px 12px 4px 0;white-space:nowrap}
td{padding:4px 8px}.value{font-size:20px;font-variant-numeric:tabular-nums;white-space:nowrap}
.badge{font-size:11px;padding:2px 6px;border-radius:4px}.on{background:#dc2626;color:white}.off{background:#dcfce7;color:#166534}
.none{color:#9ca3af}.trend polyline{fill:none;stroke:#2563eb;stroke-width:1.5}.trend circle{fill:#dc2626}
"""


def page(board, title, live):
    script = ('<script>setInterval(async()=>{const r=await fetch("/body");'
              'document.getElementById("board").innerHTML=await r.text()},1000)</script>') if live else ""
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f'<style>{STYLE}</style></head><body><h1>{html.escape(title)}</h1>'
            '<p class="meta">Built from the edge\'s public events and view.json only: no OpenUSD, no thresholds.</p>'
            f'<div id="board">{board.body()}</div>{script}</body></html>')


def cmd_render(a):
    board = Board(a.view)
    for event in eventlib.file_events(*a.events):
        if a.until and eventlib.iso_time(event["time"]) > eventlib.iso_time(a.until):
            continue
        board.apply(event)
    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(board, a.title, live=False), encoding="utf-8")
    print(f"wrote {out} ({board.events} events, {len(board.keys)} binding keys)")


def cmd_serve(a):
    board = Board(a.view)

    def feed():
        if a.events:
            for event in eventlib.file_events(*a.events):
                board.apply(event)
                time.sleep(1 / a.rate)
        else:
            for packet in eventlib.stream_packets(a.state):
                if packet is None:
                    continue  # heartbeat
                for event in (packet["events"] if packet["kind"] == "snapshot" else [packet["event"]]):
                    board.apply(event)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            text = board.body() if self.path == "/body" else page(board, a.title, live=True)
            data = text.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    threading.Thread(target=feed, daemon=True).start()
    server = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    print(f"dashboard on http://127.0.0.1:{a.port} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--title", default="Print shop dashboard")
    sub = p.add_subparsers(dest="command", required=True)
    r = sub.add_parser("render", help="write a static snapshot")
    r.add_argument("events", nargs="+")
    r.add_argument("--view", action="append", default=[], help="view.json (repeatable)")
    r.add_argument("--until", help="only events observed up to this time, e.g. 2026-11-26T14:30:00Z")
    r.add_argument("--output", "-o", default=str(HERE / "out" / "dashboard.html"))
    r.set_defaults(run=cmd_render)
    s = sub.add_parser("serve", help="serve a live page")
    source = s.add_mutually_exclusive_group(required=True)
    source.add_argument("--events", nargs="+", help="replay JSON Lines files")
    source.add_argument("--state", help="the reference-sample service's --state directory")
    s.add_argument("--view", action="append", default=[], help="view.json (repeatable)")
    s.add_argument("--rate", type=float, default=2, help="events per second when replaying a file")
    s.add_argument("--port", type=int, default=8050)
    s.set_defaults(run=cmd_serve)
    a = p.parse_args()
    a.run(a)


if __name__ == "__main__":
    main()
