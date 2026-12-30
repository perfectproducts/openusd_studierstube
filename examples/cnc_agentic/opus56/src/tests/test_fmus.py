import math, pathlib, numpy as np, pytest
from shapely.geometry import LineString, Point, MultiPoint, box
from cncsim.cosim import Fmu, simulate, ROOT
P = ROOT / "programs"; HEAD = "0 BEGIN PGM T MM\n1 BLK FORM 0.1 Z X+0 Y+0 Z-20\n2 BLK FORM 0.2 X+60 Y+60 Z+0\n3 TOOL DEF 1 L+100 R+5\n4 TOOL CALL 1 Z S3000 F600\n5 L Z+50 R0 FMAX M3\n"
def prog(tmp_path, body): f = tmp_path / "t.h"; f.write_text(HEAD + body + "\n99 END PGM T MM\n"); return f
def mesh(path):
    from pxr import Usd, UsdGeom
    st = Usd.Stage.Open(str(path)); g = UsdGeom.Mesh(st.GetPrimAtPath("/Workpiece/Geometry")); v = np.array(g.GetPointsAttr().Get(), float) * 1000; q = np.array(g.GetFaceVertexIndicesAttr().Get()).reshape(-1, 4); return v, q
def mesh_volume(v, q): t = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; return np.einsum("ij,ij->", a, np.cross(b, c)) / 6
def closed(q): e = np.r_[q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]; n = int(q.max()) + 1; f = np.sort(e[:, 0].astype(np.int64) * n + e[:, 1]); r = np.sort(e[:, 1].astype(np.int64) * n + e[:, 0]); return np.array_equal(f, r)

def test_contour_plate(tmp_path):
    out = tmp_path / "w.usda"; r = simulate(P / "contour_plate.h", voxel=0.5, result=out); part = Point(28, 45).buffer(20, 128).union(Point(60, 72).buffer(12, 128)).union(Point(100, 60).buffer(14, 128)).union(Point(88, 22).buffer(12, 128)).convex_hull
    cut = (r["z"] < -0.5) & (r["feed"] < 301); d = np.array([part.distance(Point(p)) for p in zip(r["x"][cut][::20], r["y"][cut][::20])])
    assert d.min() > 8 - 0.05                                 # RL: tool stays outside the drawing contour
    assert np.mean(np.abs(d - 8) < 0.05) > 0.8                # ... and follows it at one tool radius
    assert abs(r["z"].min() + 15) < 0.02                      # 1 + 2 repeats of 5 mm
    v, q = mesh(out); assert closed(q); assert abs(mesh_volume(v, q) - r["remainingVolume"]) < 2e-3 * r["remainingVolume"]
    assert not r["collision"].any()

def test_drill_flange():
    r = simulate(P / "drill_flange.h", voxel=0.25); assert abs(r["removedVolume"][-1] / (8 * math.pi * 3**2 * 12) - 1) < 0.01
def test_drill_ream_plate():
    r = simulate(P / "drill_ream_plate.h", voxel=0.25); assert set(r["toolNumber"]) - {0} == {1, 2, 3}
    want = 6 * math.pi * (4**2 * 2 + 3**2 * 10 + 2.9**2 * 4); assert abs(r["removedVolume"][-1] / want - 1) < 0.01   # drill goes through the 16 mm plate

@pytest.mark.parametrize("dt", [0.005, 0.05])
def test_slot_volume_independent_of_step(tmp_path, dt):
    r = simulate(prog(tmp_path, "6 L X-10 Y+30 FMAX\n7 L Z-6 FMAX\n8 L X+30 F600\n9 L Z+50 FMAX M30"), dt=dt, voxel=0.4); want = (30 * 10 + math.pi * 25 / 2) * 6; assert abs(r["removedVolume"][-1] / want - 1) < 0.006
def test_sharp_edges(tmp_path):
    out = tmp_path / "w.usda"; simulate(prog(tmp_path, "6 L X-10 Y+30 FMAX\n7 L Z-6 FMAX\n8 L X+75 F600\n9 L Z+50 FMAX M30"), voxel=0.7, result=out); v, q = mesh(out); mid = v[(v[:, 0] > 10) & (v[:, 0] < 50)]
    for e in ((25, 0), (35, 0), (25, -6), (35, -6)): d = np.hypot(mid[:, 1] - e[0], mid[:, 2] - e[1]); assert d.min() < 0.05 # slot edges are reproduced, not chamfered
def test_geometry_functions(tmp_path):
    # RND, CHF, CR, CC/C, CP helix and Q parameters: end points and volume of a helical bore
    r = simulate(prog(tmp_path, "6 FN 0: Q1 = +8\n7 CC X+30 Y+30\n8 L X+38 Y+30 FMAX\n9 L Z+0 FMAX\n10 LBL 1\n11 CP IPA+360 IZ-2 DR+ F2000\n12 CALL LBL 1 REP 4\n13 CP IPA+360 DR+\n14 Q2 = Q1 * 2 + SIN(30)\n15 L IX-Q1 F2000\n16 L Z+50 FMAX\n17 L X+Q2 Y+0 FMAX M30"), voxel=0.3)
    assert abs(r["x"][-1] - 16.5) < 0.02; assert abs(r["removedVolume"][-1] / (math.pi * 13**2 * 10) - 1) < 0.01
