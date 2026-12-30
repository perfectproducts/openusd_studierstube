"""No two parts of the machine may cut through each other anywhere in their travel (edges of one against faces of the other).
Links are checked against each other; hoses and cables also against the link that carries them."""
import itertools, math, sys, pathlib
import numpy as np, warp as wp, pytest
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from cncsim.machine import build_links, head_cable, CABLE_A, CABLE_B, CABLE_L
wp.config.quiet = True; wp.init()

@wp.kernel
def cut(m: wp.uint64, a: wp.array(dtype=wp.vec3), b: wp.array(dtype=wp.vec3), hit: wp.array(dtype=int)):
    i = wp.tid(); d = b[i] - a[i]; n = wp.length(d)
    if n > 1e-6:
        q = wp.mesh_query_ray(m, a[i], d / n, n)
        if q.result: hit[i] = 1

def tris(link):
    P, T = [], []; o = 0
    for name, part in link.parts.items():
        if name.startswith(("label", "screen", "keyboard")): continue      # decals
        p = np.vstack(part.p).astype(float); P.append(p); T += [(f[0] + o, f[i] + o, f[i + 1] + o) for f in part.f for i in range(1, len(f) - 1)]; o += len(p)
    return np.vstack(P), np.array(T)
LINKS = {l.name: l for l in build_links()}; GEO = {n: tris(l) for n, l in LINKS.items()}

def pose(name, x=0, y=0, z=0, a=0, door=0, c=0):
    P = GEO[name][0].copy(); o = LINKS[name].o
    if name == "console": t = math.radians(c); P = (P - o) @ np.array([[math.cos(t), math.sin(t), 0], [-math.sin(t), math.cos(t), 0], [0, 0, 1]]) + o
    if name == "head_a" or name == "spindle": t = math.radians(a); o = LINKS["head_a"].o; P = (P - o) @ np.array([[1, 0, 0], [0, math.cos(t), math.sin(t)], [0, -math.sin(t), math.cos(t)]]) + o
    P += {"knee_z": (0, 0, z), "table_x": (x, 0, z), "ram_y": (0, y, 0), "head_a": (0, y, 0), "spindle": (0, y, 0), "door_left": (door, 0, 0), "door_right": (-door, 0, 0)}.get(name, (0, 0, 0)); return P

def crossing(n1, n2, **k):
    """points on edges of either link that pass through a face of the other"""
    out = []
    for p, q in ((n1, n2), (n2, n1)):
        A, B = pose(p, **k), pose(q, **k); T = GEO[p][1]; E = np.unique(np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0); m = wp.Mesh(wp.array(B, dtype=wp.vec3), wp.array(GEO[q][1].ravel(), dtype=int)); h = wp.zeros(len(E), dtype=int); wp.launch(cut, len(E), [m.id, wp.array(A[E[:, 0]], dtype=wp.vec3), wp.array(A[E[:, 1]], dtype=wp.vec3), h]); i = h.numpy() > 0; out.append((A[E[i, 0]] + A[E[i, 1]]) / 2)
    return np.vstack(out)

POSES = [dict()] + [dict(x=x, y=y, z=z) for x in (-.4, .4) for y in (-.255, .255) for z in (0, .475)] + [dict(z=z) for z in (.1, .2, .3, .4)] + [dict(a=a, y=y) for a in (-90, -70, -45, -25, -12, 25, 50) for y in (-.255, 0, .255)] + [dict(door=d) for d in (.25, .52)] + [dict(c=c) for c in range(-60, 61, 15)]
PAIRS = [p for p in itertools.combinations(LINKS, 2) if p != ("head_a", "spindle")]      # the spindle runs inside the head

@pytest.mark.parametrize("a,b", PAIRS)
def test_no_intersection(a, b):
    for k in POSES:
        h = crossing(a, b, **k)
        if (a, b) == ("base", "knee_z"): h = h[~((abs(h[:, 0]) < .06) & (h[:, 1] > .34) & (h[:, 1] < .46))]      # ball screw in its nut
        assert len(h) == 0, f"{a} / {b} at {k}: {len(h)} edges around {h.min(0).round(3)} .. {h.max(0).round(3)}"

def hits(A, Ta, B, Tb):
    """edges of mesh A through faces of mesh B and vice versa"""
    out = [np.empty((0, 3))]
    for P, S, Q, U in ((A, Ta, B, Tb), (B, Tb, A, Ta)):
        E = np.unique(np.sort(np.vstack([S[:, [0, 1]], S[:, [1, 2]], S[:, [2, 0]]]), 1), axis=0); m = wp.Mesh(wp.array(Q, dtype=wp.vec3), wp.array(U.ravel(), dtype=int)); h = wp.zeros(len(E), dtype=int); wp.launch(cut, len(E), [m.id, wp.array(P[E[:, 0]], dtype=wp.vec3), wp.array(P[E[:, 1]], dtype=wp.vec3), h]); i = h.numpy() > 0; out.append((P[E[i, 0]] + P[E[i, 1]]) / 2)
    return np.vstack(out)
def far(h, ends, r=.034): return h[np.all([np.linalg.norm(h - np.array(e), axis=1) > r for e in ends], axis=0)] if len(h) else h       # a hose may enter its own fittings
def parts(link, keep):
    P, T = [], []; o = 0
    for name, part in LINKS[link].parts.items():
        if name.startswith(("label", "screen", "keyboard", "badge")) or not keep(name): continue
        p = np.vstack(part.p).astype(float); P.append(p); T += [(f[0] + o, f[i] + o, f[i + 1] + o) for f in part.f for i in range(1, len(f) - 1)]; o += len(p)
    return np.vstack(P), np.array(T)

