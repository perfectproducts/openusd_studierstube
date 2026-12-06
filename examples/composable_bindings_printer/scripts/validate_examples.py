"""Automated checks for every OpenUSD checkpoint and the tutorial's claims.

    uv run scripts/validate_examples.py

Runs with usd-core only. JSON contracts are validated separately with the
reference sample's own code (scripts/validate_contracts.py).
"""
import contextlib
import io
import json
import os
import queue
import subprocess
import sys
from pathlib import Path

from pxr import Gf, Sdf, Usd, UsdGeom, UsdUtils

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "scripts"))
import twinlib  # noqa: E402
from live_state import LiveClient  # noqa: E402

CP = HERE / "checkpoints"
P1, P2 = "/World/Shopfloor/Printer_01", "/World/Shopfloor/Printer_02"
results = []


def check(name, condition, detail=""):
    results.append((bool(condition), name, detail))


def stage(step, name="twin.usda"):
    return twinlib.open_stage(CP / f"{step:02d}" / name)


def serial(s, path=P1):
    return s.GetPrimAtPath(path).GetAssetInfo().get("serialNumber")


def ids(s, path=P1):
    return {k: v["id"] for k, v in s.GetPrimAtPath(path).GetAssetInfo().get("sourceIds", {}).items()}


def geometry_signature(prim):
    geo = prim.GetChild("Geometry")
    box = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "render"]).ComputeLocalBound(geo)
    size = box.ComputeAlignedRange().GetSize()
    names = sorted(p.GetName() for p in Usd.PrimRange(geo, Usd.TraverseInstanceProxies()))
    return tuple(round(v, 2) for v in size), tuple(names)


def offline_events(contract, mapping, readings, additions=()):
    cmd = [sys.executable, str(HERE / "scripts/offline_edge.py"), "--contract", str(HERE / contract),
           "--mapping", str(HERE / mapping), "--input", str(HERE / readings)]
    for extra in additions:
        cmd += ["--add", str(HERE / extra)]
    out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    return [json.loads(line) for line in out.stdout.splitlines() if line.strip()], out.returncode, out.stderr


def quiet_client(s, view=None):
    with contextlib.redirect_stdout(io.StringIO()):
        return LiveClient(s, view)


def apply(client, events):
    with contextlib.redirect_stdout(io.StringIO()):
        return [client.apply_event(e) for e in events]


def live(s, path=P1, name="live:chamberTemperature"):
    return s.GetPrimAtPath(path).GetAttribute(name).Get()


def light(s, path=P1):
    value = s.GetPrimAtPath(path).GetChild("StatusLight").GetAttribute("primvars:displayColor").Get()
    return tuple(round(c, 3) for c in value[0])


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


# ---- every checkpoint opens and resolves ------------------------------------------
VENDOR = HERE / "assets" / "vendor"


def optional_download(path):
    """Textures and the room's SimReady furniture are optional downloads (fetch_assets.py)."""
    path = path.replace("\\", "/")
    if "/vendor/" not in path:
        return False
    package = path.split("/vendor/", 1)[1].split("/", 1)[0]
    return path.endswith(".png") or not (VENDOR / package).exists()


vendor_textures_missing = 0
furniture_missing = set()
for folder in sorted(CP.iterdir()):
    for layer_file in sorted(folder.rglob("*.usda")):
        s = twinlib.open_stage(layer_file)  # as the tools open it: without the room
        errors = s.GetCompositionErrors()
        with quiet_stderr():  # missing optional vendor files would print one warning each
            _, _, unresolved = UsdUtils.ComputeAllDependencies(str(layer_file))
        textures = [u for u in unresolved if optional_download(u)]
        vendor_textures_missing = max(vendor_textures_missing, len([u for u in textures if u.endswith(".png")]))
        furniture_missing |= {u.replace("\\", "/").split("/vendor/", 1)[1].split("/", 1)[0]
                              for u in textures if not u.endswith(".png")}
        other = [u for u in unresolved if u not in textures]
        rel = layer_file.relative_to(CP).as_posix()
        check(f"opens without composition errors: {rel}", not errors, "; ".join(map(str, errors)))
        check(f"all references resolve: {rel}", not other, ", ".join(other))

