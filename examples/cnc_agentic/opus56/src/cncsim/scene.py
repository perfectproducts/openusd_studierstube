"""Compose simulation.usda: machine asset + fixture + tools + animated workpiece + joint motion."""
import math, os, pathlib
import numpy as np
from pxr import Usd, UsdGeom, UsdShade, UsdPhysics, Sdf, Gf, Vt
from .geom import *
from .machine import build_links, head_cable, NAME, ROOT, R as MR

def spindle_angle(rpm, dt):
    """rotation about +Z in degrees; M3 turns clockwise seen from above, i.e. negative about +Z"""
    return -np.cumsum(rpm) * 6 * dt % 360

def fluted(p, R, z0, z1, n=4, helix=38):
    """right-hand helix: going up from the tip the flutes turn counterclockwise seen from above, so M3 cuts and lifts the chips"""
    k = 10; a = np.arange(n * k) / (n * k) * 2 * math.pi; u = (np.arange(n * k) % k) / k; r = R * np.where(u < .12, 1, np.where(u < .3, .94, .60 + .36 * ((u - .3) / .7) ** 2)); m = max(8, int((z1 - z0) / (R * .16))); P = []; F = []; N = n * k
    for j in range(m + 1): z = z0 + (z1 - z0) * j / m; t = (z - z0) * math.tan(math.radians(helix)) / R; P += [(q * math.cos(b + t), q * math.sin(b + t), z) for q, b in zip(r, a)]
    for j in range(m): F += [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for i in range(N)]
    c = len(P); P += [(0, 0, z0 + R * .04), (0, 0, z1)]; F += [(c, (i + 1) % N, i) for i in range(N)] + [(c + 1, m * N + i, m * N + (i + 1) % N) for i in range(N)]; p.add(P, F)

def tool_parts(R, L, cut, flutes, num, R2=0, point=180):
    """tool geometry in metres, spindle nose at z=0, tip at z=-L"""
    q = {k: Part() for k in ("steel", "dark", "carbide", "ring")}; f = lambda z: z - L; s = q["steel"]                       # f: height above tip -> z
    s.lathe([(.022, .055), (.0222, .002), (.0222, 0)][::-1], 48); s.lathe([(0, -.026), (.0315, -.026), (.0315, -.018), (.028, -.0165), (.028, -.0115), (.0315, -.010), (.0315, -.002), (.0222, -.0005)], 72)
    if R >= .016:                                                                                                     # face mill on arbor
        s.lathe([(0, f(.040)), (.020, f(.040)), (.022, f(.044)), (.022, -.05), (.0245, -.047), (.0245, -.026), (0, -.026)], 72); q["dark"].lathe([(.0246, -.046), (.0252, -.045), (.0252, -.030), (.0246, -.029)], 72)
        n = 72; q["ring"].lathe([(0, f(.0035)), (R - .004, f(.0035)), (R - .0012, f(.006)), (R - .001, f(.016)), (.021, f(.036)), (.020, f(.042)), (0, f(.042))], n)
        for i in range(max(3, flutes)): a = 2 * math.pi * i / max(3, flutes); m = np.eye(4); c, d = math.cos(a), math.sin(a); m[:3, :3] = [[c, -d, 0], [d, c, 0], [0, 0, 1]]; q["carbide"].box((R - .009, -.0022, f(0)), (R, .0022, f(.009)), .0006, m)
    else:
        top = max(cut + .006, L * .36); hr = max(.0125, min(.0225, R * 2.2 + .0095)); s.lathe([(0, f(top + .014)), (hr * .985, f(top + .014)), (hr, f(top + .015)), (hr, -.0275), (hr + .002, -.026), (0, -.026)], 72)
        q["dark"].lathe([(R, f(top)), (max(R + .002, hr * .66), f(top)), (hr * .985, f(top + .014)), (0, f(top + .014))], 72); fl = max(cut, 2 * R)
        if point < 179 or R2 >= R * .99: tipz = R / math.tan(math.radians(point / 2)) if point < 179 else R; q["carbide"].lathe([(0, f(0)), (R, f(tipz))] if point < 179 else [(R * math.sin(t), f(R - R * math.cos(t))) for t in np.linspace(0, math.pi / 2, 12)], 32); fluted(q["carbide"], R, f(tipz), f(fl), 2 if point < 179 else flutes, 30)
        else: fluted(q["carbide"], R, f(0), f(fl), flutes)
        q["steel"].cyl((0, 0, f(fl - .0005)), (0, 0, f(top + .001)), R * .995, 32, .0002); q["ring"].cyl((0, 0, f(top - .0035)), (0, 0, f(top + .0002)), R * 1.05, 32, .0002)
    return q

