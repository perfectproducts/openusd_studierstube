"""Chapter 13: read digital product passports kept as OpenUSD layers.

    uv run scripts/passport.py fields checkpoints/13/passport/instances/StratosGIGA2_2204744_SN-A1002.usda
    uv run scripts/passport.py join checkpoints/13/two_pump_bindings.usda --passports checkpoints/13/passport
    uv run scripts/passport.py rules checkpoints/13/passport

fields  every filled field of one passport: value, the layer the VALUE comes from, the layer
        its MEANING (semantic ID) comes from, and whether it is the unit's own or inherited
join    from the scene's live bindings to each pump's passport (via sourceIds.wilo_asset),
        and the carbon-footprint roll-up counted once per physical pump
rules   the design rules: templates hold no values, every filled field has a semantic ID
"""
import argparse
import sys
from pathlib import Path

from pxr import Sdf, Usd


def name(layer):
    return Path(layer.realPath).relative_to(ROOT).as_posix() if ROOT and layer.realPath else layer.identifier


ROOT = None


def meaning(attr):
    """Composed customData merges the template's semantics into the passport's attribute."""
    return attr.GetCustomDataByKey("aas") or {}


def semantics_layer(attr):
    for spec in attr.GetPropertyStack(Usd.TimeCode.Default()):
        if (spec.customData.get("aas") or {}).get("semanticId"):
            return spec.layer
    return None


def value_layer(attr):
    for spec in attr.GetPropertyStack(Usd.TimeCode.Default()):
        if spec.HasDefaultValue():
            return spec.layer
    return None


def fields(stage):
    root = stage.GetDefaultPrim()
    own = stage.GetRootLayer()
    for prim in Usd.PrimRange(root):
        for attr in prim.GetAuthoredAttributes():
            if not attr.GetName().startswith("aas:") or not attr.HasAuthoredValue():
                continue
            value = attr.Get()
            if isinstance(value, Sdf.AssetPath):
                value = value.path
            elif hasattr(value, "__len__") and not isinstance(value, str):
                value = list(value)
            source = value_layer(attr)
            yield {"path": f"{prim.GetPath().MakeRelativePath(root.GetPath())}/{attr.GetName()[4:]}",
                   "value": value, "unit": meaning(attr).get("unit"), "semanticId": meaning(attr).get("semanticId"),
                   "value_layer": source, "semantics_layer": semantics_layer(attr),
                   "provenance": "instance" if source == own else "type (inferred)"}


def index(folder):
    """globalAssetId -> serial passport layer (what a store or a resolver would index)."""
    found = {}
    for path in sorted(Path(folder).glob("instances/*.usda")):
        layer = Sdf.Layer.FindOrOpen(str(path))
        prim = layer.GetPrimAtPath("/" + layer.defaultPrim)
        aas = prim.customData.get("aas", {})
        found[aas.get("globalAssetId")] = path
    return found


def footprint(stage):
    """The unit's own PCF (a serial list item s*) wins; else the type's (t*), marked inferred."""
    pcfs = stage.GetDefaultPrim().GetPrimAtPath("CarbonFootprint/ProductCarbonFootprints")
    if not pcfs:
        return None, "none"
    own = [p for p in pcfs.GetChildren() if p.GetName().startswith("s")]
    inherited = [p for p in pcfs.GetChildren() if p.GetName().startswith("t")]
    for items, kind in ((own, "instance"), (inherited, "type (inferred)")):
        if items:
            return items[0].GetAttribute("aas:PcfCO2eq").Get(), kind
    return None, "none"


def short(layer):
    """'serial layer', 'type layer' or the template's number and name, for a compact table."""
    if layer is None:
        return "-"
    path = Path(layer.realPath)
    if path.parent.name == "templates":
        number, name = path.stem.split("_")[1].split("-")[0], path.stem.split("_", 2)[2]
        return f"IDTA {number} {name} template"
    return {"instances": "serial layer", "type": "type layer"}.get(path.parent.name, path.name)


