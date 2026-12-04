"""Run the two-pump pipeline in-process, with the public repository's own code.

Nothing here re-implements the pattern: every step calls a module of
perfectproducts/two-pump-bindings (which keeps NVIDIA's reference sample core
unchanged). Only HTTP and wall-clock timing are left out, so the output is
reproducible: observation time = 2026-11-27T08:00:00Z + CSV time t.

    uv run scripts/pipeline.py --repo <two-pump-bindings> scan --t 150
    uv run scripts/pipeline.py --repo <two-pump-bindings> event --t 190 --device fws-bms:device/3001
    uv run scripts/pipeline.py --repo <two-pump-bindings> transitions
    uv run scripts/pipeline.py --repo <two-pump-bindings> usd --t 150 --stage checkpoints/10/two_pump_bindings.usda
    uv run scripts/pipeline.py --repo <two-pump-bindings> survives --stage checkpoints/12/two_pump_bindings.usda

--repo defaults to the environment variable TWO_PUMP_REPO.
"""
import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
EPOCH = 1795766400.0  # 2026-11-27T08:00:00Z, a fixed, past observation clock
P101, P102, CDU = ("bms", "fws-bms:device/2101"), ("bms", "fws-bms:device/2102"), ("bms", "fws-bms:device/3001")


def load_repo(repo):
    repo = Path(repo or os.environ.get("TWO_PUMP_REPO", "")).resolve()
    if not (repo / "source" / "composable_bindings").is_dir():
        sys.exit(f"Not a two-pump-bindings checkout: {repo} (pass --repo or set TWO_PUMP_REPO)")
    sys.path.insert(0, str(repo / "source"))
    return repo


class Pipeline:
    """Adapter scan -> Edge -> EventBus -> ViewModel, exactly the repository's classes."""

    def __init__(self, repo, csv=None):
        from composable_bindings.reference import bms_replay, faults
        from composable_bindings.reference.config import load_configuration, read
        from composable_bindings.reference.model import ViewModel, decode, presentation_rows, utc
        from composable_bindings.reference.service import Service
        self.bms, self.faults, self.utc = bms_replay, faults, utc
        self.decode, self.presentation_rows = decode, presentation_rows
        self.config = repo / "examples" / "two_pump"
        self.source, self.bindings, self.view = load_configuration(self.config)
        self.service = Service(self.source, self.bindings, view=self.view)
        self.points = bms_replay.validate_points(read(self.config / "bms_points.json"))
        self.rows, self.origin = bms_replay.load_rows(csv)
        self.model = ViewModel()

    def row(self, t):
        return min(self.rows, key=lambda r: abs(r["t"] - t))

    def raw(self, row, device):
        values, alarms = self.bms.scan(row, device)  # the adapter's own conversion
        return {"source": self.points["source"], "source_id": device["id"], "event_type": device["event_type"],
                "event_id": f"tutorial:{device['id']}:t={row['t']:.2f}", "time": self.utc(EPOCH + row["t"]),
                "values": values, "alarms": alarms}

    def ingest(self, row):
        """One BMS scan of every device through the real service; returns the public events."""
        events = []
        for device in self.points["devices"]:
            raw = self.raw(row, device)
            event = self.service.edge.transform(raw)  # what the bus will publish
            self.service.ingest(dict(raw, config_revision=self.service.config_revision))
            self.model.apply(event)
            events.append(event)
        return events

    def snapshot(self):
        packet = self.service.bus.subscribe().get_nowait()  # snapshot: catalog + view + retained events
        return {"rows": self.presentation_rows(self.model, packet["catalog"], packet["view"]), "stale": False}, packet["view"]


def open_stage(path):
    from pxr import Usd
    stage = Usd.Stage.Open(str(path))
    if stage is None:
        sys.exit(f"Cannot open {path}")
    return stage


def cmd_scan(a, repo):
    p = Pipeline(repo, a.csv)
    row = p.row(a.t)
    print(f"# BMS scan at t={row['t']:.2f} s from {Path(p.origin).name}")
    print(f"# CSV columns: n1={row['n1']:.1f} rpm, V1={row['V1']:.2f} m3/h, alarm={row['alarm']:g}, "
          f"n2={row['n2']:.1f} rpm, T_tcs_sup={row['T_tcs_sup']:.2f} degC")
    for device in p.points["devices"]:
        print(json.dumps(p.raw(row, device), indent=2))