# ---- 01 product type --------------------------------------------------------------
s = stage(1, "printer_type.usda")
printer = s.GetDefaultPrim()
check("01 defaultPrim is /Printer, kind component",
      printer.GetPath() == Sdf.Path("/Printer") and Usd.ModelAPI(printer).GetKind() == "component")
check("01 stage is Z-up, meters", UsdGeom.GetStageUpAxis(s) == "Z" and UsdGeom.GetStageMetersPerUnit(s) == 1)
check("01 type carries no individual identity", not printer.GetAssetInfo().get("serialNumber")
      and not printer.GetAssetInfo().get("sourceIds"))
check("01 Geometry and StatusLight are siblings", printer.GetChild("Geometry") and printer.GetChild("StatusLight"))
size, _ = geometry_signature(printer)
check("01 geometry is about 1.0 x 1.0 x 1.65 m, origin on the floor",
      abs(size[2] - 1.65) < 0.02 and abs(size[0] - 1.0) < 0.05, str(size))
check("01 model hierarchy valid (Geometry is not a nested component)",
      not Usd.ModelAPI(printer.GetChild("Geometry")).IsModel())

# ---- 02 / 03 identity and placement ----------------------------------------------
s = stage(2, "printer_01.usda")
check("02 serial on the physical asset", s.GetDefaultPrim().GetAssetInfo()["serialNumber"] == "SN-2026-001")
s = stage(3, "shopfloor.usda")
p = s.GetPrimAtPath(P1)
m = UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)
check("03 Printer_01 placed at (-1.45, 2.4, 0)", Gf.IsClose(m.ExtractTranslation(), Gf.Vec3d(-1.45, 2.4, 0), 1e-6))
check("03 door (+x of the asset) turned to face the aisle (-y)",
      Gf.IsClose(m.TransformDir(Gf.Vec3d(1, 0, 0)), Gf.Vec3d(0, -1, 0), 1e-6))
check("03 serial reaches the shop floor through nested references", p.GetAssetInfo()["serialNumber"] == "SN-2026-001")
check("03 model hierarchy: Printer_01 is a model", Usd.ModelAPI(p).IsModel())
env = s.GetPrimAtPath("/World/Shopfloor/Environment")
check("03 the room is a payload, left unloaded by the tutorial's tools",
      env.HasAuthoredPayloads() and not env.IsLoaded() and not env.GetChildren())
with quiet_stderr():  # without the optional furniture, OpenUSD warns once per missing package
    full = Usd.Stage.Open(str(CP / "03" / "shopfloor.usda"))  # as a viewer opens it: everything loaded
room_errors = [e for e in full.GetCompositionErrors() if not optional_download(str(e))]
check("03 loaded, the room composes around the printer",
      full.GetPrimAtPath("/World/Shopfloor/Environment/Camera_human_eye").IsValid() and not room_errors,
      "; ".join(map(str, room_errors)))

# ---- 04-06 identities by sublayer --------------------------------------------------
check("04 fleet identity + serial", ids(stage(4)) == {"print_farm": "PRN-01"}
      and serial(stage(4)) == "SN-2026-001")
check("05 recursive dictionary composition keeps both sourceIds and the serial",
      ids(stage(5)) == {"print_farm": "PRN-01", "erp": "EQ-4711"}
      and serial(stage(5)) == "SN-2026-001")
check("06 three identities", ids(stage(6)) == {"print_farm": "PRN-01", "erp": "EQ-4711", "maintenance": "M-0815"})
same = all((CP / "03" / f).read_text(encoding="utf-8") == (CP / "06" / f).read_text(encoding="utf-8")
           for f in ("printer_type.usda", "printer_01.usda", "shopfloor.usda"))
check("06 product type, physical asset and shop-floor files untouched since 03", same)

