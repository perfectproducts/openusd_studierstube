"""Run every command shown in the tutorial and store its real output in outputs/.

    uv run scripts/capture_outputs.py --repo <two-pump-bindings>

Local paths are replaced by "." (this folder) and "$TP" (the repository checkout).
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "outputs"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=os.environ.get("TWO_PUMP_REPO"))
    parser.add_argument("--skip-live", action="store_true", help="keep the existing live-run output")
    a = parser.parse_args()
    if not a.repo:
        sys.exit("Pass --repo or set TWO_PUMP_REPO")
    repo = Path(a.repo).resolve()
    OUT.mkdir(exist_ok=True)
    env = dict(os.environ, MSYS_NO_PATHCONV="1", PYTHONIOENCODING="utf-8", TWO_PUMP_REPO=str(repo))

    def clean(text):
        for root, name in ((repo, "$TP"), (HERE, ".")):
            for form in {str(root), str(root).replace("\\", "/")}:
                text = text.replace(form + os.sep, name + "/").replace(form + "/", name + "/").replace(form, name)
        text = re.sub(r"(\$TP|\.)(/[^\s'\"\]]*)", lambda m: m.group(1) + m.group(2).replace("\\", "/"), text)
        return text.replace("\\", "/") if "\\" in text and "anon:" not in text else text

    def run(args, cwd=HERE):
        done = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", env=env)
        return clean(done.stdout + done.stderr)

    def save(name, shown, text):
        (OUT / f"{name}.txt").write_text(f"$ {shown}\n{text.rstrip()}\n", encoding="utf-8", newline="\n")

    def ours(name, *args):
        save(name, "uv run " + " ".join(args), run([sys.executable] + list(args)))

    ours("01_type", "scripts/inspect_scene.py", "checkpoints/01/pump_type.usda", "--tree", "3", "--ids")
    ours("02_tree", "scripts/inspect_scene.py", "checkpoints/02/AIF_Hall1.usda", "--tree", "6")
    ours("03_ids", "scripts/inspect_scene.py", "checkpoints/03/AIF_Hall1.usda", "--ids")
    ours("04_ids", "scripts/inspect_scene.py", "checkpoints/04/AIF_Hall1.usda", "--ids")
    ours("04_stack", "scripts/inspect_scene.py", "checkpoints/04/AIF_Hall1.usda", "--stack", "/AIF/Hall1/FWS/Loop1/P_101")
    ours("05_stack", "scripts/inspect_scene.py", "checkpoints/05/two_pump_bindings.usda",
         "--stack", "/AIF/Hall1/WhiteSpace/Pod1/CDU_01")
    ours("05_muted", "scripts/inspect_scene.py", "checkpoints/05/two_pump_bindings.usda",
         "--mute", "bms_overlay.usda", "--stack", "/AIF/Hall1/WhiteSpace/Pod1/CDU_01")
    ours("05_ids", "scripts/inspect_scene.py", "checkpoints/05/two_pump_bindings.usda", "--ids")
    ours("05_overlay_order", "scripts/overlay_order.py", "checkpoints/05")

    save("06_validate", "python $TP/reference.py validate --config $TP/examples/two_pump",
         run([sys.executable, str(repo / "reference.py"), "validate", "--config", str(repo / "examples/two_pump")], repo))
    ours("07_scan", "scripts/pipeline.py", "scan", "--t", "150")
    ours("07_scan_190", "scripts/pipeline.py", "scan", "--t", "190")

    def alarm_gauges(device, t):
        event = json.loads(run([sys.executable, "scripts/pipeline.py", "event", "--t", str(t), "--device", device]))
        metrics = event["data"]["resourceMetrics"][0]["scopeMetrics"][0]["metrics"]
        return json.dumps([m for m in metrics if m["name"].endswith(".alarm")], indent=2)

    save("08_cdu_alarm", "uv run scripts/pipeline.py event --t 190 --device fws-bms:device/3001   (alarm gauges only)",
         alarm_gauges("fws-bms:device/3001", 190))
    save("08_pump_alarms", "uv run scripts/pipeline.py event --t 190 --device fws-bms:device/2101   (alarm gauges only)",
         alarm_gauges("fws-bms:device/2101", 190))
    ours("09_transitions", "scripts/pipeline.py", "transitions")
    ours("10_usd", "scripts/pipeline.py", "usd", "--t", "150", "--t", "190", "--t", "300",
         "--stage", "checkpoints/10/two_pump_bindings.usda", "--export", "out/ch10")
    runtime = (HERE / "out/ch10/live_runtime.usda").read_text(encoding="utf-8")
    save("10_live_runtime", "type out/ch10/live_runtime.usda   (exported at t=300 s)", runtime)
    if not a.skip_live:
        ours("11_live", "scripts/live_run.py", "--speed", "30")
    ours("12_survives", "scripts/pipeline.py", "survives", "--stage", "checkpoints/12/two_pump_bindings.usda",
         "--serviced", "checkpoints/12/two_pump_bindings_serviced.usda")
    pp = "checkpoints/13/passport"
    ours("13_fields", "scripts/passport.py", "fields", f"{pp}/instances/StratosGIGA2_2204744_SN-A1002.usda")
    table = run([sys.executable, "scripts/passport.py", "fields", f"{pp}/instances/StratosGIGA2_2204744_SN-A1002.usda",
                 "--markdown"])
    (OUT / "13_fields_table.md").write_text(table, encoding="utf-8", newline="\n")
    ours("13_join", "scripts/passport.py", "join", "checkpoints/13/two_pump_bindings.usda", "--passports", pp)
    ours("13_join_serviced", "scripts/passport.py", "join", "checkpoints/13/two_pump_bindings_serviced.usda",
         "--passports", pp)
    ours("13_rules", "scripts/passport.py", "rules", pp)
    ours("validate_examples", "scripts/validate_examples.py", "-v")
    print(f"wrote {len(list(OUT.glob('*.txt')))} files to {OUT}")


if __name__ == "__main__":
    main()