def cmd_event(a, repo):
    p = Pipeline(repo, a.csv)
    row = p.row(a.t)
    device = next(d for d in p.points["devices"] if d["id"] == a.device)
    print(json.dumps(p.service.edge.transform(p.raw(row, device)), indent=2))


def cmd_transitions(a, repo):
    p = Pipeline(repo, a.csv)
    tracker = p.faults.Tracker()
    print(f"# {len(p.rows)} BMS scans x {len(p.points['devices'])} devices from {Path(p.origin).name}")
    count = 0
    for row in p.rows:
        for device in p.points["devices"]:
            samples = p.decode(p.service.edge.transform(p.raw(row, device)))
            count += 1
            for f in tracker.feed(samples, p.view):
                print(f"t={row['t']:7.2f} s  {f['source']}/{f['id']}  {f['code']} {f['name']:<16} "
                      f"{f['before'].upper():>6} -> {f['after'].upper():<6} ({p.faults.format_value(f)})")
    print(f"# {count} public events decoded; transitions from faults.Tracker")


def cmd_usd(a, repo):
    from clients.usd_client.bindings import UsdBindings, entity_summary
    p = Pipeline(repo, a.csv)
    stage = open_stage(a.stage)
    bindings = UsdBindings(stage)
    for t in a.t_list:
        row = p.row(t)
        p.ingest(row)
        snapshot, view = p.snapshot()
        changes = bindings.update(snapshot, view)
        print(f"## t={row['t']:.2f} s: {len(changes)} value writes")
        if t == a.t_list[0]:
            for (source, source_id), items in sorted(bindings.placements.items()):
                print(f"#  bound {source}/{source_id} -> " + ", ".join(f"{i['path']} ({i['role']})" for i in items))
            print(f"#  entities counted once: {entity_summary(bindings.placements)}")
        for identity in (P101, P102, CDU):
            for placement in bindings.placements.get(identity, []):
                prim = stage.GetPrimAtPath(placement["path"])
                values = {attr.GetName(): round(attr.Get(), 2) for attr in prim.GetAttributes()
                          if attr.GetName().startswith("aif:runtime:") and attr.Get() is not None}
                colors = {path.rsplit("/", 1)[-1]: tuple(round(c, 3) for c in bindings.colors.last_colors[path])
                          for path, owner in bindings.colors.targets.items()
                          if owner == identity and (path == placement["path"]
                                                    or path.startswith(placement["path"] + "/"))}
                print(f"   {placement['path']} ({placement['role']}): {values or 'no values'}  color {colors}")
    if a.export:
        bindings.export(Path(a.export), Path(a.stage).resolve())
        print(f"# exported live_runtime.usda, live_colors.usda, live_view.usda to {a.export}")
    print(f"# scene files untouched; session sublayers: "
          + ", ".join(Path(s).name if not s.startswith("anon:") else s.split(":")[-1]
                      for s in stage.GetSessionLayer().subLayerPaths))
    bindings.close()


