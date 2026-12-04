"""Automated checks for the checkpoints and for the tutorial's claims.

    uv run scripts/validate_examples.py                      # OpenUSD checks only
    uv run scripts/validate_examples.py --repo <two-pump-bindings>   # plus the live pipeline

The pipeline checks import the public repository's own modules (see pipeline.py).
"""
import argparse
import contextlib
import io
import os
import sys
from pathlib import Path

from pxr import Sdf, Usd, UsdUtils

HERE = Path(__file__).resolve().parent.parent
CP = HERE / "checkpoints"
sys.path.insert(0, str(HERE / "scripts"))
P101, P102 = "/AIF/Hall1/FWS/Loop1/P_101", "/AIF/Hall1/FWS/Loop1/P_102"
CDU, SYM, CHILLER = "/AIF/Hall1/WhiteSpace/Pod1/CDU_01", "/AIF/Schematics/FWS_PID/P_101_sym", "/AIF/Plant/Chiller_01"
TYPE = {"id": "https://id.example-wilo.com/type/2204744", "kind": "type"}


def unit(serial):
    return {"id": f"https://id.example-wilo.com/asset/2204744/{serial}", "kind": "instance"}


# Composed identities of perfectproducts/two-pump-bindings usd/two_pump_bindings_minimal.usda
EXPECTED = {
    P101: {"aif_location": {"id": "AIF-01/FWS/L1/P-101"}, "bms": {"id": "fws-bms:device/2101"}, "role": "physical",
           "wilo_asset": unit("SN-A1001"), "wilo_product": TYPE},
    P102: {"aif_location": {"id": "AIF-01/FWS/L1/P-102"}, "bms": {"id": "fws-bms:device/2102"}, "role": "physical",
           "wilo_asset": unit("SN-A1002"), "wilo_product": TYPE},
    CDU: {"aif_location": {"id": "AIF-01/WS/POD1/CDU-01"}, "bms": {"id": "fws-bms:device/3001"}},
    CHILLER: {"aif_location": {"id": "AIF-01/CHW/CH-01"}},
    SYM: {"aif_location": {"id": "AIF-01/FWS/L1/P-101"}, "bms": {"id": "fws-bms:device/2101"}, "role": "symbol",
          "wilo_asset": unit("SN-A1001")},
}
results = []


def check(name, ok, detail=""):
    results.append((bool(ok), name, detail))


def stage(step, name):
    return Usd.Stage.Open(str(CP / f"{step:02d}" / name))


def ids(s):
    return {str(p.GetPath()): p.GetAssetInfo()["sourceIds"] for p in s.Traverse()
            if p.GetAssetInfo().get("sourceIds")}


def mute(s, name):
    s.MuteLayer(next(l.identifier for l in s.GetUsedLayers() if l.identifier.endswith(name)))


@contextlib.contextmanager
def quiet_stderr():
    sys.stderr.flush()
    saved = os.dup(2)
    with open(os.devnull, "w") as null:
        os.dup2(null.fileno(), 2)
        try:
            yield
        finally:
            os.dup2(saved, 2)
            os.close(saved)


