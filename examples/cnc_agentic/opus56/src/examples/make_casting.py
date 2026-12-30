"""Example workpiece that is not a box: a round flange casting with a hub bore, written as USD (metres)."""
import math, pathlib, numpy as np
from pxr import Usd, UsdGeom
out = pathlib.Path(__file__).with_name("flange_casting.usda"); out.unlink(missing_ok=True); st = Usd.Stage.CreateNew(str(out)); UsdGeom.SetStageUpAxis(st, "Z"); UsdGeom.SetStageMetersPerUnit(st, 1.0)
prof = [(18, -40), (62, -40), (68, -34), (68, -22), (60, -16), (56, 0), (18, 0)]; n = 96; P = []; F = []; m = len(prof)      # (radius, z) in mm, closed profile
for i in range(n): a = 2 * math.pi * i / n; r = 1 + .025 * math.cos(6 * a); P += [((50 + q * (r if q > 20 else 1) * math.cos(a)) / 1000, (50 + q * (r if q > 20 else 1) * math.sin(a)) / 1000, z / 1000) for q, z in prof]
for i in range(n):
    for j in range(m): F.append((i * m + j, (i + 1) % n * m + j, (i + 1) % n * m + (j + 1) % m, i * m + (j + 1) % m))
g = UsdGeom.Mesh.Define(st, "/Casting"); g.CreatePointsAttr(P); g.CreateFaceVertexCountsAttr([4] * len(F)); g.CreateFaceVertexIndicesAttr(np.array(F).ravel().tolist()); g.CreateSubdivisionSchemeAttr("none"); st.SetDefaultPrim(g.GetPrim()); st.GetRootLayer().Save(); print(out)
