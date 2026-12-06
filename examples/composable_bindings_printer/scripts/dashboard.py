"""A minimal dashboard: one more consumer of the edge's public events.

It shows, for every binding key (source system, source ID), the latest reading
of each metric with its text attributes (e.g. the material of a spool), the alarm
decision that came with it, a chart over time, and the colour
that view.json assigns. It knows nothing about OpenUSD: no stage, no prim path,
and it never evaluates a threshold. Titles, ranges and colours come from the same
view.json files the OpenUSD client uses; alarms come from the events.

    # a static snapshot, from events written by offline_edge.py (here: the shift as of 14:30)
    uv run scripts/dashboard.py render out/shift_events.jsonl --view contracts/base_17/view.json --until 2026-11-26T14:30:00Z

    # a live page at http://127.0.0.1:8050, replaying a file (two readings per second) ...
    uv run scripts/dashboard.py serve --events out/shift_events.jsonl --view contracts/base_17/view.json
    # ... or subscribed to a running reference-sample service
    uv run scripts/dashboard.py serve --state .runtime/printer --view contracts/base_17/view.json

    # play back what the historian recorded, with a timeline and the recorded readings
    uv run scripts/historian.py record out/shift_events.jsonl
    uv run scripts/dashboard.py history --view contracts/base_17/view.json
    # ... and let the slider drive an OpenUSD client, or the live viewer (ovui_viewer/viewer.py)
    uv run scripts/live_state.py listen checkpoints/17/twin.usda --state .runtime/history

In history mode the dashboard reads the historian's SQLite file instead of events:
the same cards and charts, as they were at any recorded moment. Several --view files are combined (a base and its fragments). This is a teaching
dashboard, not the reference sample's console or ovui client.
"""
import argparse
import html
import json
import math
import queue
import secrets
import sys
import threading
import time
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eventlib  # noqa: E402  (no OpenUSD in here)

import historian  # noqa: E402  (history mode reads its SQLite file)

HERE = Path(__file__).resolve().parent.parent
TREND = 500  # readings per metric kept for the chart


class Board:
    """Latest state per binding key, built only from public events (or from the historian's record of them)."""

    def __init__(self, views):
        self.displays, self.colors = {}, {}
        for path in views:
            view = json.loads(Path(path).read_text(encoding="utf-8"))
            self.displays.update({d["metric"]: d for d in view.get("displays", [])})
            self.colors.update({(s["source"], s["id"]): s["display_color"] for s in view.get("scene", [])})
        self.keys, self.events = {}, 0
        self.time_range = None  # history mode: one fixed time axis for every chart
        self.lock = threading.Lock()

    def apply(self, event):
        system, source_id, observed, values, alarms = eventlib.decode_event(event)
        texts = eventlib.event_attributes(event)
        with self.lock:
            self.events += 1
            for metric, (value, unit) in values.items():
                self.record(system, source_id, observed, metric, value, unit, alarms.get(metric), texts.get(metric, {}))

    def record(self, system, source_id, observed, metric, value, unit, alarm, texts):
        """One reading under its binding key: from an event, or a row of the historian."""
        entry = self.keys.setdefault((system, source_id), {"time": observed, "metrics": {}})
        entry["time"] = max(entry["time"], observed)
        m = entry["metrics"].setdefault(metric, {"trend": []})
        m.update(value=value, unit=unit, alarm=alarm, time=observed, texts=texts)
        m["trend"] = (m["trend"] + [(observed, value, alarm)])[-TREND:]

    def body(self, meta=None):
        with self.lock:
            cards = "".join(self.card(key, entry) for key, entry in sorted(self.keys.items()))
            meta = meta or f"{self.events} events received"
        return f'<p class="meta">{meta}</p><div class="cards">{cards or "<p>No events yet.</p>"}</div>'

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
        row = (f'<tr><th>{html.escape(display.get("title", metric))}</th>'
               f'<td class="value">{value} <small>{html.escape(m["unit"] or "")}</small></td><td>{badge(m["alarm"])}</td></tr>')
        if m["texts"]:  # shown verbatim, as the source wrote them
            texts = " · ".join(f'{html.escape(k)} <b>{html.escape(v)}</b>' for k, v in m["texts"].items())
            row += f'<tr><td></td><td class="texts" colspan="2">{texts}</td></tr>'
        if display.get("kind", "gauge") == "gauge":
            row += (f'<tr><td colspan="3">{chart(m["trend"], m["unit"] or "", decimals, display.get("range"), self.time_range)}'
                    '</td></tr>')
        return row


