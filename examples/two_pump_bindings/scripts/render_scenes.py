"""Render the tutorial scene with a local ovrtx render service.

The scene files stay untouched. A small rig layer (lights, floor, cameras) is written to
render/rig.usda; each moment of the pump trip is exported by the repository's USD client
code (live values + colors), then composed with the rig and sent to the render service
(see examples/ovrtx_render_service: POST /render, poll, GET result).

    uv run scripts/render_scenes.py --repo <two-pump-bindings> --url http://127.0.0.1:8000

Writes PNGs to docs/examples/two_pump_bindings/img/render_*.png.
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from pxr import Gf, Sdf, Usd, UsdGeom, UsdLux

HERE = Path(__file__).resolve().parent.parent
RIG = HERE / "render" / "rig.usda"
WORK = HERE / "out" / "render"
IMG = HERE.parent.parent / "docs" / "examples" / "two_pump_bindings" / "img"

# name: (eye, target)  -- Z-up, meters; the hall spans x = -7.5 (chiller) .. 40.6 (CDU)
CAMERAS = {
    "Loop": ((-3.2, -5.2, 3.0), (0.6, 0.6, 0.3)),
    "Pumps": ((3.2, -2.6, 2.2), (0.0, 0.75, 0.55)),
    "CDU": ((43.6, -3.4, 2.6), (40.6, 0.0, 0.3)),
    "Overview": ((16.0, -34.0, 19.0), (16.5, -1.5, 0.0)),
}

# (output name, moment: None = static scene or CSV time, camera)
SHOTS = [
    ("render_05_loop", None, "Loop"),
    ("render_10_t150_loop", 150, "Loop"),
    ("render_10_t190_loop", 190, "Loop"),
    ("render_10_t300_loop", 300, "Loop"),
    ("render_10_t150_cdu", 150, "CDU"),
    ("render_10_t190_cdu", 190, "CDU"),
    ("render_10_t190_pumps", 190, "Pumps"),
]


def write_rig():
    stage = Usd.Stage.CreateInMemory()
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    root = UsdGeom.Xform.Define(stage, "/Render")
    dome = UsdLux.DomeLight.Define(stage, "/Render/Lights/Dome")
    dome.CreateIntensityAttr(250.0)
    sun = UsdLux.DistantLight.Define(stage, "/Render/Lights/Sun")
    sun.CreateIntensityAttr(900.0)
    sun.CreateAngleAttr(1.0)
    UsdGeom.Xformable(sun).AddRotateXYZOp().Set(Gf.Vec3f(40.0, 10.0, 30.0))
    floor = UsdGeom.Mesh.Define(stage, "/Render/Floor")
    floor.CreatePointsAttr([(-15, -15, 0), (50, -15, 0), (50, 12, 0), (-15, 12, 0)])
    floor.CreateFaceVertexCountsAttr([4])
    floor.CreateFaceVertexIndicesAttr([0, 1, 2, 3])
    floor.CreateExtentAttr([(-15, -15, 0), (50, 12, 0)])
    floor.CreateDisplayColorAttr([(0.32, 0.34, 0.37)])
    for name, (eye, target) in CAMERAS.items():
        cam = UsdGeom.Camera.Define(stage, f"/Render/Cameras/{name}")
        cam.CreateFocalLengthAttr(24.0)
        cam.CreateHorizontalApertureAttr(36.0)
        cam.CreateVerticalApertureAttr(20.25)
        cam.CreateClippingRangeAttr(Gf.Vec2f(0.05, 500.0))
        view = Gf.Matrix4d().SetLookAt(Gf.Vec3d(*eye), Gf.Vec3d(*target), Gf.Vec3d(0, 0, 1))
        UsdGeom.Xformable(cam).AddTransformOp().Set(view.GetInverse())
    stage.SetDefaultPrim(root.GetPrim())
    RIG.parent.mkdir(exist_ok=True)
    text = stage.GetRootLayer().ExportToString().replace(
        "#usda 1.0\n(\n", '#usda 1.0\n(\n    "Render rig for the two-pump tutorial: lights, a floor and cameras. Not part of the plant scene."\n', 1)
    RIG.write_text(text, encoding="utf-8", newline="\n")


def compose(name, moment, repo):
    """A tiny root: (live state) + rig + the tutorial scene. Absolute paths: the service may run elsewhere."""
    folder = WORK / (f"t{moment}" if moment is not None else "static")
    folder.mkdir(parents=True, exist_ok=True)
    stage = HERE / "checkpoints" / "10" / "two_pump_bindings.usda"
    if moment is not None and not (folder / "live_view.usda").exists():
        subprocess.run([sys.executable, str(HERE / "scripts/pipeline.py"), "--repo", str(repo), "usd",
                        "--t", str(moment), "--stage", str(stage), "--export", str(folder)],
                       check=True, capture_output=True, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    scene = folder / "scene.usda"
    layer = Sdf.Layer.CreateNew(str(scene)) if not scene.exists() else Sdf.Layer.FindOrOpen(str(scene))
    layer.subLayerPaths.clear()
    for path in [RIG] + ([folder / "live_view.usda"] if moment is not None else [stage]):
        layer.subLayerPaths.append(path.resolve().as_posix())
    layer.Save()
    return scene.resolve()


def call(method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method,
                                     headers={"Content-Type": "application/json"} if data else {})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def render(base, usd, camera, width, height, timeout=900):
    job = json.loads(call("POST", f"{base}/render", {"usd_path": str(usd), "camera_path": camera,
                                                     "width": width, "height": height,
                                                     "force_reload": True}))["job_id"]
    deadline = time.monotonic() + timeout
    while True:
        info = json.loads(call("GET", f"{base}/jobs/{job}"))
        if info["status"] in ("done", "failed", "cancelled"):
            break
        if time.monotonic() > deadline:
            raise TimeoutError(f"job {job} still {info['status']}")
        time.sleep(0.5)
    if info["status"] != "done":
        raise RuntimeError(f"job {job} {info['status']}: {info.get('error')}")
    return call("GET", f"{base}/jobs/{job}/result")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", default=os.environ.get("TWO_PUMP_REPO"))
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--only", action="append", help="render only these output names")
    a = parser.parse_args()
    if not a.repo:
        sys.exit("Pass --repo or set TWO_PUMP_REPO")
    print(json.loads(call("GET", a.url.rstrip("/") + "/health")))
    write_rig()
    IMG.mkdir(parents=True, exist_ok=True)
    for name, moment, camera in SHOTS:
        if a.only and name not in a.only:
            continue
        scene = compose(name, moment, Path(a.repo).resolve())
        started = time.monotonic()
        png = render(a.url.rstrip("/"), scene, f"/Render/Cameras/{camera}", a.width, a.height)
        (IMG / f"{name}.png").write_bytes(png)
        print(f"{name}.png  {camera:<8} t={moment}  {len(png) // 1024} KiB  {time.monotonic() - started:.1f} s", flush=True)


if __name__ == "__main__":
    main()
