"""Inspect composed identities, mute layers and resolve source IDs (chapters 07-08).

    uv run scripts/inspect_bindings.py checkpoints/06/twin.usda
    uv run scripts/inspect_bindings.py checkpoints/06/twin.usda --mute erp_binding.usda
    uv run scripts/inspect_bindings.py checkpoints/06/twin.usda --stack /World/Shopfloor/Printer_01
    uv run scripts/inspect_bindings.py checkpoints/17/twin.usda --resolve print_farm PRN-02
"""
import argparse
import sys
from pathlib import Path

from pxr import Sdf, Usd, UsdGeom

sys.path.insert(0, str(Path(__file__).resolve().parent))
from twinlib import build_index, layer_by_name, open_stage, resolve  # noqa: E402


def describe(stage, path):
    prim = stage.GetPrimAtPath(path)
    info = prim.GetAssetInfo()
    print(f"{path}")
    print(f"  serialNumber : {info.get('serialNumber', '-')}")
    for system, entry in sorted(info.get("sourceIds", {}).items()):
        print(f"  sourceIds.{system:<12}: {entry.get('id')}")
    geometry = prim.GetChild("Geometry")
    if geometry:
        box = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "render"]).ComputeWorldBound(geometry)
        r = box.ComputeAlignedRange()
        print(f"  Geometry     : {len(list(Usd.PrimRange(geometry)))} prims, "
              f"bounds {tuple(round(v, 2) for v in r.GetMin())} .. {tuple(round(v, 2) for v in r.GetMax())}")
    if prim.GetVariantSets().HasVariantSet("representation"):
        print(f"  representation: {prim.GetVariantSet('representation').GetVariantSelection()}")


def prim_path_arg(stage, text):
    """Undo Git Bash's path conversion of a prim path argument.

    Git Bash rewrites `/World/Shopfloor/Printer_01` to `C:/Program Files/Git/World/Shopfloor/Printer_01`
    before Python sees it. If the argument is not a prim path, take the longest trailing
    `/...` part that names a prim on the stage.
    """
    if text.startswith("/"):
        return text
    parts = text.replace("\\", "/").split("/")
    for i in range(1, len(parts)):
        candidate = "/" + "/".join(parts[i:])
        if Sdf.Path.IsValidPathString(candidate) and stage.GetPrimAtPath(candidate):
            return candidate
    sys.exit(f"not a prim path: {text!r} (in Git Bash, prefix the command with MSYS_NO_PATHCONV=1)")


def print_tree(stage, depth):
    root = stage.GetPseudoRoot()
    # the default predicate would hide unloaded payload prims; we want to see them
    for prim in Usd.PrimRange(root, Usd.PrimIsActive & Usd.PrimIsDefined & ~Usd.PrimIsAbstract):
        level = len(prim.GetPath().GetPrefixes())
        if prim == root or level > depth:
            continue
        kind = Usd.ModelAPI(prim).GetKind()
        info = prim.GetAssetInfo()
        details = []
        if kind:
            details.append(f"kind={kind}")
        if prim.HasAuthoredPayloads() and not prim.IsLoaded():
            details.append("(payload, not loaded)")
        if info.get("serialNumber"):
            details.append(f"serialNumber={info['serialNumber']}")
        for system, entry in sorted(info.get("sourceIds", {}).items()):
            details.append(f"sourceIds.{system}.id={entry.get('id')}")
        for vset in prim.GetVariantSets().GetNames():
            details.append(f"{{{vset}={prim.GetVariantSet(vset).GetVariantSelection()}}}")
        print(f"{'    ' * (level - 1)}{prim.GetTypeName() or 'over'} {prim.GetName()}  {'  '.join(details)}".rstrip())


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stage")
    p.add_argument("--mute", action="append", default=[], help="layer file name to mute (repeatable)")
    p.add_argument("--stack", help="print the prim stack (strongest first) for this path")
    p.add_argument("--resolve", nargs=2, metavar=("SYSTEM", "ID"))
    p.add_argument("--tree", type=int, metavar="DEPTH", help="print the composed prim tree to this depth")
    a = p.parse_args()

    stage = open_stage(a.stage)
    for name in a.mute:
        identifier = layer_by_name(stage, name)  # MuteLayer needs the resolved identifier
        stage.MuteLayer(identifier)
        print(f"muted {identifier}")
    for error in stage.GetCompositionErrors():
        print("composition error:", error)

    if a.tree is not None:
        print_tree(stage, a.tree)
        return
    index, problems = build_index(stage)
    for path in sorted({p for paths in index.values() for p in paths} or
                       [p.GetPath() for p in stage.Traverse() if p.GetAssetInfoByKey("serialNumber")]):
        describe(stage, path)
    print("index:")
    for key, paths in sorted(index.items()):
        print(f"  {key} -> {[str(p) for p in paths]}")
    for problem in problems:
        print("problem:", problem)

    if a.stack:
        a.stack = prim_path_arg(stage, a.stack)
        print(f"prim stack of {a.stack} (strongest first):")
        for spec in stage.GetPrimAtPath(a.stack).GetPrimStack():
            has_info = " assetInfo" if spec.HasInfo("assetInfo") else ""
            name = spec.layer.identifier.replace("\\", "/").split("/")[-1]
            print(f"  {name:<28} {spec.specifier.displayName:<11}{has_info}")
    if a.resolve:
        system, source_id = a.resolve
        hits = resolve(index, system, source_id)
        print(f"resolve ({system}, {source_id}) -> {[str(h) for h in hits] or 'UNMATCHED'}")


if __name__ == "__main__":
    main()