def badge(alarm):
    return {True: '<span class="badge on">ALARM</span>', False: '<span class="badge off">ok</span>',
            None: '<span class="badge none" title="no alarm rule for this metric">–</span>'}[alarm]


def nice_step(span, ticks=5):
    """A round step (1, 2 or 5 times a power of ten) that divides span into about `ticks` parts."""
    raw = (span or 1) / ticks
    power = 10 ** math.floor(math.log10(raw))
    return next(f * power for f in (1, 2, 5, 10) if f * power >= raw)


def chart(trend, unit, decimals=1, value_range=None, time_range=None, width=460, height=190):
    """Line chart of the readings over time, with axes and gridlines.

    The value axis is fixed: the display's range from view.json (the same range
    the gauge uses), or 0 up to a round number above the highest reading. Fixed
    axes keep charts comparable, between printers and from one refresh to the next.

    Shaded red: periods the edge flagged as alarms. The chart draws no threshold
    line, because the dashboard doesn't know the threshold; it shows decisions.

    time_range fixes the time axis (history mode: the whole recording), so that
    the line grows across a still axis during playback.
    """
    points = [(eventlib.iso_time(t), v, alarm) for t, v, alarm in trend]
    values = [v for _, v, _ in points if v is not None]
    if len(values) < 2:
        return ""
    left, right, top, bottom = 44, 18, 10, 34
    w, h = width - left - right, height - top - bottom
    t0, t1 = (eventlib.iso_time(t) for t in time_range) if time_range else (points[0][0], points[-1][0])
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
    minutes = next((m for m in (10, 15, 30, 60, 120, 180, 240, 360, 720) if seconds / 60 / m <= 6),
                   1440 * math.ceil(seconds / 86400 / 6))  # several days: whole days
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
td{padding:4px 8px}.texts{color:#4b5563;padding-top:0;white-space:nowrap}.value{font-size:20px;font-variant-numeric:tabular-nums;white-space:nowrap}
.badge{font-size:11px;padding:2px 6px;border-radius:4px}.on{background:#dc2626;color:white}.off{background:#dcfce7;color:#166534}
.none{color:#9ca3af}
.chart text{font-size:11px;fill:#6b7280}.chart .label{font-size:11px;fill:#4b5563}
.chart .grid{stroke:#e5e7eb}.chart .axis{stroke:#9ca3af}
.chart .series{fill:none;stroke:#2563eb;stroke-width:1.6}.chart .alarmdot{fill:#dc2626}.chart .alarmband{fill:#fee2e2}
.player{display:flex;align-items:center;gap:10px;background:white;border-radius:8px;padding:10px 14px;margin-top:12px;box-shadow:0 1px 3px #0002}
.player input[type=range]{flex:1}.player button,.player select{font:inherit;padding:3px 10px}
.now-label{font-variant-numeric:tabular-nums;font-weight:600;min-width:13em}
.records{background:white;border-radius:8px;padding:10px 14px;margin-top:16px;box-shadow:0 1px 3px #0002}
.records h3{font-size:15px;margin:0 0 6px}.records td,.records th{padding:3px 10px 3px 0;font-size:13px;white-space:nowrap}
.records th{color:#6b7280;border-bottom:1px solid #e5e7eb}.records tbody tr{cursor:pointer}
.records tbody tr:hover{background:#f3f4f6}.records tr.now{background:#eff6ff;font-weight:600}.records .num{text-align:right;font-variant-numeric:tabular-nums}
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


RECORDS = 20  # recorded readings listed below the cards


def history_state(db, views, at):
    """The board as it was at `at`, and the last recorded readings up to then."""
    board = Board(views)
    first, last = db.execute("SELECT MIN(time), MAX(time) FROM readings").fetchone()
    board.time_range = (first, last) if first != last else None
    rows = db.execute("""SELECT system, source_id, metric, time, value, unit, alarm, attributes FROM readings
                         WHERE time <= ? ORDER BY time, rowid""", (at,)).fetchall()
    for system, source_id, metric, observed, value, unit, alarm, texts in rows:
        board.record(system, source_id, observed, metric, value, unit,
                     None if alarm is None else bool(alarm), json.loads(texts or "{}"))
    total = db.execute("SELECT COUNT(*) FROM readings").fetchone()[0]
    meta = f"{len(rows)} of {total} recorded readings, up to {at}"
    return board.body(meta), records_table(board, rows[-RECORDS:][::-1], at, len(rows))


def records_table(board, rows, at, count):
    trs = []
    for system, source_id, metric, observed, value, unit, alarm, texts in rows:
        decimals = board.displays.get(metric, {}).get("decimals", 1)
        shown = "–" if value is None else f"{value:.{decimals}f} {html.escape(unit or '')}"
        attributes = " · ".join(f"{html.escape(k)} <b>{html.escape(v)}</b>" for k, v in json.loads(texts or "{}").items())
        now = ' class="now"' if observed == at else ""
        trs.append(f'<tr data-t="{html.escape(observed)}"{now}>'
                   f'<td>{html.escape(observed)}</td><td>{html.escape(system)} / {html.escape(source_id)}</td>'
                   f'<td>{html.escape(metric)}</td><td class="num">{shown}</td><td>{attributes}</td>'
                   f'<td>{badge(None if alarm is None else bool(alarm))}</td></tr>')
    older = f'<p class="meta">{count - len(rows)} older readings not listed</p>' if count > len(rows) else ""
    return ('<h3>Recorded readings</h3><p class="meta">newest first, as the historian stored them; '
            'click a row to go to that moment</p><table><thead><tr><th>observed (UTC)</th><th>binding key</th>'
            '<th>metric</th><th>value</th><th>attributes</th><th>alarm</th></tr></thead>'
            f'<tbody>{"".join(trs)}</tbody></table>{older}')


PLAYER = """<div class="player">
<button id="back" title="previous recorded moment">&#9664;&#9664;</button>
<button id="play">&#9654; Play</button>
<button id="next" title="next recorded moment">&#9654;&#9654;</button>
<input id="slider" type="range" min="0" max="MAX" value="INDEX" aria-label="recorded moment">
<span class="now-label" id="label">LABEL</span>
<select id="speed" aria-label="playback speed"><option value="1000">1 step/s</option>
<option value="400" selected>2.5 steps/s</option><option value="100">10 steps/s</option></select>
</div>"""

PLAYER_SCRIPT = """<script>
const times = TIMES;
let i = INDEX, timer = null, asked = 0;
const $ = id => document.getElementById(id);
async function show() {
  const mine = ++asked;
  const r = await fetch("/at?t=" + encodeURIComponent(times[i]));
  const d = await r.json();
  if (mine !== asked) return;  // a newer moment was asked for meanwhile
  $("board").innerHTML = d.board; $("records").innerHTML = d.records;
  $("label").textContent = times[i]; $("slider").value = i;
}
function go(k) { i = Math.max(0, Math.min(times.length - 1, k)); show(); }
function stop() { clearInterval(timer); timer = null; $("play").innerHTML = "&#9654; Play"; }
function start() {
  if (i >= times.length - 1) i = 0;
  $("play").innerHTML = "&#10074;&#10074; Pause";
  timer = setInterval(() => { if (i >= times.length - 1) stop(); else go(i + 1); }, +$("speed").value);
}
$("play").onclick = () => timer ? stop() : start();
$("speed").onchange = () => { if (timer) { stop(); start(); } };
$("back").onclick = () => { stop(); go(i - 1); };
$("next").onclick = () => { stop(); go(i + 1); };
$("slider").oninput = () => { stop(); go(+$("slider").value); };
$("records").onclick = e => {
  const row = e.target.closest("tr[data-t]");
  if (row) { stop(); go(times.indexOf(row.dataset.t)); }
};
</script>"""


def history_page(db, views, title, at=None):
    times = [t for (t,) in db.execute("SELECT DISTINCT time FROM readings ORDER BY time")]
    if not times:
        return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title></head><body>'
                '<p>The historian has no readings yet: run <code>historian.py record</code> or <code>listen</code> first.</p></body></html>')
    index = max([k for k, t in enumerate(times) if t <= at] or [0]) if at else len(times) - 1
    board, records = history_state(db, views, times[index])
    player = PLAYER.replace("MAX", str(len(times) - 1)).replace("INDEX", str(index)).replace("LABEL", times[index])
    script = PLAYER_SCRIPT.replace("TIMES", json.dumps(times)).replace("INDEX", str(index))
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f'<style>{STYLE}</style></head><body><h1>{html.escape(title)} · history</h1>'
            '<p class="meta">Played back from the historian\'s SQLite file: the readings and the edge\'s alarm decisions '
            'as they were recorded. No OpenUSD, no thresholds.</p>'
            f'{player}<div id="board">{board}</div><div class="records" id="records">{records}</div>{script}</body></html>')


class Player:
    """The player's position, published as a stream in the reference service's format.

    Any client of the service can follow it, the OpenUSD client included: GET /events
    sends a snapshot (the complete state at the current moment) and then a packet for
    every change. Stepping forward sends the readings in between as events; any other
    move (back, or a jump) sends a new snapshot, which replaces the client's state.
    The events are rebuilt from the historian's rows (historian.rebuild_events).
    """

    def __init__(self, db_path, views, at):
        self.db_path, self.at = db_path, at
        self.view = {"displays": [], "scene": []}  # the view.json files, combined
        for path in views:
            view = json.loads(Path(path).read_text(encoding="utf-8"))
            for part in self.view:
                self.view[part] += view.get(part, [])
        self.token = secrets.token_urlsafe(16)
        self.subscribers = []
        self.lock = threading.Lock()

    def _events(self, until, after=None):
        db = historian.connect(self.db_path)
        events = historian.rebuild_events(db, until)
        db.close()
        return [e for e in events if after is None or e["time"] > after]

    def _snapshot(self, reason):
        latest = {}  # the newest event per binding key and set of measurements
        for event in self._events(self.at):
            latest[(event["source"], event["subject"], tuple(sorted(eventlib.event_attributes(event))))] = event
        return {"kind": "snapshot", "reason": reason, "view": self.view,
                "events": sorted(latest.values(), key=lambda e: e["time"])}

    def seek(self, at):
        with self.lock:
            previous, self.at = self.at, at
            if at >= previous:
                packets = [{"kind": "event", "event": e} for e in self._events(at, previous)]
            else:
                packets = [self._snapshot("seek")]
            for subscriber in self.subscribers:
                for packet in packets:
                    subscriber.put(packet)

    def subscribe(self):
        subscriber = queue.Queue()
        with self.lock:
            subscriber.put(self._snapshot("initial"))
            self.subscribers.append(subscriber)
        return subscriber

    def unsubscribe(self, subscriber):
        with self.lock:
            self.subscribers.remove(subscriber)


def cmd_history(a):
    if a.output:  # a static page at one moment, e.g. for the docs
        out = Path(a.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(history_page(historian.connect(a.db), a.view, a.title, a.at), encoding="utf-8")
        print(f"wrote {out}")
        return
    db = historian.connect(a.db)
    last = db.execute("SELECT MAX(time) FROM readings").fetchone()[0]
    db.close()
    player = Player(a.db, a.view, historian.utc(a.at) if a.at else (last or ""))

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/events":
                return self.stream()
            db = historian.connect(a.db)  # one connection per request: the historian may be recording meanwhile
            if url.path == "/at":
                at = historian.utc(parse_qs(url.query)["t"][0])
                player.seek(at)
                board, records = history_state(db, a.view, at)
                data, kind = json.dumps({"board": board, "records": records}).encode(), "application/json"
            else:  # the page opens at the player's current moment
                data, kind = history_page(db, a.view, a.title, player.at).encode("utf-8"), "text/html; charset=utf-8"
            db.close()
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def stream(self):
            """Server-sent events, as the reference service sends them: data packets and heartbeats."""
            if self.headers.get("Authorization") != "Bearer " + player.token:
                self.send_error(401)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            subscriber = player.subscribe()
            try:
                while True:
                    try:
                        packet = subscriber.get(timeout=0.25)
                        self.wfile.write(b"data: " + json.dumps(packet, separators=(",", ":")).encode() + b"\n\n")
                    except queue.Empty:
                        self.wfile.write(b": heartbeat\n\n")
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass  # the client went away
            finally:
                player.unsubscribe(subscriber)

        def log_message(self, *args):
            pass

    # like the reference service, tell clients where the stream is: <state>/client.json
    state = Path(a.state)
    state.mkdir(parents=True, exist_ok=True)
    (state / "client.json").write_text(json.dumps({"url": f"http://127.0.0.1:{a.port}", "token": player.token}),
                                       encoding="utf-8")
    server = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    server.daemon_threads = True
    print(f"history of {Path(a.db).name} on http://127.0.0.1:{a.port} (Ctrl+C to stop)")
    print(f"stream for OpenUSD clients: --state {state.as_posix()}")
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
    h = sub.add_parser("history", help="play back what the historian recorded")
    h.add_argument("--db", default=historian.DEFAULT_DB, help="the historian's SQLite file (default: out/historian.sqlite)")
    h.add_argument("--view", action="append", default=[], help="view.json (repeatable)")
    h.add_argument("--at", help="start at this moment, e.g. 2026-11-26T14:30:00Z (default: the end)")
    h.add_argument("--output", "-o", help="write a static page at --at instead of serving")
    h.add_argument("--port", type=int, default=8051)
    h.add_argument("--state", default=str(HERE / ".runtime" / "history"),
                   help="folder for client.json, so that OpenUSD clients can follow the player (default: .runtime/history)")
    h.set_defaults(run=cmd_history)
    a = p.parse_args()
    a.run(a)


if __name__ == "__main__":
    main()