def test_compensation_inside_corner(tmp_path):
    r = simulate(prog(tmp_path, "6 L X+30 Y+30 FMAX\n7 L Z-5 F500\n8 APPR LCT X+30 Y+10 R2 RL F800\n9 L X+50\n10 RND R6\n11 L Y+50\n12 L X+10\n13 CHF 8\n14 L Y+10\n15 L X+30\n16 DEP LCT X+30 Y+30 R2\n17 L Z+50 FMAX M30"), voxel=0.3); c = r["z"] < -4.9; assert r["x"][c].max() < 45.02 and r["x"][c].min() > 14.98 and r["y"][c].min() > 14.98 and r["y"][c].max() < 45.02
@pytest.mark.parametrize("body,msg", [("6 L X+500 Y+0 FMAX", "limit switch X"), ("6 CYCL DEF 251 RECHTECKTASCHE", "not supported"), ("6 L X+10 Y+10 FMAX\n7 CC X+30 Y+30\n8 C X+31 Y+30 DR+ F100", "circle end point"), ("6 L X+0 U+5", "unknown word"), ("6 CALL LBL 7", "not found")])
def test_errors_are_reported(tmp_path, body, msg):
    with pytest.raises(RuntimeError, match=msg): simulate(prog(tmp_path, body), mill=False)
def test_holder_collision_and_rapid(tmp_path):
    r = simulate(prog(tmp_path, "6 L X-10 Y+30 FMAX\n7 L Z-15 FMAX\n8 L X+30 FMAX\n9 L Z+50 FMAX M30"), voxel=0.5, tools={1: {"cuttingLength": 5}}); assert r["collision"].any() and r["rapidInMaterial"].any()

def test_tilted_axis_and_ball_nose():
    s = 1 / math.sqrt(2); lo = dict(stockMinX=0., stockMinY=0., stockMinZ=0., stockMaxX=40., stockMaxY=40., stockMaxZ=40.)
    m = Fmu("CNC_Milling_SDF", voxelSize=0.4, **lo); m.set("axisY", -1.0); m.set("axisZ", 0.0); m.set("toolRadius", 4.0); m.set("cuttingLength", 60.0); m.set("spindleSpeed", 3000.0)   # horizontal spindle (head at 90 deg)
    for i, y in enumerate((-20, 10)): m.set("x", 20.0); m.set("y", float(y)); m.set("z", 20.0); m.step(i, 1.0)
    assert abs(m.get("removedVolume") / (math.pi * 16 * 10) - 1) < 0.02; m.close()
    m = Fmu("CNC_Milling_SDF", voxelSize=0.4, **lo); m.set("toolRadius", 6.0); m.set("toolCornerRadius", 6.0); m.set("spindleSpeed", 3000.0); m.set("cuttingLength", 60.0)
    for i, z in enumerate((60, 30)): m.set("x", 20.0); m.set("y", 20.0); m.set("z", float(z)); m.step(i, 1.0)
    assert abs(m.get("removedVolume") / (math.pi * 36 * 4 + 2 / 3 * math.pi * 216) - 1) < 0.01; m.close()

def test_arbitrary_workpiece(tmp_path):
    from cncsim.stock import mesh_to_sdf
    n = 96; a = np.linspace(0, 2 * np.pi, n, endpoint=False); ring = np.c_[30 + 20 * np.cos(a), 30 + 20 * np.sin(a)]; V = [*map(tuple, np.c_[ring, np.full(n, -20.)]), *map(tuple, np.c_[ring, np.zeros(n)]), (30, 30, -20), (30, 30, 0)]
    F = [f for i in range(n) for j in [(i + 1) % n] for f in ((i, j, n + j), (i, n + j, n + i), (2 * n, j, i), (2 * n + 1, n + i, n + j))]
    o = tmp_path / "cyl.obj"; o.write_text("".join(f"v {x} {y} {z}\n" for x, y, z in V) + "".join(f"f {x+1} {y+1} {z+1}\n" for x, y, z in F)); sdf = tmp_path / "s.sdf"; mesh_to_sdf(o, sdf, 0.4)
    r = simulate(prog(tmp_path, "6 L X-10 Y+30 FMAX\n7 L Z-6 FMAX\n8 L X+75 F600\n9 L Z+50 FMAX M30"), stock_file=sdf); area = n / 2 * 400 * math.sin(2 * math.pi / n); assert abs(r["stockVolume"] / (area * 20) - 1) < 0.005
    slot = MultiPoint(ring).convex_hull.intersection(box(-50, 25, 100, 35)).area * 6; assert abs(r["removedVolume"][-1] / slot - 1) < 0.01