def vise(b, datum):
    """two-jaw centring vise clamping the stock in X; b: stock bounds in mm, result in table coordinates (m)"""
    lo, hi = (np.array(b[:3]) + datum) / 1000, (np.array(b[3:]) + datum) / 1000; q = {k: Part() for k in ("steel", "dark", "bolt")}; cy = (lo[1] + hi[1]) / 2; w = min(.075, (hi[1] - lo[1]) / 2 + .01); z = lo[2]; g = min(.010, (hi[2] - lo[2]) * .5); B = max(.02, z - .055)
    q["dark"].box((lo[0] - .14, cy - w, 0), (hi[0] + .14, cy + w, min(.045, z * .4)), .003); cx = (lo[0] + hi[0]) / 2
    for s, x in ((-1, lo[0]), (1, hi[0])):
        t = z + g; o = [(x, z - .002), (x, t), (x + s * .012, t), (x + s * .075, max(.05, t - .055)), (x + s * .12, max(.046, t - .085)), (x + s * .12, min(.045, z * .4)), (x - s * .012, min(.045, z * .4)), (x - s * .012, z - .002)]
        q["steel"].prism(o if s < 0 else o[::-1], 1, cy - w, cy + w); n = np.array([s * .055, 0, .063]); n /= np.linalg.norm(n)
        for y in (-.6, .6): c = np.array([x + s * .046, cy + y * w, t - .0292]); q["bolt"].cyl(c - n * .001, c + n * .0006, .0085, 32, .0001); c = np.array([x + s * .046, cy + y * w * .1, t - .0292])
    q["bolt"].cyl((lo[0] - .16, cy, min(.045, z * .4) + .018), (hi[0] + .16, cy, min(.045, z * .4) + .018), .011, 24)
    for x in np.arange(lo[0] + .008, hi[0] - .006, .003): q["bolt"].lathe([(.0108, -.0012), (.0122, 0), (.0108, .0012)], 24, frame((x, cy, min(.045, z * .4) + .018), (1, 0, 0)))
    return q

def pose_keys(t, J, rows, tol=2e-5):
    """Frames alone would cut the corners of the path. Adds the simulation steps between two frames that keep the
    interpolated pose within tol (m) of the simulated one. Returns time codes and step indices; every frame stays a key."""
    tc, ix = [], []
    for i, a in enumerate(rows):
        tc.append(float(i)); ix.append(int(a)); b = int(rows[i + 1]) if i + 1 < len(rows) else a
        if b - a < 2: continue
        todo, add = [(int(a), b)], []
        while todo:
            p, q = todo.pop(); k = np.arange(p + 1, q)
            if not len(k): continue
            w = ((t[k] - t[p]) / (t[q] - t[p]))[:, None]; d = np.abs(J[p] + w * (J[q] - J[p]) - J[k]).max(1); m = int(d.argmax())
            if d[m] > tol: add.append(int(k[m])); todo += [(p, int(k[m])), (int(k[m]), q)]
        for k in sorted(add): tc.append(i + float((t[k] - t[a]) / (t[b] - t[a]))); ix.append(k)
    return np.array(tc), np.array(ix)