# ---- 07 muting, conflict, path dependence -----------------------------------------
for layer, system in (("fleet_binding.usda", "print_farm"), ("erp_binding.usda", "erp"),
                      ("maintenance_binding.usda", "maintenance")):
    s = stage(7)
    before = geometry_signature(s.GetPrimAtPath(P1))
    s.MuteLayer(twinlib.layer_by_name(s, layer))
    remaining = ids(s)
    check(f"07 muting {layer} removes only {system}",
          system not in remaining and len(remaining) == 2
          and s.GetPrimAtPath(P1).GetAssetInfo()["serialNumber"] == "SN-2026-001"
          and geometry_signature(s.GetPrimAtPath(P1)) == before)
    s.UnmuteLayer(twinlib.layer_by_name(s, layer))
    check(f"07 unmuting {layer} restores it", len(ids(s)) == 3)
s = stage(7, "twin_conflict.usda")
check("07 conflict: stronger layer wins the same leaf, other leaves survive",
      ids(s) == {"print_farm": "PRN-99", "erp": "EQ-4711", "maintenance": "M-0815"})
renamed = Sdf.Layer.CreateAnonymous("renamed_shopfloor.usda")
renamed.ImportFromString((CP / "07" / "shopfloor.usda").read_text(encoding="utf-8")
                         .replace('"Printer_01"', '"Printer_A"')
                         .replace("@./printer_01.usda@", "@" + (CP / "07" / "printer_01.usda").as_posix() + "@"))
root = Sdf.Layer.CreateAnonymous("moved_twin.usda")
root.subLayerPaths = [str(CP / "07" / n) for n in
                      ("maintenance_binding.usda", "erp_binding.usda", "fleet_binding.usda")] + [renamed.identifier]
s = twinlib.open_stage(root)
check("07 scene-level overs are path-dependent: renamed prim loses its identities",
      not s.GetPrimAtPath("/World/Shopfloor/Printer_A").GetAssetInfo().get("sourceIds")
      and not s.GetPrimAtPath(P1).IsDefined())

# ---- 08 index ---------------------------------------------------------------------
s = stage(8)
index, problems = twinlib.build_index(s)
check("08 resolve (print_farm, PRN-01)", twinlib.resolve(index, "print_farm", "PRN-01") == [Sdf.Path(P1)])
check("08 unknown ID is unmatched, not guessed", twinlib.resolve(index, "print_farm", "PRN-1") == [] and not problems)
with Usd.EditContext(s, s.GetSessionLayer()):
    s.OverridePrim(P1 + "/Geometry").SetAssetInfoByKey("sourceIds:print_farm:id", "PRN-01")
    s.OverridePrim("/World/Shopfloor").SetAssetInfoByKey("sourceIds:print_farm", "PRN-01")  # malformed
index, problems = twinlib.build_index(s)
check("08 multiple prims per key", len(twinlib.resolve(index, "print_farm", "PRN-01")) == 2)
check("08 malformed entry reported", any("/World/Shopfloor:" in p for p in problems), "; ".join(problems))

# ---- 09 session layer -------------------------------------------------------------
s = stage(9)
files = {layer.realPath: Path(layer.realPath).read_bytes() for layer in s.GetUsedLayers() if layer.realPath}
twinlib.set_live_value(s, P1, "printer.chamberTemperature", 65.0)
check("09 session value visible in the running stage", live(s) == 65.0)
check("09 persistent files unchanged", all(Path(f).read_bytes() == b for f, b in files.items()))
s.Save()  # Save() never writes the session layer
check("09 Stage.Save() does not persist session opinions",
      all(Path(f).read_bytes() == b for f, b in files.items()) and live(stage(9)) is None)
twinlib.clear_live_values(s, P1)
check("09 clearing removes the opinion", live(s) is None)