def passport_checks():
    import passport
    folder = CP / "13" / "passport"
    a1001 = Usd.Stage.Open(str(folder / "instances/StratosGIGA2_2204744_SN-A1001.usda"))
    a1002 = Usd.Stage.Open(str(folder / "instances/StratosGIGA2_2204744_SN-A1002.usda"))
    check("13 serial passports compose without errors", not a1001.GetCompositionErrors() and not a1002.GetCompositionErrors())
    rows = {r["path"]: r for r in passport.fields(a1002)}
    serial, pcf = rows["Nameplate/SerialNumber"], rows["CarbonFootprint/ProductCarbonFootprints/t0/PcfCO2eq"]
    check("13 SN-A1002: serial number is its own, meaning from the Nameplate template",
          serial["value"] == "SN-A1002" and serial["provenance"] == "instance"
          and serial["semanticId"] == "0112/2///61987#ABA951#009"
          and serial["semantics_layer"].realPath.endswith("IDTA_02006-3-0_Nameplate.usda"))
    check("13 SN-A1002: PCF 312 inherited from the type through specializes, meaning from Carbon Footprint",
          pcf["value"] == 312 and pcf["provenance"] == "type (inferred)" and pcf["unit"] == "kg CO2e"
          and pcf["value_layer"].realPath.endswith("StratosGIGA2_2204744_type.usda")
          and pcf["semantics_layer"].realPath.endswith("IDTA_02023-1-0_CarbonFootprint.usda"))
    check("13 SN-A1001: own PCF 309 wins; SN-A1002 falls back to 312 (inferred)",
          passport.footprint(a1001) == (309, "instance") and passport.footprint(a1002) == (312, "type (inferred)"))
    marks = sorted(r["path"] for r in passport.fields(a1002) if r["path"].endswith("MarkingName"))
    check("13 list items add up: the type's CE marking t0 plus the serial's ID-link marking s0",
          marks == ["Nameplate/Markings/s0/MarkingName", "Nameplate/Markings/t0/MarkingName"], str(marks))
    check("13 identities merge: wilo_asset from the serial, wilo_product from the type",
          set(a1002.GetDefaultPrim().GetAssetInfo()["sourceIds"]) == {"wilo_asset", "wilo_product"})
    for template in sorted((folder / "templates").glob("*.usda")):
        layer = Sdf.Layer.FindOrOpen(str(template))
        values = []
        layer.Traverse(Sdf.Path.absoluteRootPath, lambda p: values.append(p) if p.IsPropertyPath()
                       and layer.GetAttributeAtPath(p) and layer.GetAttributeAtPath(p).HasDefaultValue() else None)
        check(f"13 template {template.name} holds no values and defines no prims",
              not values and all(layer.GetPrimAtPath(p.path).specifier == Sdf.SpecifierOver for p in layer.rootPrims))
    import shutil
    import tempfile
    scratch = Path(tempfile.mkdtemp()) / "passport"
    shutil.copytree(folder, scratch)
    template = Sdf.Layer.FindOrOpen(str(scratch / "templates/IDTA_02006-3-0_Nameplate.usda"))
    template.GetAttributeAtPath("/Nameplate.aas:ManufacturerName:en").default = "VALUE IN TEMPLATE"
    template.Save()
    trial = Usd.Stage.Open(str(scratch / "instances/StratosGIGA2_2204744_SN-A1002.usda"))
    nameplate = trial.GetPrimAtPath("/SN_A1002/Nameplate")
    check("13 experiment: a template value overrides the type's value (why templates hold none)",
          nameplate.GetAttribute("aas:ManufacturerName:en").Get() == "VALUE IN TEMPLATE"
          and nameplate.GetAttribute("aas:SerialNumber").Get() == "SN-A1002")
    check("13 only the serial's root is traversed; class and template prims are not",
          [str(x.GetPath()) for x in a1002.GetPseudoRoot().GetChildren()] == ["/SN_A1002"])
    check("13 every filled field has a semantic ID",
          all(r["semanticId"] for s in (a1001, a1002) for r in passport.fields(s)))
    index = passport.index(folder)
    scene = Usd.Stage.Open(str(CP / "13" / "two_pump_bindings.usda"))
    serviced = Usd.Stage.Open(str(CP / "13" / "two_pump_bindings_serviced.usda"))
    unit = lambda s, path: s.GetPrimAtPath(path).GetAssetInfo()["sourceIds"]["wilo_asset"]["id"]  # noqa: E731
    check("13 the scene's P-101 and P-102 resolve to their passports",
          index.get(unit(scene, P101), Path()).name.endswith("SN-A1001.usda")
          and index.get(unit(scene, P102), Path()).name.endswith("SN-A1002.usda"))
    check("13 as serviced: SN-A1003 has no passport (unresolved, not a missing value)",
          unit(serviced, P101).endswith("SN-A1003") and unit(serviced, P101) not in index)


