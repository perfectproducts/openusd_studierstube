"""Inspect the cooling-loop scene: tree, composed identities, who contributed what.

    uv run scripts/inspect_scene.py checkpoints/02/AIF_Hall1.usda --tree 5
    uv run scripts/inspect_scene.py checkpoints/05/two_pump_bindings.usda --ids
    uv run scripts/inspect_scene.py checkpoints/05/two_pump_bindings.usda --stack /AIF/Hall1/FWS/Loop1/P_101
    uv run scripts/inspect_scene.py checkpoints/05/two_pump_bindings.usda --ids --mute as_built.usda
"""
import argparse
from pathlib import Path

from pxr import Usd


def layer_name(layer):
    return Path(layer.realPath).name if layer.realPath else layer.identifier


def find_layer(stage, name):
    for layer in stage.GetUsedLayers():
        if layer.identifier.replace("\\", "/").endswith("/" + name):
            return layer.identifier
    raise SystemExit(f"no layer named {name}")


def print_tree(stage, depth):
    for prim in Usd.PrimRange(stage.GetPseudoRoot()):
        level = len(prim.GetPath().GetPrefixes())
        if prim.IsPseudoRoot() or level > depth:
            continue
        parts = [prim.GetTypeName() or "(over)", prim.GetName()]
        kind = Usd.ModelAPI(prim).GetKind()
        if kind:
            parts.append(f"kind={kind}")
        tag = prim.GetCustomDataByKey("aif:tag")
        if tag:
            parts.append(f"tag={tag}")
        keys = sorted(prim.GetAssetInfo().get("sourceIds", {}))
        if keys:
            parts.append("sourceIds: " + ", ".join(keys))
        print("    " * (level - 1) + "  ".join(parts))


def print_ids(stage):
    for prim in stage.Traverse():
        ids = prim.GetAssetInfo().get("sourceIds")
        if not ids:
            continue
        print(str(prim.GetPath()))
        for key, value in sorted(ids.items()):
            if isinstance(value, dict):
                kind = f"  ({value['kind']})" if "kind" in value else ""
                print(f"    {key:<13} {value.get('id')}{kind}")
            else:
                print(f"    {key:<13} {value}   <- a plain value, not a source system")


def print_stack(stage, path):
    prim = stage.GetPrimAtPath(path)
    print(f"{path}: specs strongest first, and the sourceIds keys each one authors")
    for spec in prim.GetPrimStack():
        info = spec.GetInfo("assetInfo") if spec.HasInfo("assetInfo") else {}
        keys = ", ".join(sorted(info.get("sourceIds", {}))) or "-"
        print(f"    {layer_name(spec.layer):<24} {spec.specifier.displayName:<6} sourceIds: {keys}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stage")
    parser.add_argument("--tree", type=int, metavar="DEPTH")
    parser.add_argument("--ids", action="store_true")
    parser.add_argument("--stack", metavar="PRIM")
    parser.add_argument("--mute", action="append", default=[], metavar="LAYER")
    a = parser.parse_args()
    stage = Usd.Stage.Open(a.stage)
    for name in a.mute:
        stage.MuteLayer(find_layer(stage, name))
        print(f"# muted {name}")
    for error in stage.GetCompositionErrors():
        print("composition error:", error)
    if a.tree is not None:
        print_tree(stage, a.tree)
    if a.ids:
        print_ids(stage)
    if a.stack:
        print_stack(stage, a.stack)


if __name__ == "__main__":
    main()
