"""Write the offline event files that chapters 12-17 (and the hands-on recap) read.

Each file is produced by the offline edge stand-in (scripts/offline_edge.py) from the
simulated native readings in contracts/readings/, with the chapter's contract:

    uv run scripts/make_events.py 13        # writes out/ch13_events.jsonl
    uv run scripts/make_events.py shift     # a simulated shift for the dashboard and the historian
    uv run scripts/make_events.py all       # every chapter

The offline_edge.py commands are printed, so you can see (and run) them yourself.
"""
import json
import math
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "out"
FARM, EXTRUDER, ERP = ("contracts/adapters/print_farm.json", "contracts/adapters/print_farm_extruder.json",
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
    edge("ch15_events.jsonl", "contracts/base_14", EXTRUDER, "contracts/readings/ch15_extruder.jsonl", "contracts/extruder_15")


def ch16():
    # chapter 16 continues the stream: the last chamber reading, the nozzle readings, then the ERP record
    last14 = edge("ch14_events.jsonl", "contracts/base_14", FARM, "contracts/readings/ch14_print_farm.jsonl")
    last14 = last14.splitlines()[-1] + "\n"
    nozzle = edge("ch15_events.jsonl", "contracts/base_14", EXTRUDER, "contracts/readings/ch15_extruder.jsonl",
                  "contracts/extruder_15")
    erp = edge("ch16_erp.jsonl", "contracts/base_14", ERP, "contracts/readings/ch16_erp.jsonl",
               "contracts/extruder_15", "contracts/erp_16")
    # the worker swaps the spool; the printer recognises the new one and reports it
    swap = edge("ch16_swap.jsonl", "contracts/base_14", EXTRUDER, "contracts/readings/ch16_spool_swap.jsonl",
                "contracts/extruder_15", "contracts/erp_16")
    write("ch16_events.jsonl", last14 + nozzle + erp + swap)


def ch17():
    edge("ch17_events.jsonl", "contracts/base_17", FARM, "contracts/readings/ch17_print_farm.jsonl")


SHIFT_MOMENT = "2026-11-26T14:30:00Z"  # the moment the consumers page looks at: PRN-01 in alarm
SHIFT_MOMENT_FILE = "shift_1430.jsonl"


def shift_temperature(printer, minutes):
    """Simulated chamber temperature, minutes after 06:00. Deterministic, so the docs stay stable."""
    if printer == "PRN-01":
        base = 50 + 2.5 * math.sin(minutes / 47)
        excursion = 16 * math.exp(-((minutes - 510) / 35) ** 2)  # extraction falters around 14:30
        return round(base + excursion, 1)
    if 360 <= minutes < 420:  # 12:00-13:00: PRN-02 is idle between two jobs, the chamber cools down
        return round(42 - 14 * math.sin(math.pi * (minutes - 360) / 60), 1)
    return round(42 + 2 * math.sin(minutes / 61 + 1), 1)


def shift():
    """One simulated shift, 06:00-18:00, a reading per printer every 10 minutes."""
    start = datetime(2026, 11, 26, 6, 0)
    lines, number = [], 0
    for minutes in range(0, 12 * 60 + 1, 10):
        for printer in ("PRN-01", "PRN-02"):
            number += 1
            lines.append(json.dumps({"printer": printer, "reading": f"pf-s{number:04d}",
                                     "observed_at": (start + timedelta(minutes=minutes)).isoformat() + "Z",
                                     "chamber_temp": shift_temperature(printer, minutes)}, separators=(",", ":")))
    readings = HERE / "contracts/readings/shift_print_farm.jsonl"
    readings.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {readings.relative_to(HERE).as_posix()} ({len(lines)} readings)")
    events = edge("shift_events.jsonl", "contracts/base_17", FARM, "contracts/readings/shift_print_farm.jsonl")
    # the same stream, cut off at 14:30, for the OpenUSD client's picture of that moment
    write(SHIFT_MOMENT_FILE, "".join(line + "\n" for line in events.splitlines()
                                     if json.loads(line)["time"] <= SHIFT_MOMENT))


CHAPTERS = {"12": ch12, "13": ch13, "14": ch14, "15": ch15, "16": ch16, "17": ch17, "shift": shift}


def main(argv):
    if not argv or any(a not in CHAPTERS and a != "all" for a in argv):
        sys.exit(f"usage: make_events.py {{{','.join(CHAPTERS)},all}} ...")
    OUT.mkdir(exist_ok=True)
    for chapter in (CHAPTERS if "all" in argv else argv):
        CHAPTERS[chapter]()


if __name__ == "__main__":
    main(sys.argv[1:])
