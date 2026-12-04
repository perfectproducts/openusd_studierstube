"""Watch the pump trip live: the repository's real processes, started for you.

Starts, from a checkout of perfectproducts/two-pump-bindings:

1. ``reference.py demo --no-console``  service (edge + event bus) and the BMS replay
2. ``reference.py console --transitions``  fault-code transitions only
3. ``reference.py usd --stage <our checkpoint>``  the headless USD client on this tutorial's scene

Each runs as its own process with its own log in ``out/live/``; they only share the
service's state folder (credentials) and talk over loopback HTTP/SSE.

    uv run scripts/live_run.py --repo <two-pump-bindings> --speed 30

At 30x the 600 s co-simulation takes 20 s. Equivalent manual commands, one per terminal,
are printed at the start.
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", default=os.environ.get("TWO_PUMP_REPO"))
    parser.add_argument("--speed", type=float, default=30.0)
    parser.add_argument("--stage", default=str(HERE / "checkpoints/11/two_pump_bindings.usda"))
    parser.add_argument("--port", type=int, default=9881)
    parser.add_argument("--out", default=str(HERE / "out/live"))
    a = parser.parse_args()
    if not a.repo:
        sys.exit("Pass --repo or set TWO_PUMP_REPO")
    repo, out = Path(a.repo).resolve(), Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    state = out / "state"
    reference = [sys.executable, "-u", str(repo / "reference.py")]
    common = ["--state", str(state)]
    duration = 600.0 / a.speed + 6
    commands = {
        "service": reference + ["demo", "--no-console", "--speed", f"{a.speed:g}", "--port", str(a.port)] + common,
        "console": reference + ["console", "--transitions", "--duration", f"{duration:g}"] + common,
        "usd": reference + ["usd", "--stage", str(Path(a.stage).resolve()), "--usd-out", str(out / "usd"),
                            "--duration", f"{duration:g}"] + common,
    }
    print("# the same, by hand: one terminal each, run with the repository's reference.py:")
    for name, command in commands.items():
        print("#   python $TP/" + " ".join(command[2:]).replace(str(repo) + os.sep, ""))
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    logs = {name: open(out / f"{name}.log", "w", encoding="utf-8") for name in commands}
    procs = {}
    try:
        procs["service"] = subprocess.Popen(commands["service"], cwd=repo, stdout=logs["service"],
                                            stderr=subprocess.STDOUT, env=env)
        deadline = time.monotonic() + 15
        while not (state / "client.json").exists() and time.monotonic() < deadline:
            time.sleep(0.1)
        for name in ("console", "usd"):
            procs[name] = subprocess.Popen(commands[name], cwd=repo, stdout=logs[name],
                                           stderr=subprocess.STDOUT, env=env)
        print(f"# running {duration:.0f} s (replay at {a.speed:g}x) ...", flush=True)
        for name in ("console", "usd"):
            procs[name].wait(timeout=duration + 60)
    finally:
        for proc in procs.values():
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
        for log in logs.values():
            log.close()
        (state / "client.json").unlink(missing_ok=True)
        (state / "producer.json").unlink(missing_ok=True)
    for name in commands:
        print(f"===== {name}.log")
        print((out / f"{name}.log").read_text(encoding="utf-8").rstrip())


if __name__ == "__main__":
    main()