def usd_checks():
    for layer_file in sorted(CP.rglob("*.usda")):
        s = Usd.Stage.Open(str(layer_file))
        rel = layer_file.relative_to(CP).as_posix()
        check(f"opens without composition errors: {rel}", not s.GetCompositionErrors())
        with quiet_stderr():  # linked https files (FMU, parameter sets) are links, not local dependencies
            _, _, unresolved = UsdUtils.ComputeAllDependencies(str(layer_file))
        unresolved = [u for u in unresolved if not u.startswith(("https:", "http:"))]
        check(f"all references resolve: {rel}", not unresolved, ", ".join(unresolved))

    s = stage(1, "pump_type.usda")
    check("01 the product type carries only a type identity",
          ids(s) == {"/StratosGIGA2": {"wilo_product": TYPE}})
    s = stage(2, "AIF_Hall1.usda")
    check("02 the planned hall has location IDs and roles, no BMS IDs or serials",
          all(set(v) <= {"aif_location", "role", "wilo_product"} for v in ids(s).values()) and len(ids(s)) == 4)
    check("02 both pumps reference the same type", all(
          s.GetPrimAtPath(p).GetAssetInfo()["sourceIds"]["wilo_product"] == TYPE for p in (P101, P102)))
    s = stage(3, "AIF_Hall1.usda")
    check("03 the symbol shares P-101's location ID, role symbol",
          ids(s)[SYM] == {"aif_location": {"id": "AIF-01/FWS/L1/P-101"}, "role": "symbol"})
    s = stage(4, "AIF_Hall1.usda")
    check("04 pumps and symbol get BMS device IDs and units; the CDU still has none",
          ids(s)[P101]["bms"] == {"id": "fws-bms:device/2101"} and ids(s)[SYM]["bms"] == {"id": "fws-bms:device/2101"}
          and "bms" not in ids(s)[CDU])
    stack = [Path(spec.layer.realPath).name for spec in s.GetPrimAtPath(P101).GetPrimStack()]
    check("04 P-101 is assembled from three owners' layers", stack == ["as_built.usda", "as_planned.usda", "pump_type.usda"],
          str(stack))
    for step in range(5, 15):
        check(f"{step:02d} composed identities equal the public minimal scene", ids(stage(step, "two_pump_bindings.usda")) == EXPECTED)
    s = stage(5, "two_pump_bindings.usda")
    mute(s, "bms_overlay.usda")
    check("05 muting the overlay removes only the CDU's BMS ID",
          "bms" not in ids(s)[CDU] and ids(s)[P101] == EXPECTED[P101])
    s = stage(5, "two_pump_bindings.usda")
    mute(s, "as_built.usda")
    check("05 muting as_built removes BMS IDs and units from pumps and symbol",
          all("bms" not in ids(s)[p] and "wilo_asset" not in ids(s)[p] for p in (P101, P102, SYM)))
    import overlay_order
    folder = (CP / "05").resolve()
    for update, strong, expected in ((None, True, "fws-bms:device/3001"), (None, False, "fws-bms:device/3001"),
                                     ("fws-bms:device/3101", True, "fws-bms:device/3001"),
                                     ("fws-bms:device/3101", False, "fws-bms:device/3101")):
        value = overlay_order.compose(folder, strong, overlay_order.commissioning_update(update))[0]
        check(f"05 overlay {'strong' if strong else 'weak'}, commissioning ID {update or 'absent'}: CDU bms = {expected}",
              value == expected, str(value))
    same = all((CP / "05" / f).read_text() == (CP / "11" / f).read_text()
               for f in ("pump_type.usda", "as_planned.usda", "schematics.usda", "as_built.usda", "bms_overlay.usda"))
    check("06-11 no layer changes while the live half is added", same)
    s = stage(12, "two_pump_bindings_serviced.usda")
    check("12 as serviced: new unit SN-A1003, same BMS ID",
          ids(s)[P101]["wilo_asset"]["id"].endswith("SN-A1003") and ids(s)[P101]["bms"] == EXPECTED[P101]["bms"]
          and ids(s)[SYM]["wilo_asset"]["id"].endswith("SN-A1003"))


