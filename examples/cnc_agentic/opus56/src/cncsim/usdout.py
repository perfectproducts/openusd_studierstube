"""Milling FMU mesh stream -> OpenUSD animation (one mesh per brick, samples only where a brick changes)."""
import struct
import numpy as np
from pxr import Usd, UsdGeom, UsdShade, Vt, Sdf, Gf, Tf

def read_stream(path):
    """yields (tag, [(brick, points mm, normals, quads)])"""
    with open(path, "rb") as f:
        assert f.read(4) == b"CNCM"; f.read(32)
        while (h := f.read(8)):
            tag, n = struct.unpack("<2i", h); L = []
            for _ in range(n):
                b, nv, nq = struct.unpack("<3i", f.read(12)); p = np.frombuffer(f.read(12 * nv), "<f4").reshape(-1, 3); m = np.frombuffer(f.read(12 * nv), "<f4").reshape(-1, 3); q = np.frombuffer(f.read(16 * nq), "<i4"); L.append((b, p, m, q))
            yield tag, L

def write_workpiece(stream, out, fps, material=None):
    """tag 0 is the raw stock, tag k the state at output frame k-1 (0-based)"""
    st = Usd.Stage.CreateNew(str(out)); UsdGeom.SetStageMetersPerUnit(st, 1.0); UsdGeom.SetStageUpAxis(st, "Z"); st.SetTimeCodesPerSecond(fps); st.SetFramesPerSecond(fps)
    root = UsdGeom.Xform.Define(st, "/Workpiece"); st.SetDefaultPrim(root.GetPrim()); Usd.ModelAPI(root).SetKind("component"); UsdGeom.Scope.Define(st, "/Workpiece/Bricks"); P = {}; end = 0; nq = 0
    def setv(e, t, p, n, q):
        c = Vt.IntArray.FromNumpy(np.full(len(q) // 4, 4, np.int32)); e["v"] = (Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(p)), Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(n)), Vt.IntArray.FromNumpy(np.ascontiguousarray(q)), c)
        ext = Vt.Vec3fArray([Gf.Vec3f(*map(float, p.min(0))), Gf.Vec3f(*map(float, p.max(0)))]) if len(p) else Vt.Vec3fArray([Gf.Vec3f(0), Gf.Vec3f(0)]); e["v"] += (ext,); put(e, t)
    def put(e, t):
        for a, v in zip(e["a"], e["v"]): a.Set(v, t)
        e["t"] = t
    with Sdf.ChangeBlock() if False else _null():
        for tag, L in read_stream(stream):
            t = max(tag - 1, 0); end = max(end, t)
            for b, p, n, q in L:
                e = P.get(b)
                if e is None:
                    if not len(q): continue
                    g = UsdGeom.Mesh.Define(st, f"/Workpiece/Bricks/b{b:05d}"); g.CreateSubdivisionSchemeAttr("none"); g.CreateDoubleSidedAttr(False); g.SetNormalsInterpolation("vertex"); e = P[b] = {"a": (g.CreatePointsAttr(), g.CreateNormalsAttr(), g.CreateFaceVertexIndicesAttr(), g.CreateFaceVertexCountsAttr(), g.CreateExtentAttr()), "t": None}
                    if t > 0: e["v"] = tuple(type(x)() for x in (Vt.Vec3fArray(), Vt.Vec3fArray(), Vt.IntArray(), Vt.IntArray())) + (Vt.Vec3fArray([Gf.Vec3f(0), Gf.Vec3f(0)]),); put(e, 0)
                if e["t"] is not None and e["t"] < t - 1: put(e, t - 1)   # hold: no interpolation between unrelated topologies
                setv(e, t, p / 1000, n, q); nq += len(q) // 4
    st.SetStartTimeCode(0); st.SetEndTimeCode(end); st.GetRootLayer().Save(); return dict(bricks=len(P), frames=end + 1, quads_written=nq)

class _null:
    def __enter__(s): return s
    def __exit__(s, *a): return False
