"""CAM post for the Christmas tree seen in the reference video -> xmas_tree.h (HEIDENHAIN Klartext).

The outline was measured from the video: the four stock corners give the camera homography, the rectified
top plane gives the contour (stock 100 x 150 mm assumed from the D10 cutter; all other sizes scale with it).
Operations follow the video: face, rough two pockets (D10 does not fit through the lower neck), rough the
envelope, rough the notches between the branches, then finish the thin wall inside/outside with D6.
"""
import math, pathlib
from shapely.geometry import Polygon, LineString, Point, MultiPolygon, box
from shapely.ops import unary_union
OUT = pathlib.Path(__file__).with_name("xmas_tree.h")
CX, WALL, DEPTH, ALLOW = 50.0, 4.0, 18.0, 0.3
# right half, offsets from the axis: (dx, y, corner radius)
HALF = [(48, 6, 2.5), (48, 21, 2.5), (8.5, 21, 7), (8.5, 47, 7.5), (37, 49.5, 9), (46.5, 60, 1.5), (30, 62.5, 15), (15, 79.5, 5.3), (35, 82, 4), (39, 86.5, 1.5), (26, 91, 15), (10.5, 107.5, 5.3), (28, 113, 4), (31.5, 117.5, 1.5), (14.5, 128, 40)]
OUTER = [(CX + x, y, r) for x, y, r in HALF] + [(CX, 143, 1.5)] + [(CX - x, y, r) for x, y, r in reversed(HALF)]   # counter-clockwise

def polygon(c, tol=0.01):
    pts = []; n = len(c)
    for i in range(n):
        p, k, q = c[i - 1], c[i], c[(i + 1) % n]; a = math.atan2(k[1] - p[1], k[0] - p[0]); b = math.atan2(q[1] - k[1], q[0] - k[0]); turn = (b - a + math.pi) % (2 * math.pi) - math.pi
        t = k[2] * math.tan(abs(turn) / 2); s = math.copysign(1, turn); x, y = k[0] - math.cos(a) * t, k[1] - math.sin(a) * t; cx, cy = x - math.sin(a) * k[2] * s, y + math.cos(a) * k[2] * s
        m = max(2, int(abs(turn) / (2 * math.acos(1 - min(tol / k[2], .5)))) + 1)
        for j in range(m + 1): f = a + turn * j / m - s * math.pi / 2; pts.append((cx + k[2] * math.cos(f), cy + k[2] * math.sin(f)))
    return Polygon(pts)

outer = polygon(OUTER, 0.003)
inner = outer.buffer(-WALL - 3.3, quad_segs=48).buffer(3.3, quad_segs=48)   # parallel wall, opened so that a D6 cutter reaches every corner

class Post:
    def __init__(s): s.l = []
    def __call__(s, t): s.l.append(t)
    def note(s, t): s.l.append("; " + t)
    def save(s):
        n = 0; o = []
        for t in s.l:
            if t.startswith(";") or t.lstrip().startswith("Q2") and "=" in t: o.append(t)
            else: o.append(f"{n} {t}"); n += 1
        OUT.write_text("\n".join(o) + "\n"); return n
nc = Post(); f = lambda v: f"{v:+.3f}"
XY = lambda p: f"X{f(p[0])} Y{f(p[1])}"
SAFE = 5.0

def polys(g): return [p for p in (g.geoms if hasattr(g, "geoms") else [g]) if isinstance(p, Polygon) and p.area > 1e-3]
def lines_of(g): return [l for l in (g.geoms if hasattr(g, "geoms") else [g]) if l.length > 0.5] if not g.is_empty else []
def rot_ring(c, near):
    c = list(c)[:-1]; i = min(range(len(c)), key=lambda k: math.dist(c[k], near)); c = c[i:] + c[:i]; return c + [c[0]]

