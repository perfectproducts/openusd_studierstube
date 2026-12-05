"""Render the tutorial's pictures with an ovrtx render service.

From chapter 03 on, every checkpoint brings the shop-floor room in as a payload
(/World/Shopfloor/Environment), so a picture is just a chapter's stage seen
through one of the room's cameras. For chapter 18 a small render layer in
out/renders/ selects one representation for both printers; nothing in the
checkpoints is changed.

Needs the SimReady printer and the room's furniture, the live snapshots of
chapters 14 and 17 and of the simulated shift, and a render service
(POST /render, GET /jobs/{id}):

    uv run scripts/fetch_assets.py
    uv run scripts/capture_outputs.py          # writes out/ch14_snapshot, out/ch17_snapshot
    uv run scripts/render_chapters.py --url http://localhost:8000
"""
import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "out" / "renders"
IMG = HERE.parent.parent / "docs" / "examples" / "composable_bindings_printer" / "img"
ROOM = "/World/Shopfloor/Environment"
EYE = f"{ROOM}/Camera_human_eye/Camera_001"
OVERVIEW = f"{ROOM}/Camera_shopfloor/Camera"
PRINTERS = ("Printer_01", "Printer_02")

# picture name -> (stage, camera, representation for both printers or None)
PICTURES = {
    "render_03_shopfloor": ("checkpoints/03/shopfloor.usda", EYE, None),
    "render_14_status": ("out/ch14_snapshot/view.usda", EYE, None),
    "render_17_two_printers": ("out/ch17_snapshot/view.usda", EYE, None),
    "shopfloor_overview": ("out/ch17_snapshot/view.usda", OVERVIEW, None),
    "render_consumers_1430": ("out/shift_snapshot/view.usda", EYE, None),
    "render_18_detailed": ("checkpoints/18/twin.usda", EYE, "detailed"),
    "render_18_simplified": ("checkpoints/18/twin.usda", EYE, "simplified"),
    "render_18_simulation": ("checkpoints/18/twin.usda", EYE, "simulation"),
}


def variant_layer(name, target, representation):
    overs = "".join(f'''
        over "{p}" (
            variants = {{
                string representation = "{representation}"
            }}
        )
        {{
        }}
''' for p in PRINTERS)
    path = OUT / f"{name}.usda"
    path.write_text(f'''#usda 1.0
(
    doc = "Render layer: {target} with the {representation} representation. Written by scripts/render_chapters.py."
    metersPerUnit = 1
    upAxis = "Z"
    subLayers = [@{(HERE / target).as_posix()}@]
)

over "World"
{{
    over "Shopfloor"
    {{{overs}    }}
}}
''', encoding="utf-8")
    return path


def call(url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method="POST" if data else "GET",
                                     headers={"Content-Type": "application/json"} if data else {})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def render(url, usd, camera, target, width, height):
    job = json.loads(call(f"{url}/render", {"usd_path": usd.as_posix(), "camera_path": camera,
                                            "width": width, "height": height, "force_reload": True}))["job_id"]
    for _ in range(600):
        info = json.loads(call(f"{url}/jobs/{job}"))
        if info["status"] in ("done", "failed"):
            break
        time.sleep(1)
    if info["status"] != "done":
        sys.exit(f"{usd.name}: {info['status']} {info.get('error')}")
    target.write_bytes(call(f"{url}/jobs/{job}/result"))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--height", type=int, default=1100)
    parser.add_argument("names", nargs="*", help=f"pictures to render (default: all of {', '.join(PICTURES)})")
    args = parser.parse_args()
    if "vendor" not in (HERE / "assets/printer_detailed.usda").read_text(encoding="utf-8"):
        sys.exit("Switch to the SimReady printer first: uv run scripts/fetch_assets.py")
    OUT.mkdir(parents=True, exist_ok=True)
    for name in args.names or PICTURES:
        target, camera, representation = PICTURES[name]
        if not (HERE / target).exists():
            sys.exit(f"missing {target}: run scripts/capture_outputs.py first")
        usd = variant_layer(name, target, representation) if representation else HERE / target
        render(args.url.rstrip("/"), usd, camera, IMG / f"{name}.png", args.width, args.height)
        print("wrote", IMG / f"{name}.png")


if __name__ == "__main__":
    main()
