"""Start the live print shop in one terminal: edge service, edge monitor, adapter, fleet manager, ERP.

    uv run scripts/run_live.py --contract contracts/base_11          # chapter 11
    uv run scripts/run_live.py --no-edge                             # chapter 10: adapter dry run
    uv run scripts/run_live.py --contract contracts/base_11 --open   # also open both web pages

Each part is its own process, exactly as if you had started them in separate
terminals; the commands are printed so you can do that instead. Ctrl+C stops all.
While it runs, change the contract without restarting anything:

    uv run python reference_sample/reference.py configure --set contracts/base_13 --state .runtime/printer
"""
import argparse
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
STATE = ".runtime/printer"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--contract", default="contracts/base_11", help="the edge's contract directory")
    p.add_argument("--no-edge", action="store_true", help="no edge service: the adapter only maps (chapter 10)")
    p.add_argument("--extruder", action="store_true", help="the fleet manager also publishes extruder records (chapter 15)")
    p.add_argument("--interval", default="3", help="seconds between reports per printer")
    p.add_argument("--open", action="store_true", help="open the fleet manager and the edge monitor in the browser")
    a = p.parse_args()
    py = sys.executable
    steps = []
    if not a.no_edge:
        steps.append(("edge service", [py, "reference_sample/reference.py", "serve", "--config", a.contract, "--state", STATE]))
    steps.append(("edge monitor", [py, "scripts/edge_monitor.py", "--state", STATE]))
    steps.append(("live adapter", [py, "scripts/live_adapter.py", "--state", STATE] + (["--dry-run"] if a.no_edge else [])))
    steps.append(("fleet manager", [py, "scripts/fleet_manager.py", "--interval", a.interval]
                  + (["--extruder"] if a.extruder else [])))
    steps.append(("ERP", [py, "scripts/erp_mock.py"]))
    client = HERE / STATE / "client.json"
    started = time.time()
    procs = []
    try:
        for name, cmd in steps:
            shown = " ".join(["uv run python" if c == py else c for c in cmd])
            print(f"[{name}] {shown}", flush=True)
            procs.append((name, subprocess.Popen(cmd, cwd=HERE)))
            if name == "edge service":
                while not (client.exists() and client.stat().st_mtime >= started - 1):
                    if procs[-1][1].poll() is not None:
                        sys.exit("the edge service did not start (is the contract valid?)")
                    time.sleep(0.1)
        time.sleep(1.0)
        print("\n  fleet manager  http://127.0.0.1:8710/\n  edge monitor   http://127.0.0.1:8720/"
              "\n  ERP            http://127.0.0.1:8730/  (from chapter 16)\n", flush=True)
        if not a.no_edge:
            print(f"  consumers can follow the edge with --state {STATE}, for example:\n"
                  f"  uv run scripts/live_state.py listen checkpoints/14/twin.usda --state {STATE}\n", flush=True)
        if a.open:
            webbrowser.open("http://127.0.0.1:8710/")
            webbrowser.open("http://127.0.0.1:8720/")
        print("Ctrl+C stops everything.", flush=True)
        while all(proc.poll() is None for _, proc in procs):
            time.sleep(0.3)
        for name, proc in procs:
            if proc.poll() is not None:
                print(f"{name} exited with code {proc.returncode}; stopping the rest.", flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        for _, proc in reversed(procs):
            if proc.poll() is None:
                proc.terminate()
        for _, proc in procs:
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()
