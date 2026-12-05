"""A minimal dashboard: one more consumer of the edge's public events.

It shows, for every binding key (source system, source ID), the latest reading
of each metric, the alarm decision that came with it, a chart over time, and the colour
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
import math
import sys
import threading
import time
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eventlib  # noqa: E402  (no OpenUSD in here)

HERE = Path(__file__).resolve().parent.parent
TREND = 500  # readings per metric kept for the chart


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
                m["trend"] = (m["trend"] + [(observed, value, alarms.get(metric))])[-TREND:]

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
        row = (f'<tr><th>{html.escape(display.get("title", metric))}</th>'
               f'<td class="value">{value} <small>{html.escape(m["unit"] or "")}</small></td><td>{badge}</td></tr>')
        if display.get("kind", "gauge") == "gauge":
            row += f'<tr><td colspan="3">{chart(m["trend"], m["unit"] or "", decimals, display.get("range"))}</td></tr>'
        return row


def nice_step(span, ticks=5):
    """A round step (1, 2 or 5 times a power of ten) that divides span into about `ticks` parts."""
    raw = (span or 1) / ticks
    power = 10 ** math.floor(math.log10(raw))
    return next(f * power for f in (1, 2, 5, 10) if f * power >= raw)


def chart(trend, unit, decimals=1, value_range=None, width=460, height=190):
    """Line chart of the readings over time, with axes and gridlines.

    The value axis is fixed: the display's range from view.json (the same range
    the gauge uses), or 0 up to a round number above the highest reading. Fixed
    axes keep charts comparable, between printers and from one refresh to the next.

    Shaded red: periods the edge flagged as alarms. The chart draws no threshold
    line, because the dashboard doesn't know the threshold; it shows decisions.
    """
    points = [(eventlib.iso_time(t), v, alarm) for t, v, alarm in trend]
    values = [v for _, v, _ in points if v is not None]
    if len(values) < 2:
        return ""
    left, right, top, bottom = 44, 12, 10, 34
    w, h = width - left - right, height - top - bottom
    t0, t1 = points[0][0], points[-1][0]
    seconds = max((t1 - t0).total_seconds(), 1)
    low, high = value_range or (0, max(values))
    low, high = min(low, min(values)), max(high, max(values))  # never cut a reading off
    step = nice_step(high - low)
    low, high = math.floor(low / step) * step, math.ceil(high / step) * step

    def x(t):
        return left + w * (t - t0).total_seconds() / seconds

    def y(v):
        return top + h * (1 - (v - low) / (high - low))
    out = []
    # alarm periods, from the edge's decisions: from one reading to the next
    for i, (t, v, alarm) in enumerate(points):
        if alarm:
            x0 = x(points[i - 1][0]) if i else x(t)
            x1 = x(points[i + 1][0]) if i + 1 < len(points) else x(t)
            out.append(f'<rect class="alarmband" x="{(x0 + x(t)) / 2:.1f}" y="{top}" '
                       f'width="{(x1 - x0) / 2:.1f}" height="{h}"/>')
    # value axis: gridlines and labels
    v = low
    while v <= high + step / 2:
        out.append(f'<line class="grid" x1="{left}" x2="{left + w}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>'
                   f'<text class="tick" x="{left - 6}" y="{y(v) + 4:.1f}" text-anchor="end">{v:g}</text>')
        v += step
    # time axis: ticks on round minutes
    minutes = next(m for m in (10, 15, 30, 60, 120, 180, 240, 360, 720) if seconds / 60 / m <= 6)
    tick = t0.replace(hour=0, minute=0, second=0, microsecond=0)  # every step divides a day
    while tick < t0:
        tick += timedelta(minutes=minutes)
    while tick <= t1:
        out.append(f'<line class="axis" x1="{x(tick):.1f}" x2="{x(tick):.1f}" y1="{top + h}" y2="{top + h + 4}"/>'
                   f'<text class="tick" x="{x(tick):.1f}" y="{top + h + 16}" text-anchor="middle">{tick:%H:%M}</text>')
        tick += timedelta(minutes=minutes)
    out.append(f'<line class="axis" x1="{left}" x2="{left + w}" y1="{top + h}" y2="{top + h}"/>'
               f'<line class="axis" x1="{left}" x2="{left}" y1="{top}" y2="{top + h}"/>')
    out.append(f'<text class="label" x="{left + w}" y="{height - 2}" text-anchor="end">time (UTC), {t0:%Y-%m-%d}</text>'
               f'<text class="label" x="10" y="{top + h / 2:.1f}" text-anchor="middle" '
               f'transform="rotate(-90 10 {top + h / 2:.1f})">{html.escape(unit)}</text>')
    line = " ".join(f"{x(t):.1f},{y(v):.1f}" for t, v, _ in points if v is not None)
    out.append(f'<polyline class="series" points="{line}"/>')
    out.extend(f'<circle class="alarmdot" cx="{x(t):.1f}" cy="{y(v):.1f}" r="2.5"><title>{t:%H:%M} {v:.{decimals}f} {html.escape(unit)} ALARM</title></circle>'
               for t, v, alarm in points if v is not None and alarm)
    return f'<svg class="chart" width="{width}" height="{height}" viewBox="0 0 {width} {height}">{"".join(out)}</svg>'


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
.none{color:#9ca3af}
.chart text{font-size:11px;fill:#6b7280}.chart .label{font-size:11px;fill:#4b5563}
.chart .grid{stroke:#e5e7eb}.chart .axis{stroke:#9ca3af}
.chart .series{fill:none;stroke:#2563eb;stroke-width:1.6}.chart .alarmdot{fill:#dc2626}.chart .alarmband{fill:#fee2e2}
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