def cmd_fields(a):
    global ROOT
    ROOT = Path(a.layer).resolve().parent.parent
    stage = Usd.Stage.Open(a.layer)
    if a.markdown:
        print("| Field | Value | Value from | Meaning from | Provenance |")
        print("|---|---|---|---|---|")
        for row in fields(stage):
            value = str(row["value"]) + (f" {row['unit']}" if row["unit"] else "")
            value = value.rsplit("/", 1)[-1] if value.startswith("https://") else value
            print(f"| `{row['path']}` | {value} | {short(row['value_layer'])} | {short(row['semantics_layer'])} "
                  f"| {row['provenance']} |")
        return
    print(f"{Path(a.layer).name}: {stage.GetDefaultPrim().GetCustomDataByKey('aas:globalAssetId')}\n")
    print(f"{'field':<70} {'value':<40} {'value from':<44} {'meaning from':<46} provenance")
    for row in fields(stage):
        value = str(row["value"]) + (f" {row['unit']}" if row["unit"] else "")
        value = value if len(value) <= 38 else value[:35] + "..."
        print(f"{row['path']:<70} {value:<40} {name(row['value_layer']):<44} "
              f"{name(row['semantics_layer']) if row['semantics_layer'] else '-':<46} {row['provenance']}")


def cmd_join(a):
    scene = Usd.Stage.Open(a.scene)
    passports = index(a.passports)
    entities = {}
    for prim in scene.Traverse():
        ids = prim.GetAssetInfo().get("sourceIds", {})
        bms, unit = ids.get("bms", {}).get("id"), ids.get("wilo_asset", {}).get("id")
        if bms and unit:
            entities.setdefault(bms, {"unit": unit, "paths": []})["paths"].append(str(prim.GetPath()))
    print(f"scene {Path(a.scene).name}: {len(entities)} pumps")
    strict, fallback, no_own, unresolved = 0.0, 0.0, [], []
    for bms, entity in sorted(entities.items()):
        layer = passports.get(entity["unit"])
        serial = entity["unit"].rsplit("/", 1)[-1]
        print(f"  {bms}  {serial}  placements {len(entity['paths'])}  ", end="")
        if layer is None:
            print("passport: UNRESOLVED (no passport for this unit)")
            unresolved.append(serial)
            continue
        value, kind = footprint(Usd.Stage.Open(str(layer)))
        print(f"passport: {layer.name}  PCF {value:g} kg CO2e ({kind})")
        fallback += value
        if kind == "instance":
            strict += value
        else:
            no_own.append(serial)
    gaps = [f"no own value: {', '.join(no_own)}"] * bool(no_own) + [f"unresolved: {', '.join(unresolved)}"] * bool(unresolved)
    print(f"carbon roll-up, own values only:    {strict:g} kg CO2e" + (f"  ({'; '.join(gaps)})" if gaps else ""))
    print(f"carbon roll-up, with type fallback: {fallback:g} kg CO2e"
          + (f"  (unresolved: {', '.join(unresolved)})" if unresolved else ""))


def cmd_rules(a):
    folder = Path(a.folder)
    ok = True
    for path in sorted(folder.glob("templates/*.usda")):
        layer = Sdf.Layer.FindOrOpen(str(path))
        values = []
        layer.Traverse(Sdf.Path.absoluteRootPath,
                       lambda p: values.append(p) if p.IsPropertyPath() and layer.GetAttributeAtPath(p)
                       and layer.GetAttributeAtPath(p).HasDefaultValue() else None)
        print(f"{'PASS' if not values else 'FAIL'} template {path.name}: no values"
              + (f" ({len(values)} found)" if values else ""))
        ok &= not values
    for path in sorted(folder.glob("instances/*.usda")):
        stage = Usd.Stage.Open(str(path))
        missing = [row["path"] for row in fields(stage) if not row["semanticId"]]
        print(f"{'PASS' if not missing else 'FAIL'} {path.name}: every filled field has a semantic ID"
              + (f" (missing: {missing})" if missing else ""))
        ok &= not missing
    return 0 if ok else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    f = sub.add_parser("fields")
    f.add_argument("layer")
    f.add_argument("--markdown", action="store_true", help="a compact Markdown table")
    j = sub.add_parser("join")
    j.add_argument("scene")
    j.add_argument("--passports", required=True)
    r = sub.add_parser("rules")
    r.add_argument("folder")
    a = parser.parse_args()
    return {"fields": cmd_fields, "join": cmd_join, "rules": cmd_rules}[a.command](a) or 0


if __name__ == "__main__":
    sys.exit(main())
