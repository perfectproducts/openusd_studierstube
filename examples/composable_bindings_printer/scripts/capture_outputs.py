"""Run every offline command shown in the tutorial and store its real output.

The pages include outputs/*.txt verbatim, so what you read is what these
commands printed. Run from this folder with the SimReady printer active:

    uv run scripts/fetch_assets.py
    uv run scripts/capture_outputs.py
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import make_events

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "outputs"
WORK = HERE / "out"
IMG = HERE.parent.parent / "docs" / "examples" / "composable_bindings_printer" / "img"
PY = [sys.executable]


def run(args, stdin=None):
    env = dict(os.environ, MSYS_NO_PATHCONV="1", PYTHONIOENCODING="utf-8")
    done = subprocess.run(PY + args, cwd=HERE, capture_output=True, text=True, encoding="utf-8", env=env, input=stdin)
    text = done.stdout + done.stderr
    for root in {str(HERE), str(HERE).replace("\\", "/")}:
        text = text.replace(root + os.sep, "").replace(root + "/", "").replace(root, ".")
    return text.replace("\\", "/") if "anon:" not in text else text.replace(str(HERE), ".")


def save(name, command, text):
    (OUT / f"{name}.txt").write_text(f"$ {command}\n{text.rstrip()}\n", newline="\n", encoding="utf-8")


def screenshot(page, target, size="1100,430"):
    """Picture of an HTML page with a headless Edge or Chrome, if one is installed."""
    browsers = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Google\Chrome\Application\chrome.exe", "google-chrome", "chromium", "msedge"]
    for browser in browsers:
        try:
            subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={size}",
                            f"--screenshot={target}", page.resolve().as_uri()], check=True, capture_output=True, timeout=60)
            print("wrote", target)
            return
        except (OSError, subprocess.SubprocessError):
            continue
    print(f"skipped {target.name}: no headless Edge or Chrome found")


def cmd(name, *args):
    save(name, "uv run " + " ".join(args), run(list(args)))


def edge(contract, mapping, readings, *adds, target=None):
    args = ["scripts/offline_edge.py", "--contract", contract]
    for extra in adds:
        args += ["--add", extra]
    args += ["--mapping", mapping, "--input", readings]
    text = run(args)
    if target:
        run(args + ["--output", f"out/{target}"])
    return args, text


def main():
    if "vendor" not in (HERE / "assets/printer_detailed.usda").read_text(encoding="utf-8"):
        sys.exit("Switch to the SimReady printer first: uv run scripts/fetch_assets.py")
    OUT.mkdir(exist_ok=True)
    WORK.mkdir(exist_ok=True)
    cmd("01_tree", "scripts/inspect_bindings.py", "checkpoints/01/printer_type.usda", "--tree", "3")
    cmd("02_tree", "scripts/inspect_bindings.py", "checkpoints/02/printer_01.usda", "--tree", "2")
    cmd("03_tree", "scripts/inspect_bindings.py", "checkpoints/03/shopfloor.usda", "--tree", "4")
    cmd("04_inspect", "scripts/inspect_bindings.py", "checkpoints/04/twin.usda")
    cmd("05_inspect", "scripts/inspect_bindings.py", "checkpoints/05/twin.usda")
    cmd("06_inspect", "scripts/inspect_bindings.py", "checkpoints/06/twin.usda")
    cmd("07_stack", "scripts/inspect_bindings.py", "checkpoints/07/twin.usda", "--stack", "/World/Shopfloor/Printer_01")
    cmd("07_mute_erp", "scripts/inspect_bindings.py", "checkpoints/07/twin.usda", "--mute", "erp_binding.usda",
        "--resolve", "erp", "EQ-4711")
    cmd("07_mute_fleet_maintenance", "scripts/inspect_bindings.py", "checkpoints/07/twin.usda",
        "--mute", "fleet_binding.usda", "--mute", "maintenance_binding.usda")
    cmd("07_conflict", "scripts/inspect_bindings.py", "checkpoints/07/twin_conflict.usda")
    cmd("08_index", "scripts/ch08_index.py", "checkpoints/08/twin.usda")
    cmd("09_session", "scripts/live_state.py", "session", "checkpoints/09/twin.usda")

    args = ["scripts/offline_edge.py", "--contract", "contracts/base_11", "--mapping",
            "contracts/adapters/print_farm.json", "--input", "contracts/readings/ch10_print_farm.jsonl", "--ingest-only"]
    save("10_ingest", "uv run " + " ".join(args), json.dumps(json.loads(run(args)), indent=2))
    args, text = edge("contracts/base_11", "contracts/adapters/print_farm.json", "contracts/readings/ch10_print_farm.jsonl")
    save("11_event", "uv run " + " ".join(args), json.dumps(json.loads(text), indent=2))
    args, text = edge("contracts/base_11", "contracts/adapters/print_farm.json", "contracts/readings/ch11_rejected.jsonl")
    save("11_rejected", "uv run " + " ".join(args), text)
    args, text = edge("contracts/base_11", "contracts/adapters/print_farm_extruder.json",
                      "contracts/readings/ch15_extruder.jsonl")
    save("11_undeclared_metric", "uv run " + " ".join(args), text)

    make_events.main(["all"])     # the same event files the pages tell readers to build
    cmd("12_apply", "scripts/live_state.py", "apply", "checkpoints/12/twin.usda", "out/ch12_events.jsonl")
    cmd("12_scenario", "scripts/live_state.py", "apply", "checkpoints/12/twin.usda", "out/ch12_scenario.jsonl")

    text = (WORK / "ch13_events.jsonl").read_text(encoding="utf-8")
    cmd("13_apply", "scripts/live_state.py", "apply", "checkpoints/13/twin.usda", "out/ch13_events.jsonl")
    alarm = json.loads(text.splitlines()[0])["data"]["resourceMetrics"][0]["scopeMetrics"][0]["metrics"][1]
    save("13_alarm_gauge", "(alarm gauge of the first event in out/ch13_events.jsonl)", json.dumps(alarm, indent=2))

    cmd("14_apply", "scripts/live_state.py", "apply", "checkpoints/14/twin.usda", "out/ch14_events.jsonl",
        "--view", "contracts/base_14/view.json", "--snapshot", "out/ch14_snapshot")

    cmd("15_apply", "scripts/live_state.py", "apply", "checkpoints/15/twin.usda", "out/ch15_events.jsonl",
        "--view", "contracts/base_14/view.json")

    cmd("16_apply", "scripts/live_state.py", "apply", "checkpoints/16/twin.usda", "out/ch16_events.jsonl",
        "--view", "contracts/base_14/view.json")

    cmd("17_inspect", "scripts/inspect_bindings.py", "checkpoints/17/twin.usda")
    cmd("17_apply", "scripts/live_state.py", "apply", "checkpoints/17/twin.usda", "out/ch17_events.jsonl",
        "--view", "contracts/base_17/view.json", "--snapshot", "out/ch17_snapshot")

    # the two extra consumers (dashboard, historian) and the OpenUSD client, all on one simulated shift
    run(["scripts/make_events.py", "shift"])
    (WORK / "historian.sqlite").unlink(missing_ok=True)
    cmd("consumers_record", "scripts/historian.py", "record", "out/shift_events.jsonl")
    cmd("consumers_record_again", "scripts/historian.py", "record", "out/shift_events.jsonl")
    cmd("consumers_at", "scripts/historian.py", "at", "print_farm", "PRN-01", "printer.chamberTemperature",
        "2026-11-26T14:32:00Z")
    cmd("consumers_range", "scripts/historian.py", "range", "print_farm", "PRN-01", "printer.chamberTemperature",
        "2026-11-26T13:50:00Z", "2026-11-26T15:00:00Z")
    cmd("consumers_dashboard", "scripts/dashboard.py", "render", "out/shift_events.jsonl",
        "--view", "contracts/base_17/view.json", "--until", make_events.SHIFT_MOMENT)
    cmd("consumers_apply", "scripts/live_state.py", "apply", "checkpoints/17/twin.usda", f"out/{make_events.SHIFT_MOMENT_FILE}",
        "--view", "contracts/base_17/view.json", "--snapshot", "out/shift_snapshot")
    screenshot(WORK / "dashboard.html", IMG / "dashboard_1430.png")
    run(["scripts/dashboard.py", "history", "--view", "contracts/base_17/view.json",
         "--at", make_events.SHIFT_MOMENT, "--output", "out/history.html"])
    screenshot(WORK / "history.html", IMG / "history_1430.png", size="1100,900")

    cmd("18_tree", "scripts/inspect_bindings.py", "checkpoints/18/twin.usda", "--tree", "4")
    cmd("18_variants", "scripts/variant_demo.py", "checkpoints/18/twin.usda")
    cmd("18_without_planning", "scripts/inspect_bindings.py", "checkpoints/18/twin.usda", "--mute", "planning_view.usda")
    cmd("18_asset_local", "scripts/inspect_bindings.py", "checkpoints/18/asset_local/lab.usda")
    validation = run(["scripts/validate_examples.py", "-v"])
    save("validate_examples", "uv run scripts/validate_examples.py -v", validation)
    print(f"wrote {len(list(OUT.glob('*.txt')))} files to {OUT}")


if __name__ == "__main__":
    main()
