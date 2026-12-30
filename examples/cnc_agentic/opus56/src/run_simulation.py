"""Run any Klartext program on any workpiece and write the result as OpenUSD.

  python run_simulation.py programs/contour_plate.h
  python run_simulation.py part.h --workpiece casting.usd --offset 0 0 -20 --voxel 0.3 --speedup 4
Outputs in out/<program>/: simulation.usda (machine, tools, continuous material removal), final_workpiece.usdc, telemetry.csv, report.json
"""
import argparse, csv, json, pathlib, sys, time
import numpy as np
from cncsim.cosim import simulate, tool_table, ROOT
from cncsim.usdout import write_workpiece
from cncsim import scene

def run(program, out=None, tools=None, workpiece=None, offset=(0, 0, 0), cylinder=False, voxel=0.4, dt=0.02, fps=30, speedup=1.0, frame_times=None, extra=None, milling=None, verbose=True):
    program = pathlib.Path(program); out = pathlib.Path(out or ROOT / "out" / program.stem); out.mkdir(parents=True, exist_ok=True); tt = tool_table(tools); kw = {}
    if workpiece:
        from cncsim.stock import mesh_to_sdf
        lo, hi = mesh_to_sdf(workpiece, out / "stock.sdf", voxel, offset); kw = dict(stock_file=out / "stock.sdf", stock_bounds=[*map(float, lo), *map(float, hi)])
    if frame_times is None: T = simulate(program, dt=dt, mill=False)["t"][-1]; frame_times = np.arange(0, T * fps / speedup + 1) * speedup / fps
    s = out / "surface.bin"; f = out / "final_workpiece.usda"; r = simulate(program, dt=dt, frames=frame_times, voxel=voxel, tools=tt, mesh_stream=s, result=f, stock_shape=int(cylinder), verbose=verbose, milling=milling, **kw)
    from pxr import Usd, UsdGeom
    st = Usd.Stage.Open(str(f)); st.GetRootLayer().Export(str(out / "final_workpiece.usdc")); g = UsdGeom.Mesh(st.GetPrimAtPath("/Workpiece/Geometry")); faces = len(g.GetFaceVertexCountsAttr().Get()); del g, st; f.unlink()
    k = np.searchsorted(r["t"], np.asarray(frame_times) - 1e-9).clip(0, len(r["t"]) - 1); r["spindleAngle"] = scene.spindle_angle(r["spindleSpeed"], dt)
    if (out / "workpiece_anim.usdc").exists(): (out / "workpiece_anim.usdc").unlink()
    a = write_workpiece(s, out / "workpiece_anim.usdc", fps); s.unlink(); scene.compose(out / "simulation.usda", r, k, fps, out / "workpiece_anim.usdc", tt, extra=extra)
    cols = [c for c in r if isinstance(r[c], np.ndarray) and r[c].ndim == 1 and len(r[c]) == len(r["t"])]
    with open(out / "telemetry.csv", "w", newline="") as h: w = csv.writer(h); w.writerow(cols); w.writerows([[f"{r[c][i]:.6g}" for c in cols] for i in range(0, len(r["t"]), 5)])
    rep = dict(program=program.name, machining_time_s=float(r["t"][-1]), simulation_wall_s=round(r["wall"], 1), stock_volume_mm3=r["stockVolume"], removed_volume_mm3=float(r["removedVolume"][-1]), final_volume_mm3=r["remainingVolume"], peak_spindle_load_pct=float(np.convolve(r["spindleLoad"], np.ones(5) / 5, "same").max()), collisions=int(r["collision"].sum()), rapid_cut_steps=int(r["rapidInMaterial"].sum()), final_faces=faces, voxel_mm=voxel, **a)
    (out / "report.json").write_text(json.dumps(rep, indent=1)); r["frame_rows"] = k; return out, r, rep

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("program"); p.add_argument("--tools", help="JSON tool table (flutes, cutting length, point angle)"); p.add_argument("--workpiece", help="closed mesh: usd, obj, stl (mm for obj/stl)"); p.add_argument("--offset", type=float, nargs=3, default=(0, 0, 0)); p.add_argument("--cylinder", action="store_true", help="BLK FORM is the bounding box of a round bar"); p.add_argument("--voxel", type=float, default=.4); p.add_argument("--dt", type=float, default=.02); p.add_argument("--fps", type=float, default=30); p.add_argument("--speedup", type=float, default=1); p.add_argument("--out")
    a = p.parse_args()
    try: o, _, rep = run(**vars(a))
    except (RuntimeError, ValueError, OSError) as e: sys.exit(f"error: {e}")
    print(json.dumps(rep, indent=1)); print("->", o)
