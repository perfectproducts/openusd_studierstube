"""A small live viewer of the twin: an ovui window, rendered with ovrtx, fed by public events.

It is one more consumer of the star: it subscribes to a stream of public events
(the reference sample's service, or the dashboard's history player), colours each
printer's status light the way view.json says, and shows the latest values next
to the picture. Drag the history player's slider, and the printers follow.

    # the viewer has its own environment (ovui and ovrtx), see ovui_viewer/README.md
    .venv-viewer/Scripts/python ovui_viewer/viewer.py checkpoints/17/twin.usda --state .runtime/history

How it is built (the omniverse-realtime-viewer recipe for a local ovui viewer):

* ovrtx renders the stage. The viewer opens a small root layer that sublayers the
  twin and adds its own render products, one per camera of the room; the twin's
  files are never changed.
* The status lights change through live attribute writes (primvars:displayColor),
  not by editing USD: the renderer picks them up on the next frame.
* No OpenUSD in this process: ovrtx brings its own USD build. The binding index
  (which prim carries which source ID) comes from scripts/binding_index.py, run
  once in the example's own environment.
* One loop owns everything: it applies the stream's packets, writes the colours,
  moves the camera, steps the renderer and hands the frame to ovui.
* You look through a viewer camera that starts where the room's camera is. Drag
  with the left mouse button to orbit around the printers, with the middle button
  to pan, with the right button or the wheel to zoom. The mouse callbacks only
  queue what you did; the loop moves the camera with a live transform write.
* The room is lit for a darker look, so the viewer adds a dome light of its own,
  in its root layer, with an environment texture (by default the one that ships
  with ovrtx). The light slider changes its intensity with a live write.

The standalone renderer calls used here (open_usd_from_string, write_array_attribute)
are deprecated in ovrtx in favour of OVStage; they still work and keep this viewer small.
"""
import argparse
import asyncio
import json
import math
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

os.environ.setdefault("OVRTX_SKIP_USD_CHECK", "1")  # before ovrtx is imported

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "scripts"))
import eventlib  # noqa: E402  (standard library only: no OpenUSD in this process)
import numpy as np  # noqa: E402
from ovrtx import Device, PrimMode, Renderer, RendererConfig, Semantic  # noqa: E402
import omni.ui as ui  # noqa: E402  (after ovrtx)

WIDTH, HEIGHT = 1280, 880  # render resolution; the window scales the picture
SETTLE_FRAMES = 24         # frames to render after a change, then the renderer rests
EXPOSURE = 0.0             # default brightening of the shown frame, in stops
LIGHT = 1000.0             # default intensity of the viewer's dome light


def default_environment():
    """The environment texture that ships with ovrtx (OpenUSD's default dome texture), if it is there."""
    import ovrtx
    hdr = Path(ovrtx.__file__).parent / "bin/plugins/usd/hdx/resources/textures/StinsonBeach.hdr"
    return hdr if hdr.exists() else None


def brighten(stops):
    """A lookup table that brightens an sRGB frame by some stops, in linear light."""
    linear = (np.arange(256) / 255.0) ** 2.2 * 2.0 ** stops
    return (np.clip(linear, 0.0, 1.0) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8)