def pipeline_checks(repo):
    import pipeline
    pipeline.load_repo(repo)
    from clients.usd_client.bindings import UsdBindings
    p = pipeline.Pipeline(Path(repo).resolve())
    check("repo: the two_pump configuration loads", p.source and p.bindings and p.view)
    check("repo: replays the committed co-simulation", Path(p.origin).name == "results.csv" and len(p.rows) == 1200)
    tracker, seen = p.faults.Tracker(), []
    for row in p.rows:
        for device in p.points["devices"]:
            for f in tracker.feed(p.decode(p.service.edge.transform(p.raw(row, device))), p.view):
                seen.append((round(row["t"], 2), f["code"], f["after"]))
    check("repo: four transitions at 180.52 / 181.52 / 195.52 / 200.02 s",
          seen == [(180.52, "F101", "alarm"), (181.52, "A301", "alarm"), (195.52, "W201", "alarm"),
                   (200.02, "A301", "normal")], str(seen))
    peak = max(p.rows, key=lambda r: r["T_tcs_sup"])
    check("repo: TCS supply peaks at 53.7 degC", round(peak["T_tcs_sup"], 1) == 53.7, f"{peak['T_tcs_sup']:.2f}")

    s = stage(10, "two_pump_bindings.usda")
    files = {l.realPath: Path(l.realPath).read_bytes() for l in s.GetUsedLayers() if l.realPath}
    b = UsdBindings(s)
    p2 = pipeline.Pipeline(Path(repo).resolve())
    p2.ingest(p2.row(150))
    snap, view = p2.snapshot()
    b.update(snap, view)
    check("10 three identities, four placements, counted once",
          {k: len(v) for k, v in b.placements.items()} == {("bms", "fws-bms:device/2101"): 2,
                                                            ("bms", "fws-bms:device/2102"): 1,
                                                            ("bms", "fws-bms:device/3001"): 1})
    speed = s.GetPrimAtPath(P101).GetAttribute("aif:runtime:speed").Get()
    check("10 speed on the physical pump, nothing on the symbol",
          round(speed) == 3074 and not s.GetPrimAtPath(SYM).GetAttribute("aif:runtime:speed"))
    check("10 TCS supply in K on the CDU", abs(s.GetPrimAtPath(CDU).GetAttribute("aif:runtime:tcsSupplyTemperature").Get()
                                                - 315.6) < 0.01)
    color = lambda path: tuple(round(c, 3) for c in b.colors.last_colors[path])  # noqa: E731
    check("10 before the trip: both pumps green", color(P101 + "/Body") == color(P102 + "/Body") == (0.05, 0.55, 0.25))
    p2.ingest(p2.row(190))
    b.update(*p2.snapshot())
    check("10 after the trip: P-101 and its symbol red", color(P101 + "/Body") == color(SYM) == (0.9, 0.05, 0.02))
    check("10 at 190 s the CDU is clamped red (above 50 degC)", color(CDU + "/Body") == (0.9, 0.05, 0.02))
    p2.ingest(p2.row(300))
    b.update(*p2.snapshot())
    check("10 P-102 running: amber", color(P102 + "/Body") == (0.95, 0.6, 0.05))
    check("10 values and colors live in session sublayers; files unchanged",
          all(Path(f).read_bytes() == data for f, data in files.items())
          and len(s.GetSessionLayer().subLayerPaths) == 2)
    b.close()

    out = io.StringIO()
    args = type("A", (), {"stage": str(CP / "12/two_pump_bindings.usda"), "csv": None,
                          "serviced": str(CP / "12/two_pump_bindings_serviced.usda")})
    with contextlib.redirect_stdout(out):
        code = pipeline.cmd_survives(args, Path(repo).resolve())
    check("12 rename, double placement, layered-rename trap and replacement checks", code == 0,
          "; ".join(l for l in out.getvalue().splitlines() if l.startswith("FAIL")))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=os.environ.get("TWO_PUMP_REPO"))
    parser.add_argument("-v", action="store_true")
    a = parser.parse_args()
    usd_checks()
    passport_checks()
    if a.repo:
        pipeline_checks(a.repo)
    failed = [r for r in results if not r[0]]
    for ok, name, detail in results:
        if not ok or a.v:
            print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))
    print(f"{len(results) - len(failed)} / {len(results)} checks passed"
          + ("" if a.repo else " (OpenUSD only; pass --repo for the pipeline checks)"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
