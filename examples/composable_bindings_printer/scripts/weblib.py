"""Tiny stdlib web helpers for the live demo: a JSON/HTML server and an SSE fan-out.

Used by fleet_manager.py, live_adapter.py and edge_monitor.py. Loopback only, no
authentication: these are local teaching tools, not production services.
"""
import json
import queue
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

WEB = Path(__file__).resolve().parent / "web"


class Hub:
    """Fan-out of JSON messages to any number of SSE subscribers, with a short replay."""

    def __init__(self, replay=200, initial=None):
        self.initial = initial  # optional function: the current state, sent first to each new subscriber
        self.lock = threading.Lock()
        self.subscribers = set()
        self.history = []
        self.replay = replay

    def subscribe(self):
        q = queue.Queue(1000)
        first = self.initial() if self.initial else None
        with self.lock:
            if first is not None:
                q.put_nowait(first)
            for item in self.history:
                q.put_nowait(item)
            self.subscribers.add(q)
        return q

    def unsubscribe(self, q):
        with self.lock:
            self.subscribers.discard(q)

    def publish(self, message, keep=True):
        with self.lock:
            if keep:
                self.history.append(message)
                del self.history[:-self.replay]
            for q in list(self.subscribers):
                try:
                    q.put_nowait(message)
                except queue.Full:
                    self.subscribers.discard(q)


class Handler(BaseHTTPRequestHandler):
    """Subclass and set ``routes``: {(method, path): function(handler, body) -> (status, value)}.

    A route may return ``Hub`` to stream it as Server-Sent Events.
    """
    routes = {}
    page = None  # file name in scripts/web/ served at "/"

    def log_message(self, *args):
        pass

    def send(self, status, value, kind="application/json"):
        data = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def stream(self, hub):
        q = hub.subscribe()
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            while not self.server.stopping.is_set():
                try:
                    data = "data: " + json.dumps(q.get(timeout=0.5), separators=(",", ":")) + "\n\n"
                except queue.Empty:
                    data = ": heartbeat\n\n"
                self.wfile.write(data.encode())
                self.wfile.flush()
        except OSError:
            pass
        finally:
            hub.unsubscribe(q)

    def dispatch(self, method):
        path = self.path.split("?", 1)[0]
        if method == "GET" and path == "/" and self.page:
            return self.send(200, (WEB / self.page).read_bytes(), "text/html; charset=utf-8")
        route = self.routes.get((method, path))
        if route is None:
            # prefix routes such as POST /records/<topic>
            route = next((f for (m, p), f in self.routes.items() if m == method and p.endswith("/")
                          and path.startswith(p)), None)
        if route is None:
            return self.send(404, {"error": "unknown route"})
        body = None
        if method == "POST":
            size = int(self.headers.get("Content-Length", "0") or 0)
            try:
                body = json.loads(self.rfile.read(size)) if size else {}
            except ValueError:
                return self.send(400, {"error": "body is not JSON"})
        result = route(self, body)
        if isinstance(result, Hub):
            return self.stream(result)
        status, value = result
        self.send(status, value)

    def do_GET(self):
        self.dispatch("GET")

    def do_POST(self):
        self.dispatch("POST")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, port, handler):
        self.stopping = threading.Event()
        super().__init__(("127.0.0.1", port), handler)

    def server_close(self):
        self.stopping.set()
        super().server_close()


def serve(port, handler, name):
    server = Server(port, handler)
    print(f"{name}: http://127.0.0.1:{server.server_port}/", flush=True)
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