# ---- 12 events to stage -------------------------------------------------------------
e54, _, _ = offline_events("contracts/base_11", "contracts/adapters/print_farm.json", "contracts/readings/ch12_54.jsonl")
e65, _, _ = offline_events("contracts/base_11", "contracts/adapters/print_farm.json", "contracts/readings/ch12_65.jsonl")
s = stage(12)
files = {layer.realPath: Path(layer.realPath).read_bytes() for layer in s.GetUsedLayers() if layer.realPath}
client = quiet_client(s)
apply(client, e54)
first = live(s)
apply(client, e65)
check("12 value follows events 54 -> 65", (first, live(s)) == (54.0, 65.0))
check("12 persistent layers unchanged", all(Path(f).read_bytes() == b for f, b in files.items()))
with contextlib.redirect_stdout(io.StringIO()):
    client.mute("fleet_binding.usda")
check("12 binding muted: stale state cleared", live(s) is None)
check("12 binding muted: event is unmatched", apply(client, e65) == [[]])
with contextlib.redirect_stdout(io.StringIO()):
    client.unmute("fleet_binding.usda")
apply(client, e65)
check("12 binding restored: event matches again", live(s) == 65.0)
_, code, err = offline_events("contracts/base_11", "contracts/adapters/print_farm.json",
                              "contracts/readings/ch11_rejected.jsonl")
check("11 offline edge rejects an undeclared device", code == 1 and "PRN-07" in err)

# ---- 13 / 14 alarms decided upstream, colors from view.json -------------------------
events, _, _ = offline_events("contracts/base_13", "contracts/adapters/print_farm.json",
                              "contracts/readings/ch13_print_farm.jsonl")
alarms = [twinlib.decode_event(e)[4]["printer.chamberTemperature"] for e in events]
check("13 alarm gauge: 65 -> true, 54 -> false, 60 -> false (strictly above)", alarms == [True, False, False])
view = json.loads((HERE / "contracts/base_14/view.json").read_text(encoding="utf-8"))
events, _, _ = offline_events("contracts/base_14", "contracts/adapters/print_farm.json",
                              "contracts/readings/ch14_print_farm.jsonl")
s = stage(14)
client = quiet_client(s, view)
colors, flags = [], []
for e in events:
    apply(client, [e])
    colors.append(light(s))
    flags.append(twinlib.decode_event(e)[4]["printer.chamberTemperature"])
check("14 below range clamps to low (blue)", colors[0] == (0.05, 0.2, 0.9))
check("14 midpoint blends", colors[1] == (0.475, 0.125, 0.46), str(colors[1]))
check("14 at 60: red light while alarm is false", colors[2] == (0.9, 0.05, 0.02) and flags[2] is False)
check("14 at 65: red light and alarm true", colors[3] == (0.9, 0.05, 0.02) and flags[3] is True)
check("14 color authored in a layer under the session layer, not in files",
      any(spec.layer.anonymous and "presentation" in spec.layer.identifier for spec in
          s.GetPrimAtPath(P1 + "/StatusLight").GetAttribute("primvars:displayColor").GetPropertyStack()))

# ---- 15 / 16 additive measurement and second system ---------------------------------
nozzle, _, _ = offline_events("contracts/base_14", "contracts/adapters/print_farm_extruder.json",
                              "contracts/readings/ch15_extruder.jsonl", ["contracts/extruder_15"])
erp, _, _ = offline_events("contracts/base_14", "contracts/adapters/erp.json", "contracts/readings/ch16_erp.jsonl",
                           ["contracts/extruder_15", "contracts/erp_16"])
check("15 nozzle alarm: 245 -> false, 255 -> true",
      [twinlib.decode_event(e)[4]["printer.nozzleTemperature"] for e in nozzle] == [False, True])
swap, _, _ = offline_events("contracts/base_14", "contracts/adapters/print_farm_extruder.json",
                            "contracts/readings/ch16_spool_swap.jsonl", ["contracts/extruder_15", "contracts/erp_16"])
check("15 filament remaining carries the material as a text attribute",
      [twinlib.event_attributes(e)["printer.filamentRemaining"] for e in nozzle] == [{"material": "PLA"}] * 2)
s = stage(16)
client = quiet_client(s, view)
paths = apply(client, nozzle + erp)
check("16 fleet and ERP events resolve to the same prim", paths == [[Sdf.Path(P1)]] * 3)


