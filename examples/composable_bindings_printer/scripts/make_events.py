"""Write the offline event files that chapters 12-17 (and the hands-on recap) read.

Each file is produced by the offline edge stand-in (scripts/offline_edge.py) from the
simulated native readings in contracts/readings/, with the chapter's contract:

    uv run scripts/make_events.py 13        # writes out/ch13_events.jsonl
    uv run scripts/make_events.py all       # every chapter

The offline_edge.py commands are printed, so you can see (and run) them yourself.
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "out"
FARM, NOZZLE, ERP = ("contracts/adapters/print_farm.json", "contracts/adapters/print_farm_nozzle.json",
                     "contracts/adapters/erp.json")


def edge(target, contract, mapping, readings, *adds):
    """Run offline_edge.py for one set of readings and write out/<target>."""
    args = ["scripts/offline_edge.py", "--contract", contract]
    for extra in adds:
        args += ["--add", extra]
    args += ["--mapping", mapping, "--input", readings, "--output", f"out/{target}"]
    print("uv run " + " ".join(args))
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    done = subprocess.run([sys.executable] + args, cwd=HERE, env=env)
    if done.returncode:
        sys.exit(done.returncode)
    return (OUT / target).read_text(encoding="utf-8")


def write(name, text):
    (OUT / name).write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote out/{name}")


def ch12():
    e54 = edge("e54.jsonl", "contracts/base_11", FARM, "contracts/readings/ch12_54.jsonl")
    e65 = edge("e65.jsonl", "contracts/base_11", FARM, "contracts/readings/ch12_65.jsonl")
    write("ch12_events.jsonl", e54 + e65)
    # mute/unmute lines are tutorial directives for live_state.py apply, not part of any event format
    write("ch12_scenario.jsonl", e54 + e65 + '{"mute": "fleet_binding.usda"}\n' + e65
          + '{"unmute": "fleet_binding.usda"}\n' + e65)


def ch13():
    edge("ch13_events.jsonl", "contracts/base_13", FARM, "contracts/readings/ch13_print_farm.jsonl")


def ch14():
    edge("ch14_events.jsonl", "contracts/base_14", FARM, "contracts/readings/ch14_print_farm.jsonl")


def ch15():
    edge("ch15_events.jsonl", "contracts/base_14", NOZZLE, "contracts/readings/ch15_nozzle.jsonl", "contracts/nozzle_15")


def ch16():
    # chapter 16 continues the stream: the last chamber reading, the nozzle readings, then the ERP record
    last14 = edge("ch14_events.jsonl", "contracts/base_14", FARM, "contracts/readings/ch14_print_farm.jsonl")
    last14 = last14.splitlines()[-1] + "\n"
    nozzle = edge("ch15_events.jsonl", "contracts/base_14", NOZZLE, "contracts/readings/ch15_nozzle.jsonl",
                  "contracts/nozzle_15")
    erp = edge("ch16_erp.jsonl", "contracts/base_14", ERP, "contracts/readings/ch16_erp.jsonl",
               "contracts/nozzle_15", "contracts/erp_16")
    write("ch16_events.jsonl", last14 + nozzle + erp)


def ch17():
    edge("ch17_events.jsonl", "contracts/base_17", FARM, "contracts/readings/ch17_print_farm.jsonl")


CHAPTERS = {"12": ch12, "13": ch13, "14": ch14, "15": ch15, "16": ch16, "17": ch17}


def main(argv):
    if not argv or any(a not in CHAPTERS and a != "all" for a in argv):
        sys.exit(f"usage: make_events.py {{{','.join(CHAPTERS)},all}} ...")
    OUT.mkdir(exist_ok=True)
    for chapter in (CHAPTERS if "all" in argv else argv):
        CHAPTERS[chapter]()


if __name__ == "__main__":
    main(sys.argv[1:])