def compose(out, sim, frames_rows, fps, workpiece_file, tools, datum=(-50., -75., 170.), asset=None, extra=None):
    out = pathlib.Path(out); asset = pathlib.Path(asset or ROOT / f"out/asset/simready_usd/{NAME}.usd"); st = Usd.Stage.CreateNew(str(out)) if not out.exists() else Usd.Stage.Open(str(out)); st.GetRootLayer().Clear(); T = Sdf.ValueTypeNames
    UsdGeom.SetStageUpAxis(st, "Z"); UsdGeom.SetStageMetersPerUnit(st, 1.0); st.SetTimeCodesPerSecond(fps); st.SetFramesPerSecond(fps); n = len(frames_rows); st.SetStartTimeCode(0); st.SetEndTimeCode(n - 1); W = UsdGeom.Xform.Define(st, "/World"); st.SetDefaultPrim(W.GetPrim())
    m = st.DefinePrim("/World/Machine", "Xform"); m.GetReferences().AddReference(os.path.relpath(asset, out.parent).replace("\\", "/")); L = {l.name: l.o for l in build_links()}; col = {k: sim[k][frames_rows] for k in ("spindleAngle", "toolNumber")}; G = "/World/Machine/Geometry/"
    # replay layer: links follow the recorded joints, so rigid-body simulation is switched off here only
    def move(link, d):
        x = UsdGeom.Xform(st.OverridePrim(G + link)); a = x.GetPrim().GetAttribute("xformOp:translate")
        for c, v in zip(tc, d): a.Set(Gf.Vec3d(*map(float, L[link] + v)), c)
    J = np.c_[sim["jointX"], sim["jointY"], sim["jointZ"]]; tc, ix = pose_keys(np.asarray(sim.get("t", np.arange(len(J))), float), J, frames_rows); tc = tc.tolist(); X, Y, Z = J[ix].T; O = np.zeros(len(ix))
    for p in [q for q in Usd.PrimRange(m) if q.HasAPI(UsdPhysics.RigidBodyAPI)]: UsdPhysics.RigidBodyAPI(p).CreateRigidBodyEnabledAttr(False)
    move("knee_z", np.c_[O, O, Z]); move("table_x", np.c_[X, O, Z])
    for l in ("ram_y", "head_a", "spindle"): move(l, np.c_[O, Y, O])
    # the head cable bends with the ram: one shape per half millimetre, in its own layer
    cf = out.with_name("head_cable.usdc"); cl = Sdf.Layer.FindOrOpen(str(cf)) if cf.exists() else Sdf.Layer.CreateNew(str(cf)); cl.Clear(); cs = Usd.Stage.Open(cl); cs.SetTimeCodesPerSecond(fps); cs.SetFramesPerSecond(fps); cm = UsdGeom.Mesh(cs.OverridePrim(G + "base/visuals/head_cable")); yq = np.round(Y * 2000).astype(int); shp = {}
    for q in np.unique(yq): v = head_cable(q / 2000); shp[q] = [Vt.Vec3fArray.FromNumpy(np.asarray(x, np.float32)) for x in (v[0] - L["base"], v[1], [v[0].min(0) - L["base"], v[0].max(0) - L["base"]])]
    for i, c in enumerate(tc):
        if 0 < i < len(tc) - 1 and yq[i] == yq[i - 1] == yq[i + 1]: continue
        for at, v in zip((cm.CreatePointsAttr(), cm.CreateNormalsAttr(), cm.CreateExtentAttr()), shp[yq[i]]): at.Set(v, c)
    cl.Save(); st.GetRootLayer().subLayerPaths = ["./head_cable.usdc"]
    a = st.GetPrimAtPath(G + "spindle").GetAttribute("xformOp:orient")
    for i in range(n): t = math.radians(col["spindleAngle"][i]) / 2; a.Set(Gf.Quatf(math.cos(t), 0, 0, math.sin(t)), i)
    for j, v in (("joint_x", X), ("joint_y", Y), ("joint_z", Z)):
        p = st.GetPrimAtPath(f"/World/Machine/Joints/{j}"); a, b = p.GetAttribute("drive:linear:physics:targetPosition"), p.GetAttribute("state:linear:physics:position")
        for c, w in zip(tc, v): a.Set(float(w), c); b.Set(float(w), c)
    K = "/World/Looks"; UsdGeom.Scope.Define(st, K); ap = os.path.relpath(asset.parent, out.parent).replace("\\", "/"); kw = dict(mdl="OmniPBR.mdl"); tex = f"./{ap}/textures/" if not ap.startswith(".") else ap + "/textures/"
    M = {"steel": material(st, K + "/tool_steel", (.66, .66, .66), 1, .2, **kw), "dark": material(st, K + "/fixture_dark", (.12, .115, .11), 1, .38, **kw), "carbide": material(st, K + "/carbide", (.34, .35, .38), 1, .25, **kw), "vise": material(st, K + "/vise_steel", (.36, .34, .32), 1, .36, rough_tex=tex + "cast_rough.png", tex_scale=3., **kw), "bolt": material(st, K + "/bolt", (.05, .05, .055), 1, .4, **kw), "work": material(st, K + "/workpiece_steel", (.63, .63, .64), 1, .24, rough_tex=tex + "steel_rough.png", tex_scale=14., project=True, **kw),
         "bronze": material(st, K + "/facemill_body", (.60, .52, .43), 1, .3, **kw), "green": material(st, K + "/ring_green", (.02, .42, .16), 0, .4, **kw), "blue": material(st, K + "/ring_blue", (.01, .12, .55), 0, .4, **kw)}
    TM = G + "spindle/tool_mount/"; used = sorted({int(t) for t in col["toolNumber"] if t > 0})
    for t in used:
        k = np.nonzero(sim["toolNumber"] == t)[0]; Rm = float(sim["toolRadius"][k].max()) / 1000; Lm = float(sim["toolLength"][k[-1]]) / 1000; q = tools.get(t, {}); x = UsdGeom.Xform.Define(st, f"{TM}T{t}"); x.GetPrim().SetDocumentation(q.get("name", f"Tool {t}: R {Rm*1000:g} mm"))
        if Rm <= 0: continue
        for nme, part in tool_parts(Rm, Lm, q.get("cuttingLength", 40) / 1000, q.get("flutes", 4), t, point=q.get("pointAngle", 180)).items():
            if part.f: write_mesh(st, f"{TM}T{t}/{nme}", part, M["bronze"] if nme == "ring" and Rm >= .016 else M["green" if t % 2 == 0 else "blue"] if nme == "ring" else M[nme])
        v = x.CreateVisibilityAttr(); prev = None
        for i in range(n):
            c = "inherited" if int(col["toolNumber"][i]) == t else "invisible"
            if c != prev: v.Set(c, i); prev = c
    WM = G + "table_x/workpiece_mount/"; f = UsdGeom.Xform.Define(st, WM + "Fixture")
    for nme, part in vise(sim["bounds"], np.array(datum)).items(): write_mesh(st, f"{f.GetPath()}/{nme}", part, M["vise"] if nme == "steel" else M[nme])
    w = UsdGeom.Xform.Define(st, WM + "Workpiece"); w.AddTranslateOp().Set(Gf.Vec3d(*[v / 1000 for v in datum])); w.GetPrim().GetReferences().AddReference("./" + pathlib.Path(workpiece_file).name); UsdShade.MaterialBindingAPI.Apply(w.GetPrim()).Bind(M["work"], UsdShade.Tokens.strongerThanDescendants)
    if extra: extra(st, WM)
    st.GetRootLayer().Save(); return st
