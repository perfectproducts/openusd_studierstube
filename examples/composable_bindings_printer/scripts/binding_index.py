"""Print a stage's binding index and cameras as JSON, for clients that don't load OpenUSD themselves.

The ovui viewer (ovui_viewer/viewer.py) renders with ovrtx, which brings its own
USD build, so it keeps pxr out of its process (the realtime-viewer rule). It runs
this script once, in the example's own environment, and gets:

* bindings: every (source system, source ID) key and the prims that carry it,
  built by twinlib.build_index from the composed assetInfo.sourceIds (chapter 08);
* lights: each bound prim's StatusLight and its authored displayColor, so that a
  client can put the authored colour back when a binding has no live data;
* cameras: the stage's cameras with their world transform and lens, for a camera
  picker and a navigable viewer camera that starts where the authored one is;
* pivot: the centre of the bound prims, for the viewer's orbit;
* up_axis: the stage's up axis.

    uv run scripts/binding_index.py checkpoints/17/twin.usda
"""
import json
import sys
from pathlib import Path

from pxr import Usd, UsdGeom

sys.path.insert(0, str(Path(__file__).resolve().parent))
import twinlib  # noqa: E402


def describe(stage_path):
    stage = twinlib.open_stage(stage_path)
    index, problems = twinlib.build_index(stage)
    lights = {}
    for paths in index.values():
        for path in paths:
            light = stage.GetPrimAtPath(path).GetChild("StatusLight")
            color = light.GetAttribute("primvars:displayColor").Get() if light else None
            if color:
                lights[str(path)] = {"path": str(light.GetPath()), "authored": [list(map(float, c)) for c in color]}
    stage.Load()  # the cameras are in the room, which open_stage leaves unloaded
    cameras = [camera(p) for p in stage.Traverse() if p.IsA(UsdGeom.Camera)]
    bounds = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render])
    centres = [bounds.ComputeWorldBound(stage.GetPrimAtPath(path)).ComputeAlignedRange().GetMidpoint()
               for paths in index.values() for path in paths]
    pivot = [sum(c[i] for c in centres) / len(centres) for i in range(3)] if centres else [0.0, 0.0, 0.0]
    return {"bindings": [{"system": system, "id": source_id, "paths": [str(p) for p in paths]}
                         for (system, source_id), paths in sorted(index.items())],
            "lights": lights, "cameras": cameras, "pivot": pivot,
            "up_axis": UsdGeom.GetStageUpAxis(stage), "problems": [str(p) for p in problems]}


def camera(prim):
    """A camera's path, world matrix (row-major, as USD writes it) and lens."""
    lens = UsdGeom.Camera(prim)
    matrix = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
    return {"path": str(prim.GetPath()),
            "matrix": [[float(matrix[r][c]) for c in range(4)] for r in range(4)],
            "focalLength": float(lens.GetFocalLengthAttr().Get()),
            "horizontalAperture": float(lens.GetHorizontalApertureAttr().Get()),
            "verticalAperture": float(lens.GetVerticalApertureAttr().Get()),
            "clippingRange": list(map(float, lens.GetClippingRangeAttr().Get()))}


if __name__ == "__main__":
    print(json.dumps(describe(sys.argv[1]), indent=2))
