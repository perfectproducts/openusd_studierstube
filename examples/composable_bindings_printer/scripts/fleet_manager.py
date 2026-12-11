"""A MOCK fleet manager (print-farm software) with a small web UI. Not a real product.

It simulates the printers of our farm and does what a real fleet manager does with
telemetry: it publishes every observation, in its own native JSON, to whoever
subscribed. Here that is one webhook, the live adapter:

    POST <webhook>/chamber    {"printer": "PRN-01", "reading": "...", "observed_at": "...", "chamber_temp": 54.2}
    POST <webhook>/extruder   {"printer": "PRN-01", ..., "nozzle_temp": 245, "spool": {"material": "PLA", "remaining_g": 240}}

The fleet manager knows nothing about OpenUSD, the contract or the twin. It knows
more printers than the twin does: PRN-07 is a test printer that nobody bound.

    uv run scripts/fleet_manager.py --webhook http://127.0.0.1:8711/records
    # then open http://127.0.0.1:8710/
All readings are SIMULATED.
"""
import argparse
import json
import queue
import random
import threading
import time
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import weblib

FARM = [
    # id, what the farm calls it, chamber setpoint, nozzle, material, spool grams
    ("PRN-01", "Bay A · large format", 54.0, 245.0, "PLA", 240.0),
    ("PRN-02", "Bay A · large format", 42.0, 240.0, "PETG", 900.0),
    ("PRN-07", "Test bench (back room)", 35.0, 210.0, "PLA", 300.0),
]


class Farm:
    def __init__(self, webhook, interval):
        self.lock = threading.Lock()
        self.webhook = webhook.rstrip("/")
        self.interval = interval
        self.extruder = False
        self.run = time.strftime("%H%M%S")
        self.count = 0
        self.printers = {
            pid: {"id": pid, "name": name, "chamber": setpoint, "setpoint": setpoint, "nozzle": nozzle,
                  "material": material, "spool": spool, "printing": True, "publishing": True, "last": 0.0}
            for pid, name, setpoint, nozzle, material, spool in FARM}
        self.hub = weblib.Hub(replay=60, initial=self.state)
        self.outbox = queue.Queue(500)

    def state(self):
        with self.lock:
            return {"kind": "state", "webhook": self.webhook, "interval": self.interval, "extruder": self.extruder,
                    "printers": [dict(p, chamber=round(p["chamber"], 1), spool=round(p["spool"]), nozzle=round(p["nozzle"]))
                                 for p in self.printers.values()]}

    def change(self, pid, body):
        with self.lock:
            p = self.printers.get(pid)
            if p is None:
                return False
            if "setpoint" in body:
                p["setpoint"] = max(15.0, min(95.0, float(body["setpoint"])))
            if "nozzle" in body:
                p["nozzle"] = max(180.0, min(300.0, float(body["nozzle"])))
            if body.get("spool_material"):
                # a worker loads a new, full spool; the printer reads its tag
                p["material"], p["spool"], p["last"] = str(body["spool_material"])[:32], 1000.0, 0.0
            for key in ("printing", "publishing"):
                if key in body:
                    p[key] = bool(body[key])
            if body.get("spike"):
                p["chamber"] += 12.0
            if body.get("now"):
                p["last"] = 0.0
            return True

    def tick(self, dt):
        """Chamber temperature follows the setpoint (first order) with a little noise."""
        due = []
        now = time.time()
        with self.lock:
            for p in self.printers.values():
                target = p["setpoint"] if p["printing"] else 24.0
                p["chamber"] += (target - p["chamber"]) * min(1.0, dt / 6.0) + random.gauss(0, 0.08)
                if p["printing"]:
                    p["spool"] = max(0.0, p["spool"] - dt * 0.05)   # about 3 g a minute
                if p["publishing"] and now - p["last"] >= self.interval:
                    p["last"] = now
                    due.append(self.records(p))
        for records in due:
            for topic, record in records:
                self.send(topic, record)

    def records(self, p):
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        out = []
        self.count += 1
        out.append(("chamber", {"printer": p["id"], "reading": f"pf-{self.run}-{self.count}",
                                "observed_at": stamp, "chamber_temp": round(p["chamber"], 1)}))
        if self.extruder:
            self.count += 1
            nozzle = p["nozzle"] + random.gauss(0, 0.8) if p["printing"] else 30.0
            out.append(("extruder", {"printer": p["id"], "reading": f"pf-{self.run}-{self.count}",
                                     "observed_at": stamp, "nozzle_temp": round(nozzle),
                                     "spool": {"material": p["material"], "remaining_g": round(p["spool"])}}))
        return out

    def send(self, topic, record):
        try:
            self.outbox.put_nowait((topic, record))
        except queue.Full:
            self.hub.publish({"kind": "record", "topic": topic, "record": record, "status": "dropped",
                              "detail": "outbox full"})

    def deliver_forever(self):
        while True:
            topic, record = self.outbox.get()
            entry = {"kind": "record", "topic": topic, "record": record}
            try:
                req = Request(f"{self.webhook}/{topic}", data=json.dumps(record).encode(),
                              headers={"Content-Type": "application/json"})
                with urlopen(req, timeout=5) as response:
                    entry.update(status=response.status, detail=json.load(response).get("edge", ""))
            except HTTPError as error:
                entry.update(status=error.code, detail="webhook answered " + str(error.code))
            except (URLError, OSError) as error:
                entry.update(status="unreachable", detail=str(getattr(error, "reason", error)))
            self.hub.publish(entry)

    def loop_forever(self):
        last = time.monotonic()
        while True:
            time.sleep(0.5)
            now = time.monotonic()
            self.tick(now - last)
            last = now
            self.hub.publish(self.state(), keep=False)


def make_handler(farm):
    def state(h, body):
        return 200, farm.state()

    def stream(h, body):
        return farm.hub

    def printer(h, body):
        pid = h.path.rsplit("/", 1)[-1]
        return (200, farm.state()) if farm.change(pid, body or {}) else (404, {"error": "unknown printer"})

    def settings(h, body):
        with farm.lock:
            if "interval" in body:
                farm.interval = max(0.5, min(60.0, float(body["interval"])))
            if "extruder" in body:
                farm.extruder = bool(body["extruder"])
        return 200, farm.state()

    class H(weblib.Handler):
        page = "fleet_manager.html"
        routes = {("GET", "/api/state"): state, ("GET", "/api/stream"): stream,
                  ("POST", "/api/printer/"): printer, ("POST", "/api/settings"): settings}
    return H


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", type=int, default=8710)
    p.add_argument("--webhook", default="http://127.0.0.1:8711/records",
                   help="where the fleet manager publishes its records (the live adapter)")
    p.add_argument("--interval", type=float, default=3.0, help="seconds between reports per printer")
    p.add_argument("--extruder", action="store_true", help="also publish nozzle temperature and spool (chapter 15)")
    a = p.parse_args()
    farm = Farm(a.webhook, a.interval)
    farm.extruder = a.extruder
    threading.Thread(target=farm.deliver_forever, daemon=True).start()
    threading.Thread(target=farm.loop_forever, daemon=True).start()
    weblib.serve(a.port, make_handler(farm), "fleet manager (mock)")


if __name__ == "__main__":
    main()
