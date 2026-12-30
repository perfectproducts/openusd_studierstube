"""Simulation-driven feed optimisation: lowers F per block until load and cutting force stay within limits."""
import re, sys, pathlib
import numpy as np
from .cosim import simulate, tool_table

def optimise(program, tools=None, max_load=75.0, max_force=1800.0, voxel=0.7, rounds=5, mc=0.25, fmin=120):
    p = pathlib.Path(program); lines = p.read_text().split("\n")
    for k in range(rounds):
        r = simulate(p, voxel=voxel, tools=tools); w = np.ones(5) / 5; ln = r["programLine"].astype(int)
        u = np.maximum(np.convolve(r["spindleLoad"], w, "same") / max_load, np.convolve(r["cuttingForce"], w, "same") / max_force); peak = np.zeros(len(lines) + 2); np.maximum.at(peak, ln, u)
        over = [i for i in np.nonzero(peak > 1.02)[0]]; print(f"round {k}: {len(over)} blocks over limit, peak {peak.max():.2f}, time {r['t'][-1]:.0f} s", flush=True)
        n = 0
        for i in over:
            m = re.search(r" F(\d+)", lines[i - 1])
            if not m: continue
            f = max(fmin, int(int(m[1]) * (0.95 / peak[i]) ** (1 / (1 - mc))))
            if f < int(m[1]): lines[i - 1] = lines[i - 1][:m.start()] + f" F{f}" + lines[i - 1][m.end():]; n += 1
        if not n: break
        p.write_text("\n".join(lines))
    return r
if __name__ == "__main__": optimise(sys.argv[1], tool_table(sys.argv[2] if len(sys.argv) > 2 else None))