def test_coolant_hoses_clear_their_gear_box():
    H, B = parts("ram_y", lambda n: n == "hose_blue"), parts("ram_y", lambda n: n not in ("hose_blue", "brass")); h = far(hits(*H, *B), [(.20, -.10, 1.338), (.23, .07, 1.338)], .022)
    assert len(h) == 0, f"{len(h)} edges around {h.min(0).round(3)} .. {h.max(0).round(3)}"

def test_supply_hose_clears_the_enclosure():
    H, B = parts("base", lambda n: n == "rubber"), parts("base", lambda n: n != "rubber"); k = (H[0][H[1]][:, :, 0].max(1) < -.55) & (H[0][H[1]][:, :, 0].min(1) > -.90) & (H[0][H[1]][:, :, 1].min(1) > .1) & (H[0][H[1]][:, :, 2].min(1) > 1.2)
    assert k.sum() > 100; h = far(hits(H[0], H[1][k], *B), [(-.60, .38, 1.86), (-.66, .38, 1.34)], .05); assert len(h) == 0, f"{len(h)} edges around {h.min(0).round(3)} .. {h.max(0).round(3)}"

@pytest.mark.parametrize("y", np.linspace(-.255, .255, 11).round(3))
def test_head_cable_bends_without_touching(y):
    P, _, F, _ = head_cable(y); T = np.array([(f[0], f[i], f[i + 1]) for f in F for i in (1, 2)]); c = P.reshape(-1, 12, 3).mean(1); assert abs(np.linalg.norm(np.diff(c, axis=0), axis=1).sum() - CABLE_L) < .002
    ends = [CABLE_A + (0, y, .01), CABLE_B - (0, .012, 0)]
    for n in LINKS:
        for k in ([dict(a=a) for a in (-90, -60, -30, 0, 25, 50)] if n in ("head_a", "spindle") else [dict(x=x, z=z) for x in (-.4, 0, .4) for z in (0, .475)] if n in ("table_x", "knee_z") else [{}]): h = far(hits(P, T, pose(n, y=y, **k), GEO[n][1]), ends); assert len(h) == 0, f"cable / {n} at y={y} {k}: {len(h)} edges around {h.min(0).round(3)} .. {h.max(0).round(3)}"

def test_cable_follows_the_ram_in_the_written_simulation(tmp_path):
    from pxr import Usd, UsdGeom
    from cncsim import scene; n = 40; y = np.linspace(-.2, .2, n); z = np.zeros(n); sim = dict(jointX=z, jointY=y, jointZ=z, spindleAngle=z, toolNumber=z, spindleSpeed=z, toolRadius=z, toolLength=z, bounds=[0, 0, -20, 100, 150, 0])
    w = Usd.Stage.CreateNew(str(tmp_path / "w.usda")); w.GetRootLayer().Save(); scene.compose(tmp_path / "simulation.usda", sim, np.arange(n), 29.97, tmp_path / "w.usda", {}); s = Usd.Stage.Open(str(tmp_path / "simulation.usda")); a = UsdGeom.Mesh(s.GetPrimAtPath("/World/Machine/Geometry/base/visuals/head_cable")).GetPointsAttr()
    for i in range(n): assert abs(np.array(a.Get(i))[:12].mean(0) - (CABLE_A + (0, y[i], 0))).max() < .0005

def test_motion_between_frames_stays_on_the_path(tmp_path):
    """a sharp corner and a fast move between two frames must not be cut short in the written file"""
    from pxr import Usd, UsdGeom
    from cncsim import scene; m = 200; t = (np.arange(m) + 1) * .02; x = np.interp(t, [0, 1.03, 4], [0, .2, .2]); y = np.interp(t, [0, 1.03, 2.51, 2.6, 4], [0, 0, .05, -.2, -.2]); z = np.zeros(m); rows = np.arange(0, m, 15)
    sim = dict(t=t, jointX=x, jointY=y, jointZ=z, spindleAngle=z, toolNumber=z, spindleSpeed=z, toolRadius=z, toolLength=z, bounds=[0, 0, -20, 100, 150, 0]); w = Usd.Stage.CreateNew(str(tmp_path / "w.usda")); w.GetRootLayer().Save(); scene.compose(tmp_path / "simulation.usda", sim, rows, 29.97, tmp_path / "w.usda", {})
    s = Usd.Stage.Open(str(tmp_path / "simulation.usda")); at = lambda n: s.GetPrimAtPath("/World/Machine/Geometry/" + n); a, b, c = at("table_x").GetAttribute("xformOp:translate"), at("ram_y").GetAttribute("xformOp:translate"), UsdGeom.Mesh(at("base/visuals/head_cable")).GetPointsAttr(); T = a.GetTimeSamples()
    assert set(range(len(rows))) <= set(T) and len(rows) < len(T) < len(rows) + 25                         # frames stay exact, only corners are added
    o, q = np.array(a.Get(0)), np.array(b.Get(0))
    for k in range(rows[-1] + 1): f = k / 15; assert abs(a.Get(f)[0] - o[0] - (x[k] - x[0])) < 3e-5 and abs(b.Get(f)[1] - q[1] - (y[k] - y[0])) < 3e-5 and abs(np.array(c.Get(f))[:12].mean(0) - (CABLE_A + (0, y[k], 0))).max() < 1e-3
