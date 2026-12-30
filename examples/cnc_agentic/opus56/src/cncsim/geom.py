"""Small procedural CAD kernel for the machine: bevelled boxes, prisms, lathes, tubes -> UsdGeom.Mesh / materials."""
import math
import numpy as np
from pxr import Usd, UsdGeom, UsdShade, UsdPhysics, Sdf, Gf, Vt
from shapely.geometry import Polygon, Point
import shapely

class Part:
    """triangle/quad soup of one material on one link; normals from crease angle, box-projected UVs"""
    def __init__(s): s.p, s.f, s.uv, s.n = [], [], [], 0
    def add(s, pts, faces, uv=None):
        pts = np.asarray(pts, float).reshape(-1, 3); s.p.append(pts); s.f += [tuple(int(i) + s.n for i in f) for f in faces]; s.uv += uv if uv is not None else [None] * len(faces); s.n += len(pts); return s
    def box(s, lo, hi, b=0.003, m=None):
        lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float); c = (lo + hi) / 2; h = (hi - lo) / 2; b = min(b, h.min() * 0.49); P, F, K = [], [], {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    for a in range(3): v = np.array([sx, sy, sz]) * (h - b); v[a] = (sx, sy, sz)[a] * h[a]; K[sx, sy, sz, a] = len(P); P.append(v)
        for a in range(3):
            u, w = (a + 1) % 3, (a + 2) % 3
            for t in (-1, 1): F.append([K[(*_s(a, t, u, i, w, j), a)] for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            for i in (-1, 1):
                for j in (-1, 1): F.append([K[(*_s(a, -1, u, i, w, j), u)], K[(*_s(a, 1, u, i, w, j), u)], K[(*_s(a, 1, u, i, w, j), w)], K[(*_s(a, -1, u, i, w, j), w)]])
        F += [[K[sx, sy, sz, a] for a in range(3)] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]; P = np.array(P); G = []
        for f in F: n = np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]]); G.append(f if n @ P[list(f)].mean(0) > 0 else f[::-1])
        return s.add(xf(P + c, m), G)
    def prism(s, poly, axis, a, b, m=None):
        """2D outline (list of points or shapely polygon, holes allowed) extruded along axis; plane axes are the two others in xyz order"""
        q = poly if isinstance(poly, Polygon) else Polygon(poly); q = shapely.geometry.polygon.orient(q); o = [i for i in range(3) if i != axis]; flip = axis == 1; a, b = min(a, b), max(a, b)
        def lift(xy, h): r = np.zeros((len(xy), 3)); r[:, o] = xy; r[:, axis] = h; return r
        for ring in [q.exterior, *q.interiors]:
            c = np.array(ring.coords)[:-1]; n = len(c); F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]; s.add(xf(np.vstack([lift(c, a), lift(c, b)]), m), [f[::-1] for f in F] if flip else F)
        for t in shapely.constrained_delaunay_triangles(q).geoms:
            c = np.array(shapely.geometry.polygon.orient(t).exterior.coords)[:3]; up = (0, 1, 2) if not flip else (2, 1, 0); s.add(xf(lift(c, b), m), [up]); s.add(xf(lift(c, a), m), [up[::-1]])
        return s
    def lathe(s, prof, n=48, m=None, start=0, sweep=2 * math.pi):
        """prof: [(r, z)] with the outside on the right when walking up (+z)"""
        a = start + np.arange(n) * sweep / n; P = []; F = []; k = len(prof)
        for r, z in prof: P += [(r * math.cos(t), r * math.sin(t), z) for t in a]
        for j in range(k - 1):
            for i in range(n):
                q = [j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i]
                if prof[j][0] < 1e-9: q = [q[0], q[2], q[3]]
                elif prof[j + 1][0] < 1e-9: q = [q[0], q[1], q[2]]
                F.append(q)
        return s.add(xf(P, m), F)
    def cyl(s, a, b, r, n=32, bev=0.001, r2=None):
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); r2 = r if r2 is None else r2; e = min(bev, L * .3, r * .5, r2 * .5); return s.lathe([(0, 0), (r - e, 0), (r, e), (r2, L - e), (r2 - e, L), (0, L)], n, frame(a, b - a))
    def tube(s, path, r, n=12):
        P = np.array(path, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; u = np.cross(T[0], [0, 0, 1] if abs(T[0][2]) < .9 else [1, 0, 0]); V, F = [], []; k = len(P); a = np.arange(n) * 2 * math.pi / n
        for p, t in zip(P, T): u = u - t * (u @ t); u /= np.linalg.norm(u); w = np.cross(t, u); V += [p + r * (math.cos(x) * u + math.sin(x) * w) for x in a]
        for j in range(k - 1): F += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
        F += [tuple(range(n))[::-1], tuple((k - 1) * n + i for i in range(n))]; return s.add(V, F)
    def decal(s, c, u, v, w, h):
        """textured quad centred at c, u to the right, v up (seen from outside)"""
        c, u, v = (np.array(x, float) for x in (c, u, v)); u *= w / 2 / np.linalg.norm(u); v *= h / 2 / np.linalg.norm(v); return s.add([c - u - v, c + u - v, c + u + v, c - u + v], [(0, 1, 2, 3)], [[(0, 0), (1, 0), (1, 1), (0, 1)]])

def _s(a, t, u, i, w, j): r = [0, 0, 0]; r[a], r[u], r[w] = t, i, j; return tuple(r)
def xf(p, m): p = np.asarray(p, float).reshape(-1, 3); return p if m is None else p @ m[:3, :3].T + m[:3, 3]
def frame(o, z, x=None):
    z = np.array(z, float); z /= np.linalg.norm(z); x = np.array(x if x is not None else ([1, 0, 0] if abs(z[0]) < .9 else [0, 1, 0]), float); x -= z * (x @ z); x /= np.linalg.norm(x); m = np.eye(4); m[:3, 0] = x; m[:3, 1] = np.cross(z, x); m[:3, 2] = z; m[:3, 3] = o; return m
def rrect(x0, y0, x1, y1, r, n=6): return Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]).buffer(-r, join_style="mitre").buffer(r, quad_segs=n)
def bez(*c, n=24): c = np.array(c, float); t = np.linspace(0, 1, n)[:, None]; k = len(c) - 1; return sum(math.comb(k, i) * (1 - t) ** (k - i) * t ** i * c[i] for i in range(k + 1))
def coil(path, r, turns, n=10):
    P = np.array(path); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = turns * n; s = np.linspace(0, len(P) - 1, N); o = []
    for i, q in enumerate(s): j = min(int(q), len(P) - 2); f = q - j; p = P[j] * (1 - f) + P[j + 1] * f; t = T[j]; u = np.cross(t, [0.31, .95, .1]); u /= np.linalg.norm(u); w = np.cross(t, u); a = i * 2 * math.pi / n; o.append(p + r * (math.cos(a) * u + math.sin(a) * w))
    return o

