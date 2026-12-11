"""A MOCK ERP with a small web UI: our equipment records and the next production order per machine.

Production planning schedules the next order on a machine. The ERP then publishes a
change record for that piece of equipment, in its own format, to whoever subscribed
(here the live adapter, topic "erp"):

    POST <webhook>/erp   {"equipment_no": "EQ-4711", "document": "...", "changed_at": "...",
                          "next_order": {"order": "SO-2041", "material": "PETG-CF", "filament_g": 380}}

The ERP knows equipment numbers, orders and materials. It knows nothing about
printers' spools, the fleet manager's IDs, OpenUSD or the twin.

    uv run scripts/erp_mock.py
    # then open http://127.0.0.1:8730/
All records are SIMULATED.
"""
import argparse
import json
import threading
import time
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import weblib

EQUIPMENT = [
    # equipment no, description, location, cost centre, next order
    ("EQ-4711", "3D printer, large format, SN-2026-001", "Hall 1 · AM area", "CC-310",
     {"order": "SO-2041", "material": "PETG-CF", "filament_g": 380}),
    ("EQ-4712", "3D printer, large format, SN-2026-002", "Hall 1 · AM area", "CC-310",
     {"order": "SO-2042", "material": "PLA", "filament_g": 150}),
]


class Erp:
    def __init__(self, webhook):
        self.lock = threading.Lock()
        self.webhook = webhook.rstrip("/")
        self.run = time.strftime("%H%M%S")
        self.count = 0
        self.equipment = {no: {"equipment_no": no, "description": d, "location": loc, "cost_centre": cc,
                               "next_order": dict(order), "released": None}
                          for no, d, loc, cc, order in EQUIPMENT}
        self.hub = weblib.Hub(replay=60, initial=self.state)

    def state(self):
        with self.lock:
            return {"kind": "state", "webhook": self.webhook, "equipment": list(self.equipment.values())}

    def release(self, no, body):
        """Planning saves the next order of a machine: the ERP publishes a change record."""
        with self.lock:
            item = self.equipment.get(no)
            if item is None:
                return None
            order = item["next_order"]
            if body.get("order"):
                order["order"] = str(body["order"])[:32]
            if body.get("material"):
                order["material"] = str(body["material"])[:32]
            if "filament_g" in body:
                order["filament_g"] = max(1, min(5000, int(body["filament_g"])))
            self.count += 1
            stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            item["released"] = stamp
            record = {"equipment_no": no, "document": f"erp-doc-{self.run}-{self.count}",
                      "changed_at": stamp, "next_order": dict(order)}
        threading.Thread(target=self.deliver, args=(record,), daemon=True).start()
        return record

    def deliver(self, record):
        entry = {"kind": "record", "topic": "erp", "record": record}
        try:
            req = Request(self.webhook + "/erp", data=json.dumps(record).encode(),
                          headers={"Content-Type": "application/json"})
            with urlopen(req, timeout=5) as response:
                entry.update(status=response.status, detail=json.load(response).get("edge", ""))
        except HTTPError as error:
            entry.update(status=error.code, detail="webhook answered " + str(error.code))
        except (URLError, OSError) as error:
            entry.update(status="unreachable", detail=str(getattr(error, "reason", error)))
        self.hub.publish(entry)
        self.hub.publish(self.state(), keep=False)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", type=int, default=8730)
    p.add_argument("--webhook", default="http://127.0.0.1:8711/records",
                   help="where the ERP publishes its change records (the live adapter)")
    a = p.parse_args()
    erp = Erp(a.webhook)

    def stream(h, body):
        return erp.hub

    def release(h, body):
        record = erp.release(h.path.rsplit("/", 1)[-1], body or {})
        return (200, record) if record else (404, {"error": "unknown equipment"})

    class H(weblib.Handler):
        page = "erp.html"
        routes = {("GET", "/api/state"): lambda h, b: (200, erp.state()), ("GET", "/api/stream"): stream,
                  ("POST", "/api/release/"): release}
    weblib.serve(a.port, H, "ERP (mock)")


if __name__ == "__main__":
    main()
