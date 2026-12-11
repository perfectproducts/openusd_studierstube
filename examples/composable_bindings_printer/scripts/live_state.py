"""A minimal OpenUSD client for composable bindings (chapters 09, 12, 14, 17, 18).

It joins each public event's key (source system, source ID) to the composed
``assetInfo.sourceIds`` of the stage and writes transient state:

* ``live:<metric>`` floats on the bound prim, in the session layer;
* ``primvars:displayColor`` on ``<bound prim>/StatusLight``, in a private
  anonymous layer under the session layer (as the sample's SceneColors does).

Nothing is ever saved to the persistent layers. This is a teaching client, not
the reference sample's Kit extension (which colors every renderable descendant
of a bound prim, not a StatusLight child).

    # chapter 09: author, inspect and clear session state by hand
    uv run scripts/live_state.py session checkpoints/09/twin.usda

    # chapters 12-17 offline: apply events produced by scripts/offline_edge.py
    uv run scripts/live_state.py apply checkpoints/14/twin.usda out/ch14_events.jsonl \
        --view contracts/base_14/view.json

    # chapters 12-17 live: subscribe to a running reference-sample service
    uv run scripts/live_state.py listen checkpoints/14/twin.usda --state .runtime/printer --duration 30
"""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

from pxr import Usd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eventlib  # noqa: E402
import twinlib  # noqa: E402


class LiveClient:
    def __init__(self, stage, view=None):
        self.stage = stage
        self.view = view or {}
        self.index, problems = twinlib.build_index(stage)
        for problem in problems:
            print("binding problem:", problem)
        self.written = {}  # (system, id) -> set of prim paths we authored state on
        self.latest = {}   # (system, id, metric) -> value

    def colors(self, system, source_id):
        for entry in self.view.get("scene", []):
            if (entry["source"], entry["id"]) == (system, source_id) and "display_color" in entry:
                return entry["display_color"]
        return None

    def apply_event(self, event):
        system, source_id, observed, values, alarms = twinlib.decode_event(event)
        texts = twinlib.event_attributes(event)
        key = (system, source_id)
        for metric, (value, unit) in values.items():
            self.latest[(system, source_id, metric)] = value
        paths = twinlib.resolve(self.index, system, source_id)
        parts = []
        for metric, (value, unit) in values.items():
            text = f"{metric}=missing" if value is None else f"{metric}={value:g} {unit}"
            text += "".join(f" {k}={v}" for k, v in texts.get(metric, {}).items())
            if metric in alarms:
                text += {True: " ALARM", False: " (alarm: no)", None: " (alarm: unknown)"}[alarms[metric]]
            parts.append(text)
        summary = ", ".join(parts)
        if not paths:
            print(f"{observed} {system}/{source_id}: {summary} -> UNMATCHED (no prim carries this ID)")
            self.forget(key)
            return []
        for path in paths:
            for metric, (value, _unit) in values.items():
                twinlib.set_live_value(self.stage, path, metric, value)
                for name, text in texts.get(metric, {}).items():
                    twinlib.set_live_text(self.stage, path, metric, name, text)
            spec = self.colors(system, source_id)
            if spec is not None and spec.get("metric") in values:
                rgb = eventlib.status_color(spec, values[spec["metric"]][0], alarms.get(spec["metric"]))
                twinlib.set_status_color(self.stage, path, rgb)
        self.written.setdefault(key, set()).update(paths)
        print(f"{observed} {system}/{source_id}: {summary} -> {', '.join(str(p) for p in paths)}")
        return paths

    def apply_packet(self, packet):
        """One packet of the stream: a snapshot replaces the state, an event adds to it."""
        if packet["kind"] == "snapshot":
            if "view" in packet:
                self.view = packet["view"] or {}
            print(f"-- snapshot ({packet.get('reason')}), config revision {packet.get('config_revision')}")
            self.reset()
            for event in packet["events"]:
                self.apply_event(event)
        elif packet["kind"] == "event":
            self.apply_event(packet["event"])

    def reset(self):
        """Drop all state this client wrote. A snapshot is the complete current state, so
        whatever is not in it, for example a reading from a later moment, must go."""
        for key in list(self.written):
            self.forget(key, quiet=True)
        self.latest.clear()

    def forget(self, key, quiet=False):
        """A binding disappeared: remove our stale state from prims we wrote to."""
        for path in self.written.pop(key, set()):
            removed = twinlib.clear_live_values(self.stage, path)
            light = self.stage.GetPrimAtPath(path).GetChild("StatusLight")
            if light:
                spec = twinlib.presentation_layer(self.stage).GetPrimAtPath(light.GetPath())
                if spec is not None and "primvars:displayColor" in spec.properties:
                    spec.RemoveProperty(spec.properties["primvars:displayColor"])
            if not quiet:
                print(f"  stale state cleared on {path}: {removed}")

    def rebuild(self):
        """Call after layer muting, variant or other stage changes."""
        self.index, _ = twinlib.build_index(self.stage)
        for key in list(self.written):
            current = set(twinlib.resolve(self.index, *key))
            if not current:
                self.forget(key)
            else:
                self.written[key] = current

    def mute(self, name):
        self.stage.MuteLayer(twinlib.layer_by_name(self.stage, name))
        print(f"-- muted {name}")
        self.rebuild()

    def unmute(self, name):
        for identifier in self.stage.GetMutedLayers():
            if identifier.replace("\\", "/").endswith("/" + name):
                self.stage.UnmuteLayer(identifier)
        print(f"-- unmuted {name}")
        self.rebuild()

    def report(self):
        for path in sorted({p for paths in self.index.values() for p in paths}):
            prim = self.stage.GetPrimAtPath(path)
            live = {a.GetName(): a.Get() for a in prim.GetAttributes() if a.GetName().startswith("live:")}
            light = prim.GetChild("StatusLight")
            color = light.GetAttribute("primvars:displayColor").Get() if light else None
            rgb = tuple(round(c, 3) for c in color[0]) if color else None
            print(f"  {path}: {live or 'no live state'}  StatusLight={rgb}")

    def snapshot(self, folder, stage_path):
        """Write the transient layers to files so usdview can show this moment."""
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        session = self.stage.GetSessionLayer()
        presentation = twinlib.presentation_layer(self.stage)
        presentation.Export(str(folder / "presentation.usda"))
        text = session.ExportToString()
        (folder / "session.usda").write_text(text.replace(f"@{presentation.identifier}@", ""), encoding="utf-8")
        target = os.path.relpath(Path(stage_path).resolve(), folder.resolve()).replace("\\", "/")
        (folder / "view.usda").write_text(
            '#usda 1.0\n(\n    subLayers = [@./session.usda@, @./presentation.usda@, @'
            + target + '@]\n)\n', encoding="utf-8")
        print(f"snapshot written: usdview {folder / 'view.usda'}")