def text(name):
    return s.GetPrimAtPath(P1).GetAttribute(name).Get()


check("16 both sources on one prim: loaded spool and next order",
      (live(s, name="live:filamentRemaining"), text("live:filamentRemaining:material"),
       live(s, name="live:nextOrderFilament"), text("live:nextOrderFilament:material"),
       text("live:nextOrderFilament:order")) == (220.0, "PLA", 380.0, "PETG-CF", "SO-2041"))
apply(client, swap)
check("16 after the spool swap the printer reports the order's material",
      (live(s, name="live:filamentRemaining"), text("live:filamentRemaining:material"))
      == (1000.0, text("live:nextOrderFilament:material")))
check("16 text attributes are session-only", not any(
      not spec.layer.anonymous for spec in
      s.GetPrimAtPath(P1).GetAttribute("live:filamentRemaining:material").GetPropertyStack()))

# ---- 17 second physical printer ------------------------------------------------------
s = stage(17)
view17 = json.loads((HERE / "contracts/base_17/view.json").read_text(encoding="utf-8"))
events, _, _ = offline_events("contracts/base_17", "contracts/adapters/print_farm.json",
                              "contracts/readings/ch17_print_farm.jsonl")
client = quiet_client(s, view17)
apply(client, events)
check("17 same geometry for both printers",
      geometry_signature(s.GetPrimAtPath(P1)) == geometry_signature(s.GetPrimAtPath(P2)))
check("17 different identities", ids(s, P2) == {"print_farm": "PRN-02", "erp": "EQ-4712"}
      and s.GetPrimAtPath(P2).GetAssetInfo()["serialNumber"] == "SN-2026-002")
check("17 different temperatures 65 / 42", (live(s), live(s, P2)) == (65.0, 42.0))
expected = tuple(round(c, 3) for c in twinlib.gradient_color(42.0, view17["scene"][1]["display_color"]))
check("17 status lights distinguish the printers", light(s) == (0.9, 0.05, 0.02) and light(s, P2) == expected,
      f"{light(s)} {light(s, P2)}")
check("17 references, not native instancing", not s.GetPrimAtPath(P1).IsInstance())

# ---- publish once, consume many: dashboard and historian ------------------------------
import ast  # noqa: E402
import tempfile  # noqa: E402

import dashboard  # noqa: E402
import historian  # noqa: E402

shift, code, _ = offline_events("contracts/base_17", "contracts/adapters/print_farm.json",
                                "contracts/readings/shift_print_farm.jsonl")