def pocket(region, r, ae, z, feed, plunge):
    """concentric rings from the inside out, helical entry; region = area to clear incl. allowance"""
    lev = []; d = r
    while True:
        g = region.buffer(-d, join_style="round")
        if g.is_empty: break
        lev.append(polys(g)); d += ae
    # tree of nested rings: machine every branch from its innermost ring outwards
    order = []; seen = set()
    def chain(i, p):
        kids = [q for q in (lev[i + 1] if i + 1 < len(lev) else []) if p.buffer(1e-6).contains(q.representative_point())]
        for q in kids: chain(i + 1, q)
        order.append((i, p))
    for p in lev[0]: chain(0, p)
    pos = None; cut = None; tool_done = None
    for i, p in order:
        near = pos or p.representative_point().coords[0]; ring = rot_ring(p.simplify(0.01).exterior.coords, near); a = ring[0]
        link = pos and LineString([pos, a]).within(region.buffer(-r + 0.01)) and LineString([pos, a]).length < 4 * ae
        if not link:
            if pos: nc(f"L Z{f(1)} R0 FMAX")
            fresh = tool_done is None or not tool_done.buffer(0.2).contains(Point(a))
            nc(f"L {XY(a)} R0 FMAX M3")
            nc(f"L Z{f(0.5)} R0 FMAX")
            if fresh:   # ramp along the ring instead of plunging
                L = LineString(ring).length; turns = max(1, math.ceil((DEPTH + .5) / max(0.12 * L, 0.6))); n = len(ring) - 1; zz = 0.5; step = (0.5 - z) / (turns * L)
                for _ in range(turns):
                    for q0, q1 in zip(ring, ring[1:]): zz -= math.dist(q0, q1) * step; nc(f"L {XY(q1)} Z{f(max(zz, z))} R0 F{plunge}")
            else: nc(f"L Z{f(z)} R0 F{plunge}")
        else: nc(f"L {XY(a)} R0 F{feed}")
        for q in ring[1:]: nc(f"L {XY(q)} R0 F{feed}")
        s = LineString(ring).buffer(r); tool_done = s if tool_done is None else tool_done.union(s); pos = ring[-1]
    nc(f"L Z{f(SAFE)} R0 FMAX")

def open_rough(keep, area, r, ae, z, feed, first, zig=True):
    """rough outside material: offsets of 'keep' clipped to 'area', far to near; entry from outside"""
    k = first; last = None
    while k > -1e-9:
        off = keep.buffer(r + k, join_style="round").simplify(0.01); segs = lines_of(LineString(off.exterior.coords).intersection(area)) if area is not None else [off.exterior]
        from shapely.ops import linemerge
        if len(segs) > 1: m = linemerge(segs); segs = lines_of(m)
        for g in segs:
            c = list(g.coords)
            if LineString(c).length < 1: continue
            if last and math.dist(last, c[-1]) < math.dist(last, c[0]): c.reverse()
            if last is None or math.dist(last, c[0]) > 3 * ae + 1:
                if last is not None: nc(f"L Z{f(SAFE)} R0 FMAX")
                nc(f"L {XY(c[0])} R0 FMAX M3"); nc(f"L Z{f(z)} R0 F2000")
            else: nc(f"L {XY(c[0])} R0 F{feed}")
            for q in c[1:]: nc(f"L {XY(q)} R0 F{feed}")
            last = c[-1]
        k -= ae
    nc(f"L Z{f(SAFE)} R0 FMAX")

def contour(blocks, m, approach, lbl):
    """subprogram with radius compensation: contour starts/ends at m, in the middle of an edge"""
    nc(f"LBL {lbl}"); nc(f"L {XY(approach)} R0 FMAX M3"); nc("L Z+1 R0 FMAX"); nc("L Z+Q1 R0 F600"); nc(f"APPR LCT {XY(m)} R2 RL FQ2")
    for b in blocks: nc(b)
    nc(f"L {XY(m)}"); nc(f"DEP LCT {XY(approach)} R2"); nc(f"L Z{f(SAFE)} R0 FMAX"); nc("LBL 0")