def write_mesh(stage, path, part, material=None, crease=40, sem=None):
    P = np.vstack(part.p); key = np.round(P * 1e6).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); P = P[first]; F, UV = [], []
    for f, u in zip(part.f, part.uv):
        g = [int(inv[i]) for i in f]; k = [i for i in range(len(g)) if g[i] != g[i - 1]]
        if len(set(g[i] for i in k)) < 3: continue
        F.append([g[i] for i in k]); UV.append(None if u is None else [u[i] for i in k])
    N = []; A = []
    for f in F: v = P[f]; c = sum(np.cross(v[i] - v[0], v[i + 1] - v[0]) for i in range(1, len(f) - 1)); l = np.linalg.norm(c); A.append(l); N.append(c / l if l > 1e-16 else np.array([0, 0, 0.]))
    ok = [i for i in range(len(F)) if A[i] > 1e-14]; F, UV, N, A = [F[i] for i in ok], [UV[i] for i in ok], np.array([N[i] for i in ok]), np.array([A[i] for i in ok]); used, re = np.unique(np.concatenate(F), return_inverse=True); P = P[used]; k = 0
    for f in F:
        for j in range(len(f)): f[j] = int(re[k]); k += 1
    inc = [[] for _ in P]
    for i, f in enumerate(F):
        for v in f: inc[v].append(i)
    cc = math.cos(math.radians(crease)); fn, uv = [], []
    for i, f in enumerate(F):
        ax = int(np.argmax(np.abs(N[i]))); o = [a for a in range(3) if a != ax]
        for j, v in enumerate(f): c = [q for q in inc[v] if N[q] @ N[i] > cc]; n = (N[c] * A[c][:, None]).sum(0); fn.append(n / np.linalg.norm(n)); uv.append(UV[i][j] if UV[i] else tuple(P[v][o] * 4))
    g = UsdGeom.Mesh.Define(stage, path); g.CreateSubdivisionSchemeAttr("none"); g.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(P.astype(np.float32))); g.CreateFaceVertexCountsAttr([len(f) for f in F]); g.CreateFaceVertexIndicesAttr([v for f in F for v in f])
    g.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(np.array(fn, np.float32))); g.SetNormalsInterpolation("faceVarying"); g.CreateExtentAttr(Vt.Vec3fArray.FromNumpy(np.array([P.min(0), P.max(0)], np.float32)))
    UsdGeom.PrimvarsAPI(g).CreatePrimvar("st", Sdf.ValueTypeNames.TexCoord2fArray, "faceVarying"); pv = UsdGeom.PrimvarsAPI(g).GetPrimvar("st"); u, ix = np.unique(np.round(np.array(uv, np.float32), 5), axis=0, return_inverse=True); pv.Set(Vt.Vec2fArray.FromNumpy(u.astype(np.float32))); pv.SetIndices(Vt.IntArray.FromNumpy(ix.ravel().astype(np.int32)))
    if material: UsdShade.MaterialBindingAPI.Apply(g.GetPrim()).Bind(material)
    return g