check("consumers the simulated shift: 146 events accepted", code == 0 and len(shift) == 146, str(len(shift)))
for name in ("eventlib.py", "dashboard.py", "historian.py"):
    tree = ast.parse((HERE / "scripts" / name).read_text(encoding="utf-8"))
    imported = ({a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
                | {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module})
    check(f"consumers {name} imports no OpenUSD", not imported & {"pxr", "twinlib", "live_state"}, str(sorted(imported)))
with tempfile.TemporaryDirectory() as tmp:
    db = historian.connect(Path(tmp) / "history.sqlite")
    first, again = sum(historian.store(db, e) for e in shift), sum(historian.store(db, e) for e in shift)
    check("consumers historian stores 146 readings, a replay adds none", (first, again) == (146, 0), f"{first} {again}")
    row = db.execute("""SELECT value, alarm, time FROM readings WHERE system = 'print_farm' AND source_id = 'PRN-01'
                        AND metric = 'printer.chamberTemperature' AND time <= '2026-11-26T14:32:00Z'
                        ORDER BY time DESC LIMIT 1""").fetchone()
    check("consumers historian: at 14:32 the 14:30 reading, 63.5 Cel, alarm", row == (63.5, 1, "2026-11-26T14:30:00Z"), str(row))
    db.close()
moment = [e for e in shift if e["time"] <= "2026-11-26T14:30:00Z"]
board = dashboard.Board([HERE / "contracts/base_17/view.json"])
for e in moment:
    board.apply(e)
s = twinlib.open_stage(CP / "17" / "twin.usda")
apply(quiet_client(s, view17), moment)
shown = {key[1]: entry["metrics"]["printer.chamberTemperature"]["alarm"] for key, entry in board.keys.items()}
check("consumers dashboard and OpenUSD client agree at 14:30",
      shown == {"PRN-01": True, "PRN-02": False} and light(s) == (0.9, 0.05, 0.02)
      and live(s) == 63.5 and round(live(s, P2), 1) == 42.1, f"{shown} {light(s)} {live(s)}")
check("consumers dashboard page shows the alarm", "ALARM" in board.body() and "PRN-02" in board.body())
chapter16 = nozzle + erp + swap
board16 = dashboard.Board([HERE / "contracts" / c / "view.json" for c in ("base_14", "extruder_15", "erp_16")])
for e in chapter16:
    board16.apply(e)
check("consumers dashboard shows text attributes verbatim",
      "material <b>PETG-CF</b> · order <b>SO-2041</b>" in board16.body(), "")
with tempfile.TemporaryDirectory() as tmp:
    db = historian.connect(Path(tmp) / "history.sqlite")
    for e in chapter16:
        historian.store(db, e)
    rows = db.execute("""SELECT value, attributes FROM readings WHERE source_id = 'PRN-01'
                         AND metric = 'printer.filamentRemaining' ORDER BY time""").fetchall()
    board_html, records_html = dashboard.history_state(db, [], "2026-11-27T09:06:00Z")
    check("consumers history playback: before the swap, PLA and the order's PETG-CF side by side",
          "material <b>PLA</b>" in board_html and "order <b>SO-2041</b>" in board_html and "PETG-CF" in board_html
          and "1000" not in board_html, "")
    check("consumers history playback lists the recorded readings, newest first",
          records_html.index("2026-11-27T09:06:00Z") < records_html.index("2026-11-27T09:05:10Z"), "")
    check("consumers historian keeps the material of every reading",
          [(v, json.loads(t)["material"]) for v, t in rows] == [(240.0, "PLA"), (220.0, "PLA"), (1000.0, "PETG-CF")],
          str(rows))
    db.commit()

    def material(client):
        prim = client.stage.GetPrimAtPath(P1)
        return (prim.GetAttribute("live:filamentRemaining").Get(), prim.GetAttribute("live:filamentRemaining:material").Get())

    # the historian's replay gives the OpenUSD client the same state as the original events
    replayed, original = quiet_client(stage(16), view), quiet_client(stage(16), view)
    apply(replayed, historian.rebuild_events(db))
    apply(original, chapter16)
    check("consumers historian replay: same composed state as the original events",
          sorted(replayed.latest.items()) == sorted(original.latest.items()) and material(replayed) == (1000.0, "PETG-CF"))
    check("consumers historian replay: recording it again adds nothing (same occurrence IDs)",
          sum(historian.store(db, e) for e in historian.rebuild_events(db)) == 0)
    db.close()
    # the history player drives an OpenUSD client: forward as events, back as a snapshot that replaces the state
    player = dashboard.Player(Path(tmp) / "history.sqlite", [], "2026-11-27T09:05:10Z")
    follower = quiet_client(stage(16), view)
    with contextlib.redirect_stdout(io.StringIO()):
        follower.apply_packet(player._snapshot("initial"))
        inbox = queue.Queue()
        player.subscribers.append(inbox)
        player.seek("2026-11-27T09:12:00Z")
        forward = [inbox.get_nowait() for _ in range(inbox.qsize())]
        for packet in forward:
            follower.apply_packet(packet)
        after_swap = material(follower)
        player.seek("2026-11-27T09:06:00Z")
        back = inbox.get_nowait()
        follower.apply_packet(back)
    check("consumers player: stepping forward sends events, the spool swap arrives",
          [p["kind"] for p in forward] == ["event", "event"] and after_swap == (1000.0, "PETG-CF"))
    check("consumers player: going back sends a snapshot, the client shows the earlier spool again",
          back["kind"] == "snapshot" and material(follower) == (220.0, "PLA")
          and follower.stage.GetPrimAtPath(P1).GetAttribute("live:nextOrderFilament:order").Get() == "SO-2041")

# ---- 18 representations ---------------------------------------------------------------
type_layer = Sdf.Layer.FindOrOpen(str(CP / "18" / "printer_type.usda"))
check("18 no Geometry outside the variant set", type_layer.GetPrimAtPath("/Printer/Geometry") is None)
s = stage(18)
check("18 planning view selects simplified on both printers",
      [s.GetPrimAtPath(p).GetVariantSet("representation").GetVariantSelection() for p in (P1, P2)]
      == ["simplified", "simplified"])
s.MuteLayer(twinlib.layer_by_name(s, "planning_view.usda"))
check("18 without the planning view the type default (detailed) applies",
      s.GetPrimAtPath(P1).GetVariantSet("representation").GetVariantSelection() == "detailed")
s = stage(18)
client = quiet_client(s, view17)
apply(client, events)
printer = s.GetPrimAtPath(P1)
before_info, before_geo = printer.GetAssetInfo(), geometry_signature(printer)
before_light = printer.GetChild("StatusLight").GetPath()
with Usd.EditContext(s, s.GetSessionLayer()):
    printer.GetVariantSet("representation").SetVariantSelection("simulation")
after_geo = geometry_signature(printer)
check("18 geometry actually changes (simplified -> simulation)", after_geo[1] != before_geo[1], str(after_geo[1]))
check("18 sizes stay consistent across representations", after_geo[0] == before_geo[0], f"{before_geo[0]} {after_geo[0]}")
check("18 identity unchanged by the switch", printer.GetAssetInfo() == before_info)
check("18 status light and live temperature persist",
      printer.GetChild("StatusLight").GetPath() == before_light and live(s) == 65.0 and light(s) == (0.9, 0.05, 0.02))
check("18 index resolves the same identity", twinlib.resolve(twinlib.build_index(s)[0], "print_farm", "PRN-01")
      == [Sdf.Path(P1)])
check("18 independent selections per printer",
      s.GetPrimAtPath(P2).GetVariantSet("representation").GetVariantSelection() == "simplified")
collision = [p for p in Usd.PrimRange(printer.GetChild("Geometry")) if "PhysicsCollisionAPI" in p.GetAppliedSchemas()]
check("18 simulation variant carries collision authoring", len(collision) == 2)
a, b = stage(18), stage(18)
with Usd.EditContext(b, b.GetSessionLayer()):
    b.GetPrimAtPath(P1).GetVariantSet("representation").SetVariantSelection("detailed")
check("18 two application stages select independently",
      (a.GetPrimAtPath(P1).GetVariantSet("representation").GetVariantSelection(),
       b.GetPrimAtPath(P1).GetVariantSet("representation").GetVariantSelection()) == ("simplified", "detailed"))
s = Usd.Stage.Open(str(CP / "18" / "asset_local" / "lab.usda"))
check("18 asset-local bindings travel with the asset to a new path",
      ids(s, "/World/Lab/Printer_01") == {"print_farm": "PRN-01", "erp": "EQ-4711"}
      and s.GetPrimAtPath("/World/Lab/Printer_01").GetAssetInfo()["serialNumber"] == "SN-2026-001")

# ---- report ----------------------------------------------------------------------------
failed = [r for r in results if not r[0]]
for ok, name, detail in results:
    if not ok or "-v" in sys.argv:
        print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))
detailed = Sdf.Layer.FindOrOpen(str(HERE / "assets/printer_detailed.usda")).ExportToString()
print(f"detailed geometry: {'SimReady asset' if 'vendor' in detailed else 'procedural fallback'}"
      + (f" ({vendor_textures_missing} optional vendor textures not downloaded)" if vendor_textures_missing else ""))
if furniture_missing:
    print(f"room furniture not downloaded ({len(furniture_missing)} SimReady packages); "
          "uv run scripts/fetch_assets.py fetches it")
print(f"{len(results) - len(failed)} / {len(results)} checks passed")
sys.exit(1 if failed else 0)