def cmd_survives(a, repo):
    from pxr import Sdf, Usd
    from clients.usd_client.bindings import UsdBindings, entity_summary
    p = Pipeline(repo, a.csv)
    p.ingest(p.row(150.0))
    snapshot, view = p.snapshot()
    old, new = "/AIF/Hall1/FWS/Loop1/P_101", "/AIF/Hall1/FWS/Loop1A/P_101_renamed"

    def report(label, ok):
        print(("PASS " if ok else "FAIL ") + label)
        return ok

    results = []
    # 1. Several placements, one entity.
    stage = open_stage(a.stage)
    bindings = UsdBindings(stage)
    bindings.update(snapshot, view)
    summary = entity_summary(bindings.placements)
    print(f"# placements of P-101: {[x['path'] for x in bindings.placements[P101]]}")
    print(f"# entity summary: {summary}")
    results.append(report("P-101 has two placements (3D pump + P&ID symbol) and is counted once",
                          len(bindings.placements[P101]) == 2 and summary["entities"] == 3))
    results.append(report("values go to the physical placement only, never to the symbol",
                          stage.GetPrimAtPath("/AIF/Schematics/FWS_PID/P_101_sym")
                          .GetAttribute("aif:runtime:speed").Get() is None))
    before = bindings.value(P101, "aif:runtime:speed")
    bindings.close()

    # 2. Rename/reparent on a flattened in-memory copy: every opinion moves together.
    flat = Usd.Stage.Open(open_stage(a.stage).Flatten())
    bindings = UsdBindings(flat)
    bindings.update(snapshot, view)
    layer = flat.GetRootLayer()
    Sdf.CreatePrimInLayer(layer, "/AIF/Hall1/FWS/Loop1A").specifier = Sdf.SpecifierDef
    edit = Sdf.BatchNamespaceEdit()
    edit.Add(old, new)
    layer.Apply(edit)
    bindings.update(snapshot, view)  # the scene notice marked the table dirty: rematch by source ID
    after = bindings.value(P101, "aif:runtime:speed")
    print(f"# after the move: {[x['path'] for x in bindings.placements[P101]]}, speed {after[1]:.1f} rpm")
    results.append(report(f"renamed {old} -> {new}: same binding, same value",
                          after[0] == new and abs(after[1] - before[1]) < 1e-3))
    results.append(report("nothing is defined at the old path any more",
                          not (flat.GetPrimAtPath(old) and flat.GetPrimAtPath(old).IsDefined())))
    bindings.close()

    # 3. Rename in ONE layer of the layered scene: path-keyed overs elsewhere are orphaned.
    stage = open_stage(a.stage)
    planned = next(l for l in stage.GetUsedLayers() if l.identifier.endswith("as_planned.usda"))
    from pxr import UsdUtils
    folder = Path(a.stage).resolve().parent
    copy = Sdf.Layer.CreateAnonymous("as_planned_renamed.usda")
    copy.TransferContent(planned)
    # An anonymous layer has no folder: anchor its relative references to the checkpoint.
    UsdUtils.ModifyAssetPaths(copy, lambda path: str(folder / path) if path.startswith("./") else path)
    edit = Sdf.BatchNamespaceEdit()
    edit.Add(old, old + "_renamed")
    copy.Apply(edit)
    root = Sdf.Layer.CreateAnonymous("renamed_root.usda")
    root.subLayerPaths = [str(folder / "bms_overlay.usda"), str(folder / "as_built.usda"),
                          str(folder / "schematics.usda"), copy.identifier]
    renamed = Usd.Stage.Open(root)
    bindings = UsdBindings(renamed)
    bindings.update(snapshot, view)
    print(f"# planner renamed P_101 in as_planned.usda only: P-101 placements now "
          f"{[x['path'] for x in bindings.placements.get(P101, [])]}")
    results.append(report("the 3D pump lost its BMS binding: as_built.usda still says over P_101",
                          old + "_renamed" not in [x["path"] for x in bindings.placements.get(P101, [])]
                          and not renamed.GetPrimAtPath(old).IsDefined()))
    bindings.close()

    # 4. As serviced: another physical unit in the same BMS slot.
    if a.serviced:
        serviced = open_stage(a.serviced)
        bindings = UsdBindings(serviced)
        bindings.update(snapshot, view)
        unit = serviced.GetPrimAtPath(old).GetAssetInfo()["sourceIds"]["wilo_asset"]["id"]
        print(f"# as serviced: P_101 is now {unit.rsplit('/', 1)[-1]}")
        results.append(report("as serviced: new serial, BMS binding and placements unchanged",
                              unit.endswith("SN-A1003") and [x["path"] for x in bindings.placements[P101]]
                              == [old, "/AIF/Schematics/FWS_PID/P_101_sym"]))
        bindings.close()
    return 0 if all(results) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", help="checkout of perfectproducts/two-pump-bindings")
    parser.add_argument("--csv", help="results.csv to replay (default: the repository's sim/out/results.csv)")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("scan")
    s.add_argument("--t", type=float, default=150.0)
    e = sub.add_parser("event")
    e.add_argument("--t", type=float, default=190.0)
    e.add_argument("--device", default="fws-bms:device/3001")
    sub.add_parser("transitions")
    u = sub.add_parser("usd")
    u.add_argument("--t", type=float, action="append", dest="t_list", required=True)
    u.add_argument("--stage", required=True)
    u.add_argument("--export")
    v = sub.add_parser("survives")
    v.add_argument("--stage", required=True)
    v.add_argument("--serviced")
    a = parser.parse_args()
    repo = load_repo(a.repo)
    return {"scan": cmd_scan, "event": cmd_event, "transitions": cmd_transitions,
            "usd": cmd_usd, "survives": cmd_survives}[a.command](a, repo) or 0


if __name__ == "__main__":
    sys.exit(main())