def digest(paths):
    return {Path(p).name: hashlib.sha256(Path(p).read_bytes()).hexdigest()[:12] for p in paths}


def cmd_session(a):
    stage = twinlib.open_stage(a.stage)
    files = [layer.realPath for layer in stage.GetUsedLayers() if layer.realPath]
    before = digest(files)
    path = "/World/Shopfloor/Printer_01"
    twinlib.set_live_value(stage, path, "printer.chamberTemperature", 65.0)  # SIMULATED value
    attr = stage.GetPrimAtPath(path).GetAttribute("live:chamberTemperature")
    print("simulated value in this stage :", attr.Get())
    print("authored in                   :", [s.layer.identifier for s in attr.GetPropertyStack()])
    print("session layer contents:\n" + stage.GetSessionLayer().ExportToString())
    print("persistent files unchanged    :", digest(files) == before)
    fresh = twinlib.open_stage(a.stage)
    print("value in a freshly opened stage:",
          fresh.GetPrimAtPath(path).GetAttribute("live:chamberTemperature").Get())
    print("cleared                       :", twinlib.clear_live_values(stage, path))
    print("value after clearing          :",
          stage.GetPrimAtPath(path).GetAttribute("live:chamberTemperature").Get())


def read_events(path):
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            yield json.loads(line)


def cmd_apply(a):
    stage = twinlib.open_stage(a.stage)
    view = json.loads(Path(a.view).read_text(encoding="utf-8")) if a.view else None
    client = LiveClient(stage, view)
    for name in a.mute:
        client.mute(name)
    for item in read_events(a.events):
        if "mute" in item:      # tutorial scenario directive, not part of any event format
            client.mute(item["mute"])
        elif "unmute" in item:
            client.unmute(item["unmute"])
        elif item.get("kind") in ("snapshot", "event"):
            client.apply_packet(item)
        else:
            client.apply_event(item.get("event", item))
    print("composed state:")
    client.report()
    if a.snapshot:
        client.snapshot(a.snapshot, a.stage)
    return client


def cmd_listen(a):
    credentials = json.loads((Path(a.state) / "client.json").read_text(encoding="utf-8"))
    stage = twinlib.open_stage(a.stage)
    client = LiveClient(stage)
    request = urllib.request.Request(credentials["url"] + "/events",
                                     headers={"Authorization": "Bearer " + credentials["token"]})
    deadline = time.monotonic() + a.duration if a.duration else float("inf")
    print(f"listening to {credentials['url']}/events")
    try:
        with urllib.request.urlopen(request, timeout=10) as stream:
            while time.monotonic() < deadline:
                line = stream.readline()
                if not line:
                    break
                if not line.startswith(b"data: "):
                    continue  # heartbeat
                client.apply_packet(json.loads(line[6:]))
    except KeyboardInterrupt:
        pass  # Ctrl+C: stop listening, report the state below
    print("composed state:")
    client.report()
    if a.snapshot:
        client.snapshot(a.snapshot, a.stage)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("session")
    s.add_argument("stage")
    s.set_defaults(run=cmd_session)
    ap = sub.add_parser("apply")
    ap.add_argument("stage")
    ap.add_argument("events", help="JSON Lines of public events or SSE packets")
    ap.add_argument("--view", help="view.json providing display_color")
    ap.add_argument("--mute", action="append", default=[])
    ap.add_argument("--snapshot", help="folder for a usdview-able snapshot of the session state")
    ap.set_defaults(run=cmd_apply)
    li = sub.add_parser("listen")
    li.add_argument("stage")
    li.add_argument("--state", required=True, help="the service's --state directory")
    li.add_argument("--duration", type=float, default=0)
    li.add_argument("--snapshot")
    li.set_defaults(run=cmd_listen)
    a = p.parse_args()
    a.run(a)


if __name__ == "__main__":
    main()
