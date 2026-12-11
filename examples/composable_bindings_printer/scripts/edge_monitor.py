"""Edge monitor: watch records flow from the fleet manager through the edge, live.

It shows two things side by side in the browser:

* what the live adapter reports: each native record, its ingestion request and the
  edge's answer (accepted, or rejected with the adapter's explanation);
* what the edge service publishes on its event stream (GET /events): the snapshot
  with the active contract's catalog and view, then every public event.

It is one more subscriber of the edge's stream, like the OpenUSD client, the
dashboard and the historian. The browser can't send the stream's bearer token, so
the monitor reads the stream itself (with the reader credential in --state) and
passes it on. Loopback only.

    uv run scripts/edge_monitor.py --state .runtime/printer
    # then open http://127.0.0.1:8720/
"""
import argparse
import json
import threading
import time
from pathlib import Path
from urllib.request import Request, urlopen

import weblib

HERE = Path(__file__).resolve().parent.parent


def follow_edge(state, hub, stop):
    """Read the edge's SSE stream forever, reconnecting; publish each packet to the hub."""
    connected = None
    while not stop.is_set():
        try:
            credentials = json.loads((Path(state) / "client.json").read_text(encoding="utf-8"))
            req = Request(credentials["url"] + "/events", headers={"Authorization": "Bearer " + credentials["token"]})
            with urlopen(req, timeout=10) as stream:
                connected = True
                hub.publish({"kind": "edge-status", "connected": True, "url": credentials["url"]})
                for line in stream:
                    if stop.is_set():
                        return
                    if line.startswith(b"data: "):
                        hub.publish({"kind": "edge", "packet": json.loads(line[6:])})
        except (OSError, ValueError, KeyError):
            pass
        if connected is not False:
            connected = False
            hub.publish({"kind": "edge-status", "connected": False})
        stop.wait(1.0)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", type=int, default=8720)
    p.add_argument("--state", default=str(HERE / ".runtime" / "printer"), help="the service's --state directory")
    a = p.parse_args()
    hub = weblib.Hub(replay=300)
    stop = threading.Event()
    threading.Thread(target=follow_edge, args=(a.state, hub, stop), daemon=True).start()

    def report(h, body):
        hub.publish(dict(body, kind="adapter", received=time.time()))
        return 202, {"ok": True}

    def stream(h, body):
        return hub

    class H(weblib.Handler):
        page = "edge_monitor.html"
        routes = {("POST", "/api/report"): report, ("GET", "/api/stream"): stream}
    try:
        weblib.serve(a.port, H, "edge monitor")
    finally:
        stop.set()


if __name__ == "__main__":
    main()