def material(stage, path, color=(.5, .5, .5), metallic=0., rough=.5, tex=None, rough_tex=None, emissive=None, glass=False, opacity=1., tex_scale=1.0, normal_tex=None, mdl="./materials/cnc_materials.mdl", project=False):
    m = UsdShade.Material.Define(stage, path); s = UsdShade.Shader.Define(stage, path + "/mdl"); T = Sdf.ValueTypeNames; name = "OmniGlass" if glass else "OmniPBR"
    s.CreateImplementationSourceAttr(UsdShade.Tokens.sourceAsset); s.SetSourceAsset(Sdf.AssetPath(mdl), "mdl"); s.SetSourceAssetSubIdentifier(name, "mdl"); s.CreateOutput("out", T.Token)
    def I(n, t, v): s.CreateInput(n, t).Set(v)
    c = Gf.Vec3f(*color)
    if glass: I("glass_color", T.Color3f, c); I("thin_walled", T.Bool, True); I("frosting_roughness", T.Float, rough)
    else:
        I("diffuse_color_constant", T.Color3f, c); I("metallic_constant", T.Float, metallic); I("reflection_roughness_constant", T.Float, rough)
        if tex: I("diffuse_texture", T.Asset, Sdf.AssetPath(tex)); 
        if rough_tex: I("reflectionroughness_texture", T.Asset, Sdf.AssetPath(rough_tex)); s.GetInput("reflectionroughness_texture").GetAttr().SetColorSpace("raw"); I("reflection_roughness_texture_influence", T.Float, 1.0); I("texture_scale", T.Float2, Gf.Vec2f(tex_scale))
        if project: I("project_uvw", T.Bool, True)
        if normal_tex: I("normalmap_texture", T.Asset, Sdf.AssetPath(normal_tex)); s.GetInput("normalmap_texture").GetAttr().SetColorSpace("raw"); I("bump_factor", T.Float, 0.35)
        if emissive: I("enable_emission", T.Bool, True); I("emissive_intensity", T.Float, float(emissive)); I("emissive_color", T.Color3f, Gf.Vec3f(1) if tex else c); 
        if emissive and tex: I("emissive_color_texture", T.Asset, Sdf.AssetPath(tex))
    m.CreateSurfaceOutput("mdl").ConnectToSource(s.ConnectableAPI(), "out")
    p = UsdShade.Shader.Define(stage, path + "/preview"); p.CreateIdAttr("UsdPreviewSurface"); p.CreateOutput("surface", T.Token); p.CreateInput("metallic", T.Float).Set(float(metallic)); p.CreateInput("roughness", T.Float).Set(float(rough)); p.CreateInput("opacity", T.Float).Set(0.15 if glass else opacity); d = p.CreateInput("diffuseColor", T.Color3f)
    if tex:
        t = UsdShade.Shader.Define(stage, path + "/tex"); t.CreateIdAttr("UsdUVTexture"); t.CreateInput("file", T.Asset).Set(Sdf.AssetPath(tex)); t.CreateInput("sourceColorSpace", T.Token).Set("sRGB"); t.CreateOutput("rgb", T.Float3); r = UsdShade.Shader.Define(stage, path + "/st"); r.CreateIdAttr("UsdPrimvarReader_float2"); r.CreateInput("varname", T.String).Set("st"); r.CreateOutput("result", T.Float2); t.CreateInput("st", T.Float2).ConnectToSource(r.ConnectableAPI(), "result"); d.ConnectToSource(t.ConnectableAPI(), "rgb")
        if emissive: p.CreateInput("emissiveColor", T.Color3f).ConnectToSource(t.ConnectableAPI(), "rgb")
    else: d.Set(c)
    m.CreateSurfaceOutput().ConnectToSource(p.ConnectableAPI(), "surface"); return m
