"""FMI co-simulation master: controller FMU -> milling FMU (fixed communication step)."""
import json, pathlib, shutil, tempfile, time
import numpy as np
from fmpy import read_model_description, extract
from fmpy.fmi2 import FMU2Slave
ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = ROOT / "fmu/dist"

class Fmu:
    def __init__(self, name, path=None, **start):
        path = str(path or DIST / f"{name}.fmu"); self.md = read_model_description(path); self.dir = extract(path)
        self.vr = {v.name: (v.type, v.valueReference) for v in self.md.modelVariables}; self.messages = []
        self.f = FMU2Slave(guid=self.md.guid, unzipDirectory=self.dir, modelIdentifier=self.md.coSimulation.modelIdentifier, instanceName=name)
        self.f.instantiate(); self.open = True
        for k, v in start.items(): self.set(k, v)
        try: self.f.setupExperiment(startTime=0.0); self.f.enterInitializationMode(); self.f.exitInitializationMode()
        except Exception as e:
            msg = self.get("message") if "message" in self.vr else ""; self.close(False); raise RuntimeError(f"{name}: {msg or e}") from None
    def set(self, k, v):
        t, r = self.vr[k]
        {"Real": self.f.setReal, "Integer": self.f.setInteger, "Boolean": self.f.setBoolean, "String": self.f.setString}[t]([r], [str(v) if t == "String" else v])
    def get(self, k):
        t, r = self.vr[k]
        v = {"Real": self.f.getReal, "Integer": self.f.getInteger, "Boolean": self.f.getBoolean, "String": self.f.getString}[t]([r])[0]
        return v.decode() if isinstance(v, bytes) else v
    def group(self, *names): return [self.vr[n][1] for n in names]
    def step(self, t, h): self.f.doStep(currentCommunicationPoint=t, communicationStepSize=h)
    def close(self, terminate=True):
        if not self.open: return
        self.open = False
        if terminate: self.f.terminate()
        self.f.freeInstance(); shutil.rmtree(self.dir, ignore_errors=True)

REC = ["x", "y", "z", "jointX", "jointY", "jointZ", "spindleSpeed", "feed", "toolRadius", "toolLength", "toolCornerRadius", "progress"]
RECI = ["toolNumber", "programLine"]; RECB = ["rapid", "toolChanging", "finished", "coolantOn"]
MREC = ["removedVolume", "removalRate", "spindleLoad", "cuttingForce", "torque"]

def tool_table(path=None):
    """flutes / cutting length / point angle per tool number; Klartext TOOL DEF carries only L and R"""
    p = pathlib.Path(path) if path else None
    return {int(k): v for k, v in json.loads(p.read_text()).items()} if p and p.exists() else {}

def simulate(program, dt=0.02, frames=None, voxel=0.4, tools=None, stock_file=None, stock_shape=0, mesh_stream=None, result=None, max_time=36000, mill=True, controller=None, milling=None, verbose=False, stock_bounds=None):
    """frames: increasing simulation times at which a mesh frame is written, or None. Returns dict of arrays."""
    c = Fmu("VHF680_Controller", programFile=pathlib.Path(program).resolve(), **(controller or {})); m = None; tt = tools or {}
    try:
        b = [c.get(n) for n in ("stockMinX", "stockMinY", "stockMinZ", "stockMaxX", "stockMaxY", "stockMaxZ")]; b = stock_bounds or b
        if mill:
            p = dict(voxelSize=voxel, stockShape=2 if stock_file else stock_shape, **dict(zip(("stockMinX", "stockMinY", "stockMinZ", "stockMaxX", "stockMaxY", "stockMaxZ"), b)))
            if stock_file: p["stockFile"] = pathlib.Path(stock_file).resolve()
            if mesh_stream: p["meshStream"] = pathlib.Path(mesh_stream).resolve()
            if result: p["resultFile"] = pathlib.Path(result).resolve()
            p.update(milling or {}); m = Fmu("CNC_Milling_SDF", **p)
            min_ = m.group("x", "y", "z", "toolRadius", "toolCornerRadius", "toolLength", "spindleSpeed"); mout = m.group(*MREC); mi = m.group("flutes", "meshTrigger"); mrap = m.group("rapid"); mcol = m.group("collision", "rapidInMaterial"); tg = m.group("cuttingLength", "toolPointAngle")
        cr, ci, cb = c.group(*REC), c.group(*RECI), c.group(*RECB); rows = []; t = 0.0; n = 0; fi = 0; last = -1; t0 = time.time(); fr = []
        if frames is not None:
            frames = list(frames)
        while t < max_time:
            c.step(t, dt); R = c.f.getReal(cr); I = c.f.getInteger(ci); Bv = c.f.getBoolean(cb); n += 1; t = n * dt; row = [t, *R, *I, *Bv]
            if m:
                m.f.setReal(min_, [R[0], R[1], R[2], R[8], R[10], R[9], R[6]]); m.f.setBoolean(mrap, [Bv[0]])
                if I[0] != last: q = tt.get(I[0], {}); m.f.setReal(tg, [q.get("cuttingLength", 40.0), q.get("pointAngle", 180.0)]); m.f.setInteger(mi[:1], [q.get("flutes", 4)]); last = I[0]
                k = fi
                while frames is not None and fi < len(frames) and frames[fi] <= t + 1e-9: fi += 1
                if fi != k: m.f.setInteger(mi[1:], [fi]); fr.append((fi, n - 1))
                m.step(t - dt, dt); row += [*m.f.getReal(mout), *m.f.getBoolean(mcol)]
            rows.append(row)
            if verbose and n % 5000 == 0: print(f"  sim {t:7.1f}s  line {I[1]}  {R[11]*100:5.1f} %  wall {time.time()-t0:5.1f}s", flush=True)
            if Bv[2] and (frames is None or fi >= len(frames)): break
        else: raise RuntimeError(f"program did not finish within {max_time} s")
        a = np.array(rows, float); names = ["t", *REC, *RECI, *RECB, *(MREC + ["collision", "rapidInMaterial"] if m else [])]; out = {k: a[:, i] for i, k in enumerate(names)}
        out["blocks"] = pathlib.Path(program).read_text(encoding="utf8", errors="replace").splitlines(); out["bounds"] = b; out["frameRows"] = np.array(fr, int).reshape(-1, 2); out["wall"] = time.time() - t0
        if m: out["stockVolume"] = m.get("stockVolume"); out["remainingVolume"] = m.get("remainingVolume"); m.close()
        c.close(); return out
    finally:
        for f in (c, m):
            if f: f.close(False)