# --------------------------------------------------------------------------
# The twin: which prims exist, and what the stream says about them
# --------------------------------------------------------------------------
def binding_index(stage):
    """Ask scripts/binding_index.py (example environment, with OpenUSD) for keys, lights and cameras."""
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    uv = shutil.which("uv")
    python = HERE / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    command = ([uv, "run", "scripts/binding_index.py"] if uv else [str(python), "scripts/binding_index.py"])
    done = subprocess.run(command + [str(Path(stage).resolve())], cwd=HERE, env=env,
                          capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


class Twin:
    """The latest state per binding key, from snapshots and events, and the colours it implies."""

    def __init__(self, index):
        self.prims = {(b["system"], b["id"]): b["paths"] for b in index["bindings"]}
        self.lights = index["lights"]  # prim path -> {"path": light path, "authored": colours}
        self.view, self.latest = {}, {}
        self.moment, self.status = None, "connecting"

    def apply(self, packet):
        if packet["kind"] == "snapshot":  # the complete state: start over
            self.view = packet.get("view") or self.view
            self.latest, self.moment = {}, None
            for event in packet["events"]:
                self.add(event)
        elif packet["kind"] == "event":
            self.add(packet["event"])

    def add(self, event):
        system, source_id, observed, values, alarms = eventlib.decode_event(event)
        texts = eventlib.event_attributes(event)
        metrics = self.latest.setdefault((system, source_id), {})
        for metric, (value, unit) in values.items():
            metrics[metric] = {"value": value, "unit": unit, "alarm": alarms.get(metric),
                               "texts": texts.get(metric, {}), "time": observed}
        self.moment = max(self.moment or observed, observed)

    def colors(self):
        """Status-light colour per light prim: from view.json and the latest reading, else as authored."""
        colors = {light["path"]: light["authored"] for light in self.lights.values()}
        for entry in self.view.get("scene", []):
            spec, key = entry.get("display_color"), (entry["source"], entry["id"])
            reading = self.latest.get(key, {}).get(spec.get("metric")) if spec else None
            if reading is None:
                continue
            rgb = eventlib.status_color(spec, reading["value"], reading["alarm"])
            for path in self.prims.get(key, []):
                if path in self.lights:
                    colors[self.lights[path]["path"]] = [list(rgb)]
        return colors

    def printers(self):
        """One entry per bound prim: its keys and every metric any of its systems reported."""
        result = {}
        for key, paths in self.prims.items():
            for path in paths:
                printer = result.setdefault(path, {"keys": [], "metrics": []})
                printer["keys"].append(key)
                printer["metrics"] += [(key, metric, reading) for metric, reading in sorted(self.latest.get(key, {}).items())]
        return dict(sorted(result.items()))


def follow(state, inbox):
    """Read the stream on a thread; reconnect when it ends. A new connection starts with a snapshot."""
    while True:
        try:
            inbox.put(("status", f"following {Path(state).as_posix()}"))
            for packet in eventlib.stream_packets(state):
                if packet is not None:  # None: heartbeat
                    inbox.put(("packet", packet))
        except (OSError, ValueError) as error:
            inbox.put(("status", f"no stream at {Path(state).as_posix()} ({type(error).__name__}), retrying"))
        time.sleep(2)


# --------------------------------------------------------------------------
# The camera you move: orbit, pan and zoom around a point in front of it
# --------------------------------------------------------------------------
class Orbit:
    """A camera pose as target, distance, yaw and pitch, Z up; starts as the authored camera."""

    def __init__(self, matrix, pivot):
        self.start, self.pivot = np.array(matrix, dtype=np.float64), np.array(pivot, dtype=np.float64)
        self.reset()

    def reset(self):
        eye, forward = self.start[3, :3], -self.start[2, :3] / np.linalg.norm(self.start[2, :3])
        # orbit around the point in front of the camera that is as far away as the printers
        self.distance = max(float(np.dot(self.pivot - eye, forward)), 1.0)
        self.target = eye + forward * self.distance
        self.yaw = math.atan2(forward[1], forward[0])
        self.pitch = math.asin(max(-1.0, min(1.0, forward[2])))

    def basis(self):
        forward = np.array([math.cos(self.pitch) * math.cos(self.yaw),
                            math.cos(self.pitch) * math.sin(self.yaw), math.sin(self.pitch)])
        right = np.cross(forward, [0.0, 0.0, 1.0])
        right /= np.linalg.norm(right)
        return forward, right, np.cross(right, forward)

    def matrix(self):
        """Row-major, as ovrtx reads it: right, up, -forward, eye."""
        forward, right, up = self.basis()
        m = np.eye(4, dtype=np.float64)
        m[0, :3], m[1, :3], m[2, :3] = right, up, -forward
        m[3, :3] = self.target - forward * self.distance
        return m

    def orbit(self, dx, dy):  # pixels; drag right: the camera goes left around the target
        self.yaw -= dx * 0.005
        self.pitch = max(-1.5, min(1.5, self.pitch - dy * 0.005))

    def pan(self, dx, dy):
        _, right, up = self.basis()
        self.target += (-right * dx + up * dy) * self.distance * 0.0015

    def zoom(self, steps):  # positive: closer
        self.distance = max(0.3, min(200.0, self.distance * math.exp(-steps)))


# --------------------------------------------------------------------------
# Rendering: a root layer around the twin, one viewer camera and render product per room camera
# --------------------------------------------------------------------------
def usd_matrix(m):
    return "(" + ", ".join("(" + ", ".join(repr(float(v)) for v in row) + ")" for row in m) + ")"


def root_layer(stage, cameras, environment=None, light=LIGHT):
    texture = ("\n        asset inputs:texture:file = @" + Path(environment).resolve().as_posix() + "@"
               '\n        token inputs:texture:format = "latlong"') if environment else ""
    products = "".join(f"""
    def Camera "Nav{i}"
    {{
        float focalLength = {camera['focalLength']}
        float horizontalAperture = {camera['horizontalAperture']}
        float verticalAperture = {camera['verticalAperture']}
        float2 clippingRange = ({camera['clippingRange'][0]}, {camera['clippingRange'][1]})
        matrix4d xformOp:transform = {usd_matrix(camera['matrix'])}
        uniform token[] xformOpOrder = ["xformOp:transform"]
    }}

    def RenderProduct "Camera{i}"
    {{
        rel camera = </Viewer/Nav{i}>
        rel orderedVars = [</Viewer/Vars/LdrColor>]
        uniform int2 resolution = ({WIDTH}, {HEIGHT})
    }}
""" for i, camera in enumerate(cameras))
    targets = ", ".join(f"</Viewer/Camera{i}>" for i in range(len(cameras)))
    return f"""#usda 1.0
(
    subLayers = [
        @{Path(stage).resolve().as_posix()}@
    ]
)

def Scope "Viewer"
{{
    def DomeLight "Environment"
    {{
        float inputs:intensity = {light}
        uniform token inputs:poleAxis = "Z"{texture}
    }}
{products}
    def Scope "Vars"
    {{
        def RenderVar "LdrColor"
        {{
            uniform string sourceName = "LdrColor"
        }}
    }}

    def RenderSettings "Settings"
    {{
        rel products = [{targets}]
    }}
}}
"""


class View3D:
    def __init__(self, stage, cameras, pivot, environment=None, light=LIGHT):
        self.renderer = Renderer(config=RendererConfig(sync_mode=True))
        self.renderer.open_usd_from_string(root_layer(stage, cameras, environment, light))
        self.orbits = [Orbit(camera["matrix"], pivot) for camera in cameras]
        self.active = 0
        self.written = {}

    @property
    def product(self):
        return f"/Viewer/Camera{self.active}"

    def set_light(self, intensity):
        """The viewer's own dome light: a live write, like the colours."""
        self.renderer.write_attribute(["/Viewer/Environment"], "inputs:intensity",
                                      np.array([intensity], dtype=np.float32))

    def move_camera(self):
        """Write the active viewer camera's pose: a live write, the stage is not edited."""
        m = self.orbits[self.active].matrix()
        if np.isfinite(m).all():
            self.renderer.write_attribute([f"/Viewer/Nav{self.active}"], "omni:xform", m.reshape(1, 4, 4),
                                          semantic=Semantic.XFORM_MAT4x4, prim_mode=PrimMode.CREATE_NEW)

    def write_colors(self, colors):
        changed = {path: rgb for path, rgb in colors.items() if self.written.get(path) != rgb}
        if changed:
            self.renderer.write_array_attribute(list(changed), "primvars:displayColor",
                                                [np.array(rgb, dtype=np.float32) for rgb in changed.values()])
            self.written.update(changed)
        return bool(changed)

    def frame(self):
        pixels = None
        products = self.renderer.step(render_products={self.product}, delta_time=1 / 30)
        for frame in products[self.product].frames:
            with frame.render_vars["LdrColor"].map(device=Device.CPU) as rv:
                pixels = np.ascontiguousarray(np.from_dlpack(rv))  # copied while mapped
        return pixels


# --------------------------------------------------------------------------
# The window: picture on the left, printers on the right
# --------------------------------------------------------------------------
GREEN, RED, GREY, INK, MUTED = ui.color("#16a34a"), ui.color("#dc2626"), ui.color("#9ca3af"), ui.color("#1f2937"), ui.color("#6b7280")


class Window:
    def __init__(self, twin, view3d, cameras, title, light=LIGHT):
        self.twin, self.view3d = twin, view3d
        self.intents, self.drag = [], None  # what the mouse did, for the loop; the button held and where
        self.provider = ui.ByteImageProvider()
        self.window = ui.Window(title, width=1600, height=900, fill_app_window=True,
                                flags=ui.WINDOW_FLAGS_NO_TITLE_BAR)
        self.window.frame.set_style({"Window": {"background_color": ui.color("#f4f6f8")},
                                     "Label": {"color": INK, "font_size": 15}})
        with self.window.frame:
            with ui.VStack(spacing=0):
                with ui.ZStack(height=46):
                    ui.Rectangle(style={"background_color": ui.color("#111827")})
                    with ui.HStack(spacing=12):
                        ui.Spacer(width=14)
                        ui.Label(title, width=0, style={"color": ui.color("#ffffff"), "font_size": 20})
                        self.header = ui.Label("", style={"color": ui.color("#9ca3af"), "font_size": 14})
                        ui.Label("camera", width=0, style={"color": ui.color("#9ca3af"), "font_size": 14})
                        names = [c["path"].split("/")[-2] if c["path"].split("/")[-1].startswith("Camera")
                                 else c["path"].split("/")[-1] for c in cameras]
                        self.camera = ui.ComboBox(0, *names, width=200, height=26)
                        self.camera.model.add_item_changed_fn(lambda model, item: self.pick_camera())
                        ui.Label("light", width=0, style={"color": ui.color("#9ca3af"), "font_size": 14})
                        self.light = ui.FloatSlider(min=0.0, max=5000.0, step=50.0, width=140, height=26)
                        self.light.model.set_value(light)
                        self.light.model.add_value_changed_fn(lambda model: self.intents.append(("light", model.as_float, 0)))
                        ui.Label("brightness", width=0, style={"color": ui.color("#9ca3af"), "font_size": 14})
                        self.exposure = ui.FloatSlider(min=-1.0, max=3.0, step=0.1, width=140, height=26)
                        self.exposure.model.set_value(EXPOSURE)
                        self.exposure.model.add_value_changed_fn(lambda model: self.intents.append(("exposure", model.as_float, 0)))
                        ui.Button("reset view", width=90, height=26, clicked_fn=lambda: self.intents.append(("reset", 0, 0)))
                        ui.Spacer(width=14)
                with ui.HStack(spacing=0):
                    with ui.ZStack(width=ui.Fraction(1)):
                        ui.Rectangle(style={"background_color": ui.color("#0b0f14")})
                        ui.ImageWithProvider(self.provider, fill_policy=ui.IwpFillPolicy.IWP_PRESERVE_ASPECT_FIT)
                        ui.Label("left drag: orbit  ·  middle drag: pan  ·  right drag or wheel: zoom",
                                 alignment=ui.Alignment.CENTER_BOTTOM, style={"color": ui.color("#9ca3af"), "font_size": 13})
                        self.hit = ui.Rectangle(style={"background_color": 0x00000000})  # catches the mouse
                        self.hit.opaque_for_mouse_events = True
                        self.hit.set_mouse_pressed_fn(self.mouse_pressed)
                        self.hit.set_mouse_moved_fn(self.mouse_moved)
                        self.hit.set_mouse_released_fn(self.mouse_released)
                        self.hit.set_mouse_wheel_fn(self.mouse_wheel)
                    with ui.ScrollingFrame(width=ui.Pixel(360)):
                        self.sidebar = ui.Frame(build_fn=self.build_sidebar)

    def pick_camera(self):
        self.intents.append(("camera", self.camera.model.get_item_value_model().as_int, 0))

    # ovui buttons: 0 left, 1 right, 2 middle. The callbacks only queue intents.
    MODES = {0: "orbit", 1: "zoom", 2: "pan"}

    def mouse_pressed(self, x, y, button, *_):
        if button in self.MODES:
            self.drag = (self.MODES[button], x, y)

    def mouse_moved(self, x, y, *_):
        if self.drag:
            mode, x0, y0 = self.drag
            if mode == "zoom":
                self.intents.append(("zoom", -(y - y0) * 0.005, 0))  # drag up: closer
            else:
                self.intents.append((mode, x - x0, y - y0))
            self.drag = (mode, x, y)

    def mouse_released(self, *_):
        self.drag = None

    def mouse_wheel(self, x, y, *_):
        self.intents.append(("zoom", y * 0.1, 0))  # wheel up: closer

    def present(self, pixels, lut):
        """Hand a frame to ovui, brightened in this step only: the renderer and the stage are untouched."""
        shown = pixels.copy()
        shown[..., :3] = lut[pixels[..., :3]]
        self.provider.set_data_array(shown, [shown.shape[1], shown.shape[0]])

    def refresh(self):
        moment = self.twin.moment or "no readings yet"
        self.header.text = f"{self.twin.status}  ·  {moment}"
        self.sidebar.rebuild()

    def build_sidebar(self):
        colors = self.twin.colors()
        with ui.VStack(spacing=10, height=0):
            ui.Spacer(height=4)
            for path, printer in self.twin.printers().items():
                light = self.twin.lights.get(path, {}).get("path")
                alarm = any(reading["alarm"] for _, _, reading in printer["metrics"])
                with ui.ZStack(height=0):
                    ui.Rectangle(style={"background_color": ui.color("#ffffff"), "border_radius": 8,
                                        "border_width": 2, "border_color": RED if alarm else ui.color("#e5e7eb")})
                    with ui.VStack(spacing=4, height=0):
                        ui.Spacer(height=6)
                        with ui.HStack(height=26, spacing=8):
                            ui.Spacer(width=8)
                            if light:
                                r, g, b = colors[light][0]
                                ui.Circle(width=18, height=18, radius=8, style={"background_color": ui.color(r, g, b)})
                            ui.Label(path.split("/")[-1], style={"font_size": 19})
                        ui.Label("   " + "  ·  ".join(f"{s} {i}" for s, i in printer["keys"]), height=18,
                                 style={"color": MUTED, "font_size": 12})
                        if not printer["metrics"]:
                            ui.Label("   no live data", height=22, style={"color": GREY})
                        for (system, _), metric, reading in printer["metrics"]:
                            self.metric_row(metric, reading)
                        ui.Spacer(height=8)
            ui.Label("Colours and alarms come from the edge's events and view.json; this viewer decides nothing.",
                     word_wrap=True, height=40, style={"color": MUTED, "font_size": 12})

    def metric_row(self, metric, reading):
        display = next((d for d in self.twin.view.get("displays", []) if d.get("metric") == metric), {})
        decimals = display.get("decimals", 1)
        value = "–" if reading["value"] is None else f"{reading['value']:.{decimals}f} {reading['unit']}"
        badge, tone = {True: ("ALARM", RED), False: ("ok", GREEN), None: ("", GREY)}[reading["alarm"]]
        with ui.HStack(height=24, spacing=6):
            ui.Spacer(width=12)
            ui.Label(display.get("title", metric), width=170, style={"color": MUTED, "font_size": 14})
            ui.Label(value, width=100, style={"font_size": 16})
            ui.Label(badge, style={"color": tone, "font_size": 13})
        if reading["texts"]:  # verbatim, as the source wrote them
            ui.Label("      " + "  ·  ".join(f"{k} {v}" for k, v in reading["texts"].items()), height=18,
                     style={"color": INK, "font_size": 13})


# --------------------------------------------------------------------------
async def run(window, twin, view3d, inbox, duration):
    """The one loop: apply packets, write colours, render, present."""
    deadline = time.monotonic() + duration if duration else None
    settle, pixels, lut = SETTLE_FRAMES, None, brighten(EXPOSURE)
    while window.window.visible and (deadline is None or time.monotonic() < deadline):
        changed = False
        while True:
            try:
                kind, item = inbox.get_nowait()
            except queue.Empty:
                break
            if kind == "status":
                twin.status = item
            else:
                twin.apply(item)
            changed = True
        if changed:
            view3d.write_colors(twin.colors())
            window.refresh()
            settle = SETTLE_FRAMES
        intents, window.intents = window.intents, []
        moved = False
        for op, a, b in intents:
            orbit = view3d.orbits[view3d.active]
            moved = moved or op not in ("exposure", "light")
            if op == "light":
                view3d.set_light(a)
                settle = SETTLE_FRAMES
            elif op == "exposure":  # only the presentation changes: show the last frame again
                lut = brighten(a)
                if pixels is not None:
                    window.present(pixels, lut)
            elif op == "camera":
                view3d.active = a
            elif op == "reset":
                orbit.reset()
            elif op == "zoom":
                orbit.zoom(a)
            else:
                getattr(orbit, op)(a, b)
        if moved:
            view3d.move_camera()
            settle = SETTLE_FRAMES
        if settle > 0:  # a static scene needs only a few frames to settle
            frame = view3d.frame()
            if frame is not None:
                pixels = frame
                window.present(pixels, lut)
            settle -= 1
        await ui.next_frame()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stage", help="the twin, e.g. checkpoints/17/twin.usda")
    p.add_argument("--state", required=True, help="--state folder of the service or the history player (its client.json)")
    p.add_argument("--title", default="Print shop · live twin")
    p.add_argument("--environment", default="default",
                   help="environment texture for the viewer's dome light (.hdr/.exr); 'none' for a plain dome")
    p.add_argument("--light", type=float, default=LIGHT, help=f"intensity of the viewer's dome light (default {LIGHT:g})")
    p.add_argument("--duration", type=float, default=0, help="close after this many seconds (for tests)")
    a = p.parse_args()
    print("reading the binding index ...")
    index = binding_index(a.stage)
    cameras = index["cameras"] or sys.exit("the stage has no camera to look through")
    twin = Twin(index)
    print(f"{len(twin.prims)} binding keys, {len(twin.lights)} status lights, "
          f"cameras: {', '.join(c['path'] for c in cameras)}")
    print("opening the stage in ovrtx (the first frame can take a while) ...")
    environment = {"default": default_environment(), "none": None}.get(a.environment, a.environment)
    print(f"dome light {a.light:g}, environment: {environment or 'none'}")
    view3d = View3D(a.stage, cameras, index["pivot"], environment, a.light)
    inbox = queue.Queue()
    threading.Thread(target=follow, args=(a.state, inbox), daemon=True).start()
    ui.init(a.title, width=1600, height=900, max_fps=30)
    window = Window(twin, view3d, cameras, a.title, a.light)
    window.refresh()
    try:
        ui.run(run(window, twin, view3d, inbox, a.duration))
    finally:
        ui.shutdown()


if __name__ == "__main__":
    main()