def main():
    nc("BEGIN PGM XMASTREE MM"); nc("BLK FORM 0.1 Z X+0 Y+0 Z-55"); nc("BLK FORM 0.2 X+100 Y+150 Z+1")
    nc.note("T1 face mill D50, T2 end mill D10, T3 end mill D6"); nc("TOOL DEF 1 L+120 R+25"); nc("TOOL DEF 2 L+115 R+5"); nc("TOOL DEF 3 L+110 R+3")
    nc.note("--- 1 facing"); nc("TOOL CALL 1 Z S1000 F1000"); nc("L Z+100 R0 FMAX"); nc("L X+18 Y-32 R0 FMAX M3"); nc("L Z+0 R0 FMAX M8")
    for x, y in [(18, 182), (55, 182), (55, -32), (88, -32), (88, 182)]: nc(f"L X{f(x)} Y{f(y)} R0 F1000")
    nc("L Z+100 R0 FMAX M9")
    nc.note("--- 2 pocket roughing D10"); nc("TOOL CALL 2 Z S5000 F2000"); nc("L Z+100 R0 FMAX")
    reg = inner.buffer(-ALLOW)
    reach = reg.buffer(-5).buffer(5)            # what D10 can clear -> splits at the lower neck
    parts = sorted([p for p in polys(reach) if p.area > 60], key=lambda p: -p.centroid.y)
    nc.note(f"{len(parts)} separate pockets reachable with D10")
    for p in parts: pocket(p.buffer(1e-3), 5, 1.6, -DEPTH, 2000, 900)
    nc.note("--- 3 envelope roughing D10"); stock = box(0, 0, 100, 150); hull = outer.convex_hull
    open_rough(hull.buffer(ALLOW), stock.buffer(5.5), 5, 1.6, -DEPTH, 2200, 36.8)
    nc.note("--- 4 notches between the branches D10")
    notch = [p for p in polys(hull.difference(outer)) if p.area > 20]
    notch.sort(key=lambda p: (round(p.centroid.y / 12), p.centroid.x))
    for p in notch:
        w = max(outer.exterior.distance(Point(q)) for q in p.exterior.coords)
        open_rough(outer.buffer(ALLOW), p.buffer(5.6).difference(outer.buffer(5)), 5, 1.4, -DEPTH, 2000, 1.4 * math.ceil((w + 6) / 1.4))
    nc("L Z+100 R0 FMAX M5")
    nc.note("--- 5 rest roughing of the hollow branches D6"); nc("TOOL CALL 3 Z S5000 F1500"); nc("L Z+100 R0 FMAX")
    done = unary_union([p.buffer(-5).buffer(5) for p in parts]); rest = polys(inner.buffer(-0.15).difference(done.buffer(-0.4)))
    rest = [p for p in rest if p.area > 4]; rest.sort(key=lambda p: -p.centroid.y)
    core = inner.buffer(-0.15 - 3)
    for level in (-9.0, -DEPTH):
        for p in rest:
            zone = p.buffer(2.0); k = 12.0; last = None
            while k > -1e-9:
                g = core.buffer(-k)
                for q in polys(g) if not g.is_empty else []:
                    for s in lines_of(q.simplify(0.01).exterior.intersection(zone.buffer(-1.9).buffer(3.2))):
                        for part in (lines_of(s) if hasattr(s, "geoms") else [s]):
                            c = list(part.coords)
                            if last and math.dist(last, c[-1]) < math.dist(last, c[0]): c.reverse()
                            if last is None or not LineString([last, c[0]]).within(core.buffer(0.02)) or math.dist(last, c[0]) > 8:
                                if last: nc("L Z+1 R0 FMAX")
                                nc(f"L {XY(c[0])} R0 FMAX M3"); nc(f"L Z{f(level)} R0 F400")
                            else: nc(f"L {XY(c[0])} R0 F1200")
                            for t in c[1:]: nc(f"L {XY(t)} R0 F1200")
                            last = c[-1]
                k -= 1.2
            if last: nc(f"L Z{f(SAFE)} R0 FMAX")
    nc.note("--- 6 finishing D6: compensated contours, two infeeds, subprogram calls")
    nc(f"FN 0: Q2 = +900")
    for l in (2, 1):   # outside first, as in the film
        for z in (-9, -DEPTH): nc(f"FN 0: Q1 = {f(z)}"); nc(f"CALL LBL {l}")
    nc("L Z+100 R0 FMAX M5"); nc("L X+50 Y+140 R0 FMAX M30")
    ring = list(inner.simplify(0.004).exterior.coords)[:-1]
    if not inner.exterior.is_ccw: ring.reverse()
    i = max(range(len(ring)), key=lambda k: math.dist(ring[k - 1], ring[k]) if ring[k][1] < 12 else 0); a, b = ring[i - 1], ring[i]; m = ((a[0] + b[0]) / 2, a[1])
    contour([f"L {XY(q)}" for q in ring[i:] + ring[:i]], m, (m[0], m[1] + 9), 1)
    cw = list(reversed(OUTER)); i = next(k for k in range(len(cw)) if cw[k][:2] == (98, 6)) + 1; seq = cw[i:] + cw[:i]
    contour([t for x, y, r in seq for t in (f"L {XY((x, y))}", f"RND R{r:.3f}")], (50, 6), (50, -6), 2)
    nc("END PGM XMASTREE MM"); print("blocks", nc.save(), "pockets", len(parts), "notches", len(notch), "rest", len(rest), "area", outer.area - inner.area)
if __name__ == "__main__": main()
