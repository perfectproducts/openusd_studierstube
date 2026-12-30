"""ABENE VHF-680 CNC as a SimReady OpenUSD asset (metres, Z up, operator side = -Y).

Data sheet values are used where they exist (travels, table, T-slots, rapid traverse, spindle, mass, head swivel).
Everything else (enclosure, castings, mass split, drive gains) is estimated from the photographs.
"""
import json, math, pathlib, shutil, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pxr import Usd, UsdGeom, UsdShade, UsdPhysics, Sdf, Gf, Vt
from .geom import *
ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME = "sm_abene_vhf680_01"; R = "/" + NAME
TABLE_Z0, NOSE = 0.70, 1.30            # table surface at knee 0, spindle nose height (noseHeight = 600 mm)
TILT = np.array([0.0, 0.0, 1.50])      # swivel axis (X direction) of the milling head
S2L = lambda c: tuple(((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in c)
WHITE, GREY = (214, 216, 216), (124, 129, 133)

MDL = """mdl 1.6;
// Thin local module so the asset has no unanchored references; the materials are the standard Omniverse ones.
export using ::OmniPBR import OmniPBR;
export using ::OmniGlass import OmniGlass;
"""
META = {"identifier": NAME, "version": "1.0.0", "description": "ABENE VHF-680 CNC universal milling machine with controller FMU and material removal FMU", "tags": ["machine tool", "cnc", "milling machine", "factory", "fmi"], "author": "cncsim", "units": "m, kg, s"}

def font(sz, bold=True, it=False):
    return ImageFont.truetype("C:/Windows/Fonts/" + ("arialbi.ttf" if bold and it else "arialbd.ttf" if bold else "arial.ttf"), sz)
def textures(d):
    d.mkdir(parents=True, exist_ok=True)
    def lab(n, size, bg, items):
        im = Image.new("RGB", size, bg); g = ImageDraw.Draw(im)
        for xy, t, f, c in items: g.text(xy, t, font=f, fill=c, anchor="mm")
        im.save(d / n); return im
    lab("label_vhf.png", (1024, 220), WHITE, [((512, 110), "VHF-680", font(190, True, True), (62, 66, 70))])
    lab("label_abene.png", (1024, 256), WHITE, [((512, 100), "ABENE", font(170), (40, 42, 45)), ((800, 215), "SWEDEN", font(48), (60, 62, 65))])
    im = Image.new("RGB", (1024, 640), GREY); g = ImageDraw.Draw(im); g.ellipse((20, 20, 1004, 620), fill=(28, 60, 92), outline=(215, 218, 220), width=26); g.text((512, 320), "ABENE", font=font(230), fill=(225, 228, 230), anchor="mm"); im.save(d / "badge_abene.png")
    # iTNC-style screen
    im = Image.new("RGB", (1024, 768), (18, 28, 62)); g = ImageDraw.Draw(im); g.rectangle((0, 0, 1024, 64), fill=(66, 104, 170)); g.text((20, 32), "Programmlauf Satzfolge", font=font(34), fill="white", anchor="lm"); g.rectangle((0, 64, 1024, 330), fill=(232, 234, 238))
    for i, t in enumerate(["0  BEGIN PGM XMASTREE MM", "1  BLK FORM 0.1 Z X+0 Y+0 Z-55", "2  BLK FORM 0.2 X+100 Y+150 Z+1", "6  TOOL CALL 1 Z S1000 F1000", "7  L Z+100 R0 FMAX", "8  L X+18 Y-32 R0 FMAX M3"]): g.text((24, 90 + 40 * i), t, font=font(28, False), fill=(200, 20, 20) if i == 3 else (10, 10, 30), anchor="lm")
    for i, (a, v) in enumerate((("X", "+50.000"), ("Y", "+75.000"), ("Z", "+100.000"))): g.text((60, 400 + 86 * i), a, font=font(66), fill=(120, 230, 255), anchor="lm"); g.text((560, 400 + 86 * i), v, font=font(72), fill=(255, 240, 120), anchor="rm")
    g.text((640, 420), "T 2    Z  S 5000", font=font(36), fill="white", anchor="lm"); g.text((640, 490), "F 0   M 5/9", font=font(36), fill="white", anchor="lm")
    for i, t in enumerate(["PGM", "TEST", "3D ROT", "TOOL", "DIAG", "Q INFO", "STATUS", "END"]): g.rectangle((i * 128 + 4, 690, i * 128 + 124, 764), fill=(90, 120, 180)); g.text((i * 128 + 64, 727), t, font=font(24), fill="white", anchor="mm")
    im.save(d / "screen_itnc.png")
    im = Image.new("RGB", (1200, 520), (172, 176, 180)); g = ImageDraw.Draw(im); rng = np.random.default_rng(3)
    def keys(x, y, nx, ny, w, h, col, tx=None):
        for j in range(ny):
            for i in range(nx): g.rounded_rectangle((x + i * w, y + j * h, x + i * w + w - 7, y + j * h + h - 7), 6, fill=col, outline=(70, 72, 76)); (tx and g.text((x + i * w + w / 2 - 3, y + j * h + h / 2 - 3), tx[(j * nx + i) % len(tx)], font=font(20), fill=(20, 20, 20) if sum(col) > 300 else (240, 240, 240), anchor="mm"))
    keys(20, 20, 14, 4, 46, 46, (205, 208, 212), list("QWERTZUIOPASDFGHJKLYXCVBNM1234567890")); keys(700, 20, 6, 4, 52, 46, (70, 90, 130), ["L", "C", "CR", "CT", "CC", "RND", "CHF", "FK", "LBL", "CAL", "REP", "TL"]); keys(1035, 20, 3, 5, 50, 46, (225, 227, 230), list("789456123.0-")); keys(20, 240, 8, 3, 62, 58, (120, 126, 134), ["◄", "►", "PGM", "MOD", "HLP", "ERR"]); keys(560, 240, 5, 3, 62, 58, (196, 120, 40), ["X", "Y", "Z", "IV", "V"]); keys(900, 290, 4, 2, 66, 60, (60, 150, 70), ["I", "F", "S", "M"]); im.save(d / "keyboard_itnc.png")
    # brushed / ground steel roughness: anisotropic noise
    from scipy.ndimage import gaussian_filter
    n = np.random.default_rng(1).normal(size=(1024, 1024)); a = gaussian_filter(n, (0.6, 40), mode="wrap"); b = gaussian_filter(n[::-1], 30, mode="wrap"); a = a / a.std() * .045 + b / b.std() * .012 + .30; Image.fromarray((np.clip(a, .12, .7) * 255).astype(np.uint8)).save(d / "steel_rough.png")
    a = gaussian_filter(n, 1.2, mode="wrap"); a = a / a.std() * .05 + b / b.std() * .05 + .55; Image.fromarray((np.clip(a, .2, .95) * 255).astype(np.uint8)).save(d / "cast_rough.png")

def materials(st, tex="./textures/"):
    L = R + "/Looks"; UsdGeom.Scope.Define(st, L); M = {}
    def m(n, *a, **k): M[n] = material(st, f"{L}/{n}", *a, **k)
    m("paint_white", S2L(WHITE), 0, .32); m("paint_grey", S2L(GREY), 0, .38); m("cast_white", S2L((222, 224, 222)), 0, .45); m("paint_black", (.012, .012, .014), 0, .4); m("plastic_dark", (.03, .031, .034), 0, .5); m("rubber", (.01, .01, .01), 0, .75)
    m("steel_ground", (.60, .60, .59), 1, .3, rough_tex=tex + "steel_rough.png", tex_scale=2.0); m("steel_dark", (.17, .17, .18), 1, .42); m("chrome", (.78, .78, .79), 1, .1); m("aluminium", (.72, .73, .74), 1, .35); m("brass", (.72, .5, .2), 1, .28)
    m("hose_blue", (.01, .06, .42), 0, .4); m("yellow", (.85, .5, .01), 0, .4); m("red", (.62, .01, .01), 0, .35); m("green", (.02, .4, .08), 0, .4); m("window", (.93, .96, .96), glass=True, rough=0.0); m("lamp_glass", (1., .93, .82), 0, .3, emissive=6000)
    for n, r in (("label_vhf", .35), ("label_abene", .35), ("badge_abene", .3), ("keyboard_itnc", .5)): m(n, (.8, .8, .8), 0, r, tex=f"{tex}{n}.png")
    m("screen_itnc", (.8, .8, .8), 0, .2, tex=tex + "screen_itnc.png", emissive=400)
    p = UsdShade.Material.Define(st, L + "/physics_steel"); a = UsdPhysics.MaterialAPI.Apply(p.GetPrim()); a.CreateStaticFrictionAttr(.55); a.CreateDynamicFrictionAttr(.4); a.CreateRestitutionAttr(.1); a.CreateDensityAttr(7850.); M["physics"] = p
    return M

CONSOLE = (1.05, -1.50)   # pivot of the operating console; clears the enclosure over its whole swing

class Link:
    def __init__(s, name, mass, origin=(0, 0, 0), sem=""): s.name, s.mass, s.o, s.parts, s.col, s.sem = name, mass, np.array(origin, float), {}, [], sem
    def __getitem__(s, k): return s.parts.setdefault(k, Part())
    def collide(s, lo, hi): s.col.append((np.minimum(lo, hi), np.maximum(lo, hi)))

def bolts(p, pts, d, r=.006, h=.005):
    for q in pts: p.cyl(q, np.array(q) + np.array(d) * h, r, 12, .0008)

CABLE_A, CABLE_B, CABLE_L, CABLE_R = np.array([.27, .08, 1.665]), np.array([.64, .392, 1.76]), .80, .010      # gear box end (moves with Y), rear wall end, length, radius
def head_cable(y=0., n=36, k=12):
    """flexible cable between ram and enclosure for ram position y; constant length. Returns points, normals, quads, st"""
    A = CABLE_A + (0, y, 0); path = lambda h: bez(A, A + (0, -.10 * h, h), CABLE_B + (0, -h, .35 * h), CABLE_B, n=n); ln = lambda h: np.linalg.norm(np.diff(path(h), axis=0), axis=1).sum(); lo, hi = .02, 1.
    for _ in range(40): h = (lo + hi) / 2; lo, hi = (h, hi) if ln(h) < CABLE_L else (lo, h)
    c = path(h); T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; u = np.cross(T, (1., 0, 0)); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.cross(T, u); a = np.arange(k) * 2 * math.pi / k
    N = (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None]); P = c[:, None] + CABLE_R * N; F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)]
    st = np.stack(np.broadcast_arrays(np.arange(k)[None] / k, np.arange(n)[:, None] / n * 12), -1); return P.reshape(-1, 3), N.reshape(-1, 3), F, st.reshape(-1, 2)

def build_links():
    pi = math.pi
    # ------------------------------------------------------------------ base: bed, column, enclosure, chip tray
    b = Link("base", 1146, sem="machine_base")
    b["paint_black"].box((-.62, -.62, .02), (.62, 1.05, .16), .008)
    for x in (-.5, .5):
        for y in (-.5, .95): b["steel_dark"].cyl((x, y, 0), (x, y, .03), .04)
    b["paint_grey"].prism([(.46, .16), (1.0, .16), (1.0, 1.22), (.56, 1.22), (.46, .98)], 0, -.36, .36)                   # column (inclined bed concept)
    b["paint_grey"].prism([(.43, .16), (.47, .16), (.47, .62), (.43, .30)], 0, -.30, .30)
    for x in (-.24, .24): b["steel_ground"].box((x - .045, .425, .20), (x + .045, .47, 1.20), .003)                       # hardened Z guideways
    b["steel_ground"].cyl((0, .40, .16), (0, .40, .72), .02); b["steel_dark"].cyl((0, .40, .16), (0, .40, .26), .055)       # Z ball screw
    b["paint_grey"].box((-.36, .5, 1.21), (.36, 1.04, 1.30), .006)
    for x in (.13, .32): b["steel_ground"].box((x - .035, .46, 1.29), (x + .035, 1.06, 1.33), .002)                         # Y guideways
    b["paint_white"].box((-.40, 1.02, .2), (.40, 1.34, 1.28), .012)                                                         # electrical cabinet
    for z in np.linspace(.35, .55, 7): b["plastic_dark"].box((-.3, 1.338, z), (.3, 1.346, z + .012), .002)
    # enclosure: four posts, side walls with windows, slanted front skirts, rear sheets
    W, Y0, Y1, H, B = .98, -.92, .40, 1.98, .24
    for s in (-1, 1):
        x = s * W
        side = Polygon([(Y0 + .02, B), (Y1, B), (Y1, H), (Y0 + .02, H)]); win = rrect(Y0 + .11, .92, Y1 - .30, H - .10, .05)
        b["paint_white"].prism(side.difference(win), 0, x - .006 * s, x + .018 * s); b["rubber"].prism(win.buffer(.014).difference(win.buffer(-.006)), 0, x - .010 * s, x + .023 * s); b["window"].box((x + .003 * s, Y0 + .1, .91), (x + .008 * s, Y1 - .29, H - .09), .001)
        for z in (.55, 1.05, 1.55): b["plastic_dark"].cyl((x + .02 * s, Y1 - .12, z), (x + .045 * s, Y1 - .12, z), .022)
        b["paint_white"].box((x - .05 * s, Y0, H - .01), (x + .018 * s, Y1, H + .02), .006)
        for y in (Y0 + .06, Y1 - .05):                                                                                      # casters
            b["steel_ground"].cyl((x - .04 * s, y, .10), (x - .04 * s, y, B), .014); b["chrome"].box((x - .066 * s, y - .02, .045), (x - .060 * s, y + .035, .11), .001); b["chrome"].box((x - .020 * s, y - .02, .045), (x - .014 * s, y + .035, .11), .001); b["chrome"].box((x - .068 * s, y - .025, .104), (x - .012 * s, y + .03, .11), .001)
            b["aluminium"].cyl((x - .057 * s, y + .015, .05), (x - .023 * s, y + .015, .05), .05); b["rubber"].lathe([(.045, -.012), (.0505, -.010), (.0505, .010), (.045, .012)], 40, frame((x - .04 * s, y + .015, .05), (1, 0, 0)))
        xi = s * .52                                                                                                        # fixed front wing with window
        wing = Polygon([(xi, .86), (x + .012 * s, .86), (x + .012 * s, H), (xi, H)]); w2 = rrect(min(xi, x) + .07, .95, max(xi, x) - .07, H - .10, .05)
        b["paint_white"].prism(wing.difference(w2), 1, Y0, Y0 + .02); b["rubber"].prism(w2.buffer(.014).difference(w2.buffer(-.006)), 1, Y0 - .005, Y0 + .024); b["window"].box((min(xi, x) + .06, Y0 + .008, .94), (max(xi, x) - .06, Y0 + .013, H - .09), .001)
        b["paint_white"].prism([(Y0, .862), (Y0 + .02, .862), (Y0 + .15, .50), (Y0 + .15, B), (Y0 + .13, B), (Y0 + .13, .50)], 0, xi, x + .012 * s)   # slanted skirt
        for i in range(4): b["steel_dark"].cyl((xi + s * (.08 + .1 * i), Y0 + .131, .30), (xi + s * (.08 + .1 * i), Y0 + .126, .30), .006, 12)
        # rear sheet metal and bellows beside the column
        b["paint_white"].box((s * .42, Y1 - .01, B), (x, Y1 + .01, H), .003)
        z = np.linspace(.26, 1.18, 117); prof = [(.40 - (.010 if i % 2 else 0), float(q)) for i, q in enumerate(z)] + [(.405, 1.18), (.405, .26)]
        b["aluminium"].prism(prof, 0, s * .315, s * .94); b["paint_white"].box((s * .30, .375, .24), (s * .318, .42, 1.20), .003); b["paint_white"].box((s * .30, .372, 1.18), (s * .95, .42, 1.21), .003)
    b["paint_white"].box((-W, Y1 - .01, 1.72), (-.14, Y1 + .01, H), .003); b["paint_white"].box((.44, Y1 - .01, 1.72), (W, Y1 + .01, H), .003); b["paint_white"].box((-.15, Y1 - .01, 1.94), (.45, Y1 + .01, H), .003); b["paint_white"].box((-W, Y0, H - .02), (W, Y0 + .05, H + .02), .006)
    b["paint_white"].box((-W, Y0 + .13, .16), (W, Y0 + .20, .26), .006); b["aluminium"].box((-.52, Y0 + .11, .262), (.52, Y0 + .22, .275), .003)
    b["paint_black"].prism([(-.72, .175), (.36, .24), (.36, .255), (-.72, .19)], 0, -.92, .92)                              # chip tray
    b["label_vhf"].decal((-.76, Y0 + .064, .68), (1, 0, 0), (0, -.34, 1), .26, .056); b["label_abene"].decal((.82, Y0 - .001, H - .05), (1, 0, 0), (0, 0, 1), .17, .042)
    # supply hose on the left of the rear wall, wall gland of the head cable
    b["rubber"].tube(bez((-.60, .392, 1.86), (-.60, .20, 1.90), (-.86, .20, 1.62), (-.80, .20, 1.34), (-.66, .392, 1.34), n=30), .017)
    for q_ in ((-.60, 1.86), (-.66, 1.34)): b["steel_dark"].cyl((q_[0], .392, q_[1]), (q_[0], .366, q_[1]), .026)
    b["steel_dark"].cyl((CABLE_B[0], .392, CABLE_B[2]), (CABLE_B[0], .368, CABLE_B[2]), .017)
    # machine lamp on a jointed arm, console boom
    b["steel_dark"].cyl((.42, .38, H), (.42, .38, H + .06), .03); b["paint_grey"].tube([(.42, .36, H + .04), (.40, .28, H + .16), (.30, .06, H + .30)], .011); b["paint_grey"].tube([(.30, .06, H + .30), (.02, -.16, H + .20)], .011); b["steel_dark"].cyl((.30, .045, H + .30), (.30, .08, H + .30), .022)
    lm = frame((-.02, -.18, H + .19), (-.1, .25, -1)); b["paint_grey"].lathe([(0, -.07), (.035, -.07), (.05, -.05), (.062, .05), (.055, .05), (.05, .03), (0, .03)], 32, lm); b["lamp_glass"].lathe([(0, .036), (.054, .036), (.054, .040), (0, .040)], 32, lm)
    # console stand: arm welded to the base, passes below the enclosure to a post in front of the right corner (as in the photo)
    px, py = CONSOLE; u = np.array([px - .50, py + .45]); n = float(np.linalg.norm(u)); u /= n; am = frame((.50, -.45, 0), (0, 0, 1), (*u, 0)); b["paint_black"].box((0, -.045, .045), (n + .045, .045, .135), .008, am); b["paint_black"].box((n - .045, -.045, .045), (n + .045, .045, .80), .008, am); b["steel_dark"].cyl((px, py, .79), (px, py, .83), .05)
    at = lambda x, y, z: xf(np.array([x, y, z], float), am)[0]; b["rubber"].tube(np.vstack([bez(at(.05, -.07, .10), at(.3, -.075, .03), at(n - .4, -.075, .03), at(n - .16, -.07, .04)), bez(at(n - .16, -.07, .04), at(n + .0, -.065, .05), at(n, -.063, .2), at(n, -.060, .70))[1:]]), .014)
    b.collide((px - .05, py - .05, .045), (px + .05, py + .05, .80))
    b.collide((-.62, -.60, .02), (.62, 1.05, .16)); b.collide((-.36, .47, .17), (.36, 1.0, 1.28)); b.collide((-.40, 1.05, .2), (.40, 1.34, 1.28))
    for s in (-1, 1): b.collide((s * .985, Y0, B), (s * 1.0, Y1, H)); b.collide((s * .55, Y0, .87), (s * .98, Y0 + .02, H))
    # ------------------------------------------------------------------ knee: vertical slide with X saddle (joint Z)
    k = Link("knee_z", 260, (0, .25, TABLE_Z0 - .12), "saddle"); z0 = TABLE_Z0
    k["cast_white"].prism([(.36, z0 - .42), (.423, z0 - .42), (.423, z0 - .105), (-.16, z0 - .105), (-.16, z0 - .17), (.10, z0 - .34), (.27, z0 - .42)], 0, -.29, .29)
    k["cast_white"].box((-.40, -.17, z0 - .165), (.40, .36, z0 - .105), .008); k["steel_dark"].box((-.38, -.175, z0 - .112), (.38, -.10, z0 - .1005), .002); k["steel_dark"].box((-.38, .10, z0 - .112), (.38, .175, z0 - .1005), .002)
    k["label_vhf"].decal((0, -.1712, z0 - .135), (1, 0, 0), (0, 0, 1), .20, .043); k["rubber"].box((-.28, .37, z0 - .435), (.28, .385, z0 - .415), .002)
    k.collide((-.28, -.14, z0 - .30), (.28, .41, z0 - .125))
    # ------------------------------------------------------------------ table 900 x 500, 7 T-slots 14 H7 (joint X)
    t = Link("table_x", 210, (0, 0, TABLE_Z0), "machine_table"); h = .06; outl = [(-.25, z0 - h), (.25, z0 - h), (.25, z0)]
    for i in range(6, -1, -1): y = (i - 3) * .063; outl += [(y + .007, z0), (y + .007, z0 - .014), (y + .0115, z0 - .014), (y + .0115, z0 - .023), (y - .0115, z0 - .023), (y - .0115, z0 - .014), (y - .007, z0 - .014), (y - .007, z0)]
    t["steel_ground"].prism(outl + [(-.25, z0)], 0, -.45, .45); t["cast_white"].box((-.43, -.235, z0 - .10), (.43, .235, z0 - h), .006); t["steel_ground"].box((-.445, -.252, z0 - .045), (.445, -.249, z0 - .020), .001)
    for s in (-1, 1): t["cast_white"].box((s * .45, -.20, z0 - .10), (s * .475, .20, z0 - .012), .006); t["steel_dark"].cyl((s * .475, 0, z0 - .055), (s * .49, 0, z0 - .055), .03)
    t.collide((-.45, -.25, z0 - .06), (.45, .25, z0))
    # ------------------------------------------------------------------ ram with gear box and spindle motor (joint Y)
    r = Link("ram_y", 330, (.2, .6, 1.50), "ram"); c = TILT
    r["cast_white"].prism([(.08, 1.332), (.37, 1.332), (.37, 1.62), (.33, 1.66), (.12, 1.66), (.08, 1.62)], 1, .16, 1.18); r["paint_grey"].box((.105, -.17, 1.345), (.40, .22, 1.665), .012)
    r["plastic_dark"].cyl((.2, 1.18, 1.5), (.2, 1.44, 1.5), .10); r["plastic_dark"].box((.13, 1.24, 1.59), (.27, 1.36, 1.66), .006)
    r["steel_ground"].cyl((.085, 0, c[2]), (.107, 0, c[2]), .105, 64); bolts(r["steel_dark"], [(.40, y, z) for y in (-.14, .19) for z in (1.375, 1.635)], (1, 0, 0))
    r["badge_abene"].decal((.215, -.1711, 1.555), (1, 0, 0), (0, 0, 1), .15, .094); r["paint_grey"].box((.33, -.20, 1.44), (.42, -.165, 1.66), .006)
    r["yellow"].cyl((.375, -.20, 1.49), (.375, -.205, 1.49), .028); r["red"].lathe([(0, .034), (.018, .034), (.022, .028), (.022, .018), (.012, .014), (.012, 0), (0, 0)][::-1], 32, frame((.375, -.205, 1.49), (0, -1, 0)))
    for i, m in enumerate(("steel_ground", "green")): r[m].cyl((.375, -.20, 1.56 + .045 * i), (.375, -.212, 1.56 + .045 * i), .011)
    r["steel_dark"].box((.18, -.176, 1.43), (.30, -.169, 1.49), .002)
    # segmented coolant hose, two nozzles
    for e, s0 in (((.066, -.030, 1.262), (.20, -.10)), ((.070, .034, 1.262), (.23, .07))):      # from the underside of the gear box
        r["steel_dark"].cyl((*s0, 1.346), (*s0, 1.330), .013); pth = bez((*s0, 1.332), (*s0, 1.275), ((s0[0] + e[0]) / 2 + .03, (s0[1] + e[1]) / 2, 1.285), (e[0] + .03, e[1] - .004, 1.285), e, n=18); r["hose_blue"].tube(pth, .0055, 10)
        for a, q in zip(pth[:-1], pth[1:]): r["hose_blue"].lathe([(.0055, -.003), (.0082, 0), (.0055, .003)], 12, frame((a + q) / 2, q - a))
        r["brass"].cyl(e, np.array(e) + (np.array(e) - pth[-3]) / np.linalg.norm(np.array(e) - pth[-3]) * .03, .0055, 16, .001, .0035)
    r["steel_dark"].cyl((CABLE_A[0], CABLE_A[1], CABLE_A[2] - .004), (CABLE_A[0], CABLE_A[1], CABLE_A[2] + .022), .017)
    r.collide((.115, -.17, 1.345), (.40, .22, 1.665)); r.collide((.08, .24, 1.34), (.36, 1.18, 1.65))
    # ------------------------------------------------------------------ swivelling milling head (0-140 deg about X)
    hd = Link("head_a", 170, tuple(TILT), "milling_head")
    hd["cast_white"].box((-.085, -.085, 1.39), (.075, .085, 1.63), .022); hd["cast_white"].cyl((.06, 0, c[2]), (.084, 0, c[2]), .10, 64); hd["cast_white"].cyl((0, 0, 1.345), (0, 0, 1.40), .074, 64); hd["steel_ground"].cyl((0, 0, NOSE + .002), (0, 0, 1.347), .058, 64)
    bolts(hd["steel_dark"], [(.06 * math.cos(a), .06 * math.sin(a) , 1.3455) for a in np.arange(6) * pi / 3 + .3], (0, 0, -1), .005)
    hd["steel_ground"].cyl((0, -.084, 1.50), (0, -.094, 1.50), .052, 48); hd["cast_white"].cyl((0, -.094, 1.50), (0, -.106, 1.50), .036, 48); bolts(hd["steel_dark"], [(.043 * math.cos(a), -.0935, 1.5 + .043 * math.sin(a)) for a in np.arange(6) * pi / 3], (0, -1, 0), .004, .004)
    hd["cast_white"].cyl((0, 0, 1.625), (0, 0, 1.66), .07, 48); hd["paint_black"].cyl((0, 0, 1.66), (0, 0, 1.90), .052, 48, .006); hd["steel_ground"].cyl((0, 0, 1.90), (0, 0, 1.915), .04)
    hd["cast_white"].cyl((-.084, 0, 1.52), (-.12, 0, 1.52), .042, 48); hd["steel_dark"].cyl((-.12, 0, 1.52), (-.15, 0, 1.52), .018)       # star handle
    for i in range(4): a = i * pi / 2 + .5; d = np.array([-.25, math.cos(a), math.sin(a)]); q = np.array([-.142, 0, 1.52]); hd["steel_ground"].cyl(q, q + d * .10, .0055, 16); hd["plastic_dark"].lathe([(0, -.014), (.009, -.011), (.013, 0), (.009, .011), (0, .014)], 24, frame(q + d * .105, d))
    hd.collide((-.085, -.085, 1.36), (.075, .085, 1.66)); hd.collide((-.05, -.05, 1.67), (.05, .05, 1.90))
    # ------------------------------------------------------------------ spindle nose ISO 40
    sp = Link("spindle", 14, (0, 0, NOSE), "spindle")
    sp["steel_ground"].lathe([(.0223, NOSE + .003), (.0223, NOSE), (.043, NOSE), (.0445, NOSE + .0015), (.0445, NOSE + .02), (.05, NOSE + .02)], 64); sp["steel_dark"].lathe([(.012, NOSE + .02), (.0222, NOSE + .001)][::-1], 48)
    for s in (-1, 1): sp["steel_dark"].box((s * .026, -.008, NOSE - .008), (s * .040, .008, NOSE + .002), .001)
    sp.collide((-.03, -.03, NOSE + .001), (.03, .03, NOSE + .035))
    # ------------------------------------------------------------------ sliding front doors (joint X), shown open
    D = []
    for s, n in ((-1, "door_left"), (1, "door_right")):
        d = Link(n, 16, (s * .74, Y0 - .02, 1.4), "door"); a, e = sorted((s * .53, s * .97)); fr = rrect(a, .88, e, H - .03, .012); w = rrect(a + .05, .96, e - .05, H - .11, .05); y = Y0 - .026
        d["paint_white"].prism(fr.difference(w), 1, y - .014, y); d["rubber"].prism(w.buffer(.012).difference(w.buffer(-.006)), 1, y - .018, y + .003); d["window"].box((a + .04, y - .009, .95), (e - .04, y - .005, H - .10), .001)
        hx = s * .553; d["paint_black"].tube([(hx, y - .012, 1.24), (hx, y - .045, 1.25), (hx, y - .05, 1.30), (hx, y - .05, 1.46), (hx, y - .045, 1.51), (hx, y - .012, 1.52)], .009); d.collide((a + .01, y - .014, .89), (e - .01, y, H - .04)); D.append(d)
    b["aluminium"].box((-W, Y0 - .024, .866), (W, Y0 + .002, .876), .001); b["aluminium"].box((-W, Y0 - .044, H - .026), (W, Y0 + .002, H - .016), .001)
    # ------------------------------------------------------------------ iTNC 530 operating console (joint about the boom)
    q = Link("console", 38, (*CONSOLE, .83), "control_panel"); f = frame((CONSOLE[0], CONSOLE[1], .90), (0, 0, 1), (math.cos(-.30), math.sin(-.30), 0)); T = lambda p: xf(np.array(p, float), f)[0]
    q["steel_dark"].cyl((*CONSOLE, .832), (*CONSOLE, .925), .035)
    prof = [(-.26, .02), (.17, .02), (.17, .58), (.10, .58), (.055, .19), (.03, .165), (-.26, .075)]
    q["paint_grey"].prism(prof, 0, -.30, .30, f); q["paint_white"].prism([(-.262, .018), (.172, .018), (.172, .584), (.09, .584), (.045, .20), (.02, .178), (-.262, .083)], 0, -.312, -.30, f); q["paint_white"].prism([(-.262, .018), (.172, .018), (.172, .584), (.09, .584), (.045, .20), (.02, .178), (-.262, .083)], 0, .30, .312, f)
    rd = f[:3, :3]; up = np.array([0, .045, .39]); up /= np.linalg.norm(up); out = np.array([0, -up[2], up[1]]); sc = np.array([0, .0775, .385]); q["plastic_dark"].prism(rrect(-.225, -.165, .225, .175, .01), 2, 0, .012, frame(T(sc + out * .0), rd @ out, rd @ np.array([1., 0, 0])))
    q["screen_itnc"].decal(T(sc + out * .0125 + up * .012), rd @ np.array([1., 0, 0]), rd @ up, .36, .27)
    for i in range(10): p0 = sc + out * .012 - up * .145 + np.array([-.16 + .0355 * i, 0, 0]); q["paint_grey"].cyl(T(p0), T(p0 + out * .003), .009, 16)
    kb = np.array([0, .29, .09]); kb /= np.linalg.norm(kb); ko = np.array([0, -kb[2], kb[1]]); kc = np.array([0, -.115, .120]); q["keyboard_itnc"].decal(T(kc + ko * .0012 + np.array([-.01, 0, 0])), rd @ np.array([1., 0, 0]), rd @ kb, .50, .20)
    for i in range(5): p0 = kc - kb * .125 + np.array([-.20 + .075 * i, 0, 0]); q["aluminium"].cyl(T(p0), T(p0 + ko * .012), .014, 24); q["plastic_dark"].cyl(T(p0 + ko * .012), T(p0 + ko * .024), .009, 20)
    p0 = kc - kb * .115 + np.array([.235, 0, 0]); q["yellow"].cyl(T(p0), T(p0 + ko * .004), .026, 32); q["red"].cyl(T(p0 + ko * .004), T(p0 + ko * .032), .02, 32, .006)
    q["paint_black"].tube([T((-.27, -.262, .045)), T((-.27, -.31, .045)), T((-.25, -.325, .045)), T((.25, -.325, .045)), T((.27, -.31, .045)), T((.27, -.262, .045))], .010)
    hp = frame(T((.335, -.08, .20)), rd @ np.array([1., 0, 0]), rd @ np.array([0, .25, 1.]) ); q["yellow"].box((-.10, -.036, 0), (.10, .036, .022), .006, hp); q["plastic_dark"].box((-.095, -.032, .022), (.095, .032, .034), .005, hp); q["aluminium"].cyl(*xf([(-.045, 0, .034), (-.045, 0, .046)], hp), .026, 32); q["red"].cyl(*xf([(.075, 0, .034), (.075, 0, .05)], hp), .013, 24)
    q["rubber"].tube(coil(bez(T((.335, -.08, .10)), T((.36, -.16, -.35)), T((.20, -.12, -.50)), T((.22, .10, .03)), n=60), .012, 46), .0032, 6)
    q.collide(T((0, -.04, .10)) - .16, T((0, -.04, .10)) + .16)
    return [b, k, t, r, hd, sp, *D, q]

def build(out):
    out = pathlib.Path(out); d = out.parent; d.mkdir(parents=True, exist_ok=True); textures(d / "textures"); (d / "fmu").mkdir(exist_ok=True); (d / "materials").mkdir(exist_ok=True); (d / "materials/cnc_materials.mdl").write_text(MDL); (d / "programs").mkdir(exist_ok=True)
    for f in ("VHF680_Controller", "CNC_Milling_SDF"): shutil.copy(ROOT / f"fmu/dist/{f}.fmu", d / "fmu")
    for f in ("xmas_tree.h", "tools.json"): shutil.copy(ROOT / "programs" / f, d / "programs")
    if out.exists(): out.unlink()
    st = Usd.Stage.CreateNew(str(out)); UsdGeom.SetStageUpAxis(st, "Z"); UsdGeom.SetStageMetersPerUnit(st, 1.0); UsdPhysics.SetStageKilogramsPerUnit(st, 1.0)
    root = UsdGeom.Xform.Define(st, R); rp = root.GetPrim(); st.SetDefaultPrim(rp); Usd.ModelAPI(rp).SetKind("component"); Usd.ModelAPI(rp).SetAssetName(NAME); M = materials(st); links = build_links(); T = Sdf.ValueTypeNames
    st.GetRootLayer().documentation = "ABENE VHF-680 CNC knee-type universal milling machine with embedded controller and material-removal FMUs."
    st.GetRootLayer().customLayerData = {"simready_metadata": json.dumps(META)}
    G = UsdGeom.Xform.Define(st, R + "/Geometry")
    def label(p, s): p.AddAppliedSchema("SemanticsLabelsAPI:class"); p.CreateAttribute("semantics:labels:class", T.TokenArray, False).Set([s])
    label(rp, "milling_machine")
    for L in links:
        x = UsdGeom.Xform.Define(st, f"{R}/Geometry/{L.name}"); p = x.GetPrim(); x.AddTranslateOp().Set(Gf.Vec3d(*map(float, L.o))); x.AddOrientOp().Set(Gf.Quatf(1)); x.AddScaleOp().Set(Gf.Vec3f(1)); UsdPhysics.RigidBodyAPI.Apply(p); m = UsdPhysics.MassAPI.Apply(p); m.CreateMassAttr(float(L.mass)); label(p, L.sem)
        lo = np.min([c[0] for c in L.col], 0) - L.o; hi = np.max([c[1] for c in L.col], 0) - L.o; e = hi - lo; m.CreateCenterOfMassAttr(Gf.Vec3f(*map(float, (lo + hi) / 2))); m.CreateDiagonalInertiaAttr(Gf.Vec3f(*[float(L.mass / 12 * (e[(i + 1) % 3] ** 2 + e[(i + 2) % 3] ** 2)) for i in range(3)])); m.CreatePrincipalAxesAttr(Gf.Quatf(1))
        UsdGeom.Xform.Define(st, f"{p.GetPath()}/visuals"); UsdGeom.Xform.Define(st, f"{p.GetPath()}/colliders")
        for mat, part in L.parts.items(): part.p = [a - L.o for a in part.p]; g = write_mesh(st, f"{p.GetPath()}/visuals/{mat}", part, M[mat]); label(g.GetPrim(), L.sem)
        for i, (a, c) in enumerate(L.col): q = UsdGeom.Cube.Define(st, f"{p.GetPath()}/colliders/box_{i:02d}"); q.CreateSizeAttr(1.0); q.CreateExtentAttr([(-.5,) * 3, (.5,) * 3]); q.AddTranslateOp().Set(Gf.Vec3d(*map(float, (a + c) / 2 - L.o))); q.AddScaleOp().Set(Gf.Vec3f(*map(float, c - a))); q.CreatePurposeAttr("guide"); UsdPhysics.CollisionAPI.Apply(q.GetPrim()); bi = UsdShade.MaterialBindingAPI.Apply(q.GetPrim()); bi.Bind(M["physics"], UsdShade.Tokens.weakerThanDescendants, "physics"); label(q.GetPrim(), L.sem)
    P, N, F, uv = head_cable(); g = UsdGeom.Mesh.Define(st, f"{R}/Geometry/base/visuals/head_cable"); f32 = lambda v: Vt.Vec3fArray.FromNumpy(np.asarray(v, np.float32)); g.CreateSubdivisionSchemeAttr("none"); g.CreatePointsAttr(f32(P - links[0].o)); g.CreateNormalsAttr(f32(N)); g.SetNormalsInterpolation("vertex"); g.CreateFaceVertexCountsAttr([4] * len(F)); g.CreateFaceVertexIndicesAttr([int(i) for q in F for i in q]); g.CreateExtentAttr(f32([P.min(0) - links[0].o, P.max(0) - links[0].o]))
    UsdGeom.PrimvarsAPI(g).CreatePrimvar("st", T.TexCoord2fArray, "vertex").Set(Vt.Vec2fArray.FromNumpy(uv.astype(np.float32))); UsdShade.MaterialBindingAPI.Apply(g.GetPrim()).Bind(M["rubber"]); label(g.GetPrim(), "machine_base"); g.GetPrim().SetDocumentation("Flexible cable from the ram to the rear wall, shown for joint_y = 0. simulation.usda bends it with the ram.")
    by = {L.name: L for L in links}; UsdGeom.Scope.Define(st, R + "/Joints")
    def joint(kind, name, a, b, axis, lo, hi, stiff, damp, force, vmax, doc, tgt=0.):
        J = (UsdPhysics.PrismaticJoint if kind == "linear" else UsdPhysics.RevoluteJoint if kind == "angular" else UsdPhysics.FixedJoint).Define(st, f"{R}/Joints/{name}"); p = J.GetPrim(); J.CreateBody0Rel().SetTargets([f"{R}/Geometry/{a}"] if a else []); J.CreateBody1Rel().SetTargets([f"{R}/Geometry/{b}"]); o = by[b].o - (by[a].o if a else 0); J.CreateLocalPos0Attr(Gf.Vec3f(*map(float, o))); J.CreateLocalPos1Attr(Gf.Vec3f(0)); J.CreateLocalRot0Attr(Gf.Quatf(1)); J.CreateLocalRot1Attr(Gf.Quatf(1)); p.SetDocumentation(doc)
        if kind == "fixed": return p
        J.CreateAxisAttr(axis); 
        if lo is not None: J.CreateLowerLimitAttr(float(lo)); J.CreateUpperLimitAttr(float(hi))
        dr = UsdPhysics.DriveAPI.Apply(p, kind); dr.CreateTypeAttr("force"); dr.CreateStiffnessAttr(float(stiff)); dr.CreateDampingAttr(float(damp)); dr.CreateMaxForceAttr(float(force)); dr.CreateTargetPositionAttr(float(tgt)); dr.CreateTargetVelocityAttr(0.)
        p.AddAppliedSchema("PhysxJointAPI"); p.CreateAttribute("physxJoint:maxJointVelocity", T.Float, False).Set(float(vmax)); p.AddAppliedSchema(f"PhysicsJointStateAPI:{kind}"); p.CreateAttribute(f"state:{kind}:physics:position", T.Float, False).Set(0.); p.CreateAttribute(f"state:{kind}:physics:velocity", T.Float, False).Set(0.); return p
    fx = joint("fixed", "root_joint", None, "base", None, 0, 0, 0, 0, 0, 0, "Machine anchored to the floor"); UsdPhysics.ArticulationRootAPI.Apply(rp); rp.AddAppliedSchema("PhysxArticulationAPI"); rp.CreateAttribute("physxArticulation:enabledSelfCollisions", T.Bool, False).Set(False)
    jz = joint("linear", "joint_z", "base", "knee_z", "Z", 0, .475, 4e6, 2e5, 5e4, 4000 / 6e4, "Vertical travel 475 mm, rapid 4000 mm/min"); jx = joint("linear", "joint_x", "knee_z", "table_x", "X", -.4, .4, 2e6, 1e5, 2e4, 6000 / 6e4, "Longitudinal travel 800 mm, rapid 6000 mm/min"); jy = joint("linear", "joint_y", "base", "ram_y", "Y", -.255, .255, 2e6, 1e5, 2e4, 6000 / 6e4, "Cross travel 510 mm, rapid 6000 mm/min")
    ja = joint("angular", "joint_a", "ram_y", "head_a", "X", -90, 50, 1e6, 1e5, 1e4, 20, "Head swivel, 140 deg total, set manually; -90 = horizontal spindle, pointing to the operator"); js = joint("angular", "joint_spindle", "head_a", "spindle", "Z", None, None, 0, 5, 200, 30000, "Spindle 55-5000 1/min, 7.5 kW")
    joint("linear", "joint_door_left", "base", "door_left", "X", 0, .52, 5e3, 5e2, 200, .5, "Sliding door"); joint("linear", "joint_door_right", "base", "door_right", "X", -.52, 0, 5e3, 5e2, 200, .5, "Sliding door"); joint("angular", "joint_console", "base", "console", "Z", -60, 60, 1e3, 1e2, 200, 90, "Console boom")
    # mount points used by the co-simulation host
    for n, par, pos, doc in (("workpiece_mount", "table_x", (0, 0, 0), "Table centre, surface; workpiece zero = datumX/Y/Z of the controller FMU"), ("tool_mount", "spindle", (0, 0, 0), "Spindle nose (gauge line), tool points along -Z")): u = UsdGeom.Xform.Define(st, f"{R}/Geometry/{par}/{n}"); u.AddTranslateOp().Set(Gf.Vec3d(*pos)); u.GetPrim().SetDocumentation(doc)
    # grasp vectors: door handles
    for s, n in ((-1, "door_left"), (1, "door_right")): g = UsdGeom.BasisCurves.Define(st, f"{R}/Geometry/{n}/grasp_identifier_01"); x, y, z = np.array([s * .553, -.996, 1.38]) - by[n].o; g.CreateTypeAttr("linear"); g.CreateCurveVertexCountsAttr([2]); g.CreatePointsAttr([(float(x), float(y) - .05, float(z)), (float(x), float(y) + .05, float(z))]); g.CreateWidthsAttr([.002, .002]); g.CreateExtentAttr(UsdGeom.Boundable.ComputeExtentFromPlugins(g, Usd.TimeCode.Default())); g.CreatePurposeAttr("guide"); UsdShade.MaterialBindingAPI.Apply(g.GetPrim()).Bind(M["green"])
    # FMU binding: which FMU variable drives which USD attribute
    s = UsdGeom.Scope.Define(st, R + "/Simulation"); s.GetPrim().SetDocumentation("FMI 2.0 co-simulation units contained in this asset, their mutual connections and their binding to joints. Executed by cncsim.")
    def fmu(n, file, desc, drives, conn): p = UsdGeom.Scope.Define(st, f"{R}/Simulation/{n}").GetPrim(); p.SetDocumentation(desc); A = lambda k, t, v: p.CreateAttribute(k, t, True).Set(v); A("fmi:version", T.String, "2.0"); A("fmi:type", T.String, "CoSimulation"); A("fmi:file", T.String, f"./fmu/{file}.fmu"); A("fmi:stepSize", T.Double, .02); A("fmi:driveOutputs", T.StringArray, [k for k, _ in drives]); A("fmi:driveTargets", T.StringArray, [v for _, v in drives]); A("fmi:inputs", T.StringArray, [k for k, _ in conn]); A("fmi:inputSources", T.StringArray, [v for _, v in conn])
    J = R + "/Joints/"; D = ".drive:linear:physics:targetPosition"
    fmu("controller", "VHF680_Controller", "Klartext interpreter, look-ahead, servo loops, spindle, limit switches", [("jointX", J + "joint_x" + D), ("jointY", J + "joint_y" + D), ("jointZ", J + "joint_z" + D), ("spindleSpeed", J + "joint_spindle.drive:angular:physics:targetVelocity (x-6 deg/s, M3 is clockwise seen from above)")], [])
    fmu("milling", "CNC_Milling_SDF", "Continuous boolean subtraction on a signed distance field; writes surface stream and final part", [], [(a, "controller." + (b or a)) for a, b in (("x", 0), ("y", 0), ("z", 0), ("toolRadius", 0), ("toolCornerRadius", 0), ("toolLength", 0), ("spindleSpeed", 0), ("rapid", 0))])
    A = lambda k, t, v: rp.CreateAttribute(k, t, True).Set(v)
    for k, t, v in (("cnc:manufacturer", T.String, "ABENE"), ("cnc:model", T.String, "VHF-680 CNC"), ("cnc:control", T.String, "HEIDENHAIN iTNC 530"), ("cnc:spindlePower_kW", T.Double, 7.5), ("cnc:spindleSpeedRange_rpm", T.Double2, Gf.Vec2d(55, 5000)), ("cnc:travel_mm", T.Double3, Gf.Vec3d(800, 510, 475)), ("cnc:rapid_mm_min", T.Double3, Gf.Vec3d(6000, 6000, 4000)), ("cnc:tableLoad_kg", T.Double, 400.), ("cnc:netWeight_kg", T.Double, 2200.)): A(k, t, v)
    st.GetRootLayer().Save(); out.with_suffix(".json").write_text(json.dumps(META, indent=1)); return links

if __name__ == "__main__":
    o = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "out/asset/simready_usd" / f"{NAME}.usd"); L = build(o); print(o, "links", len(L), "mass", sum(l.mass for l in L), "faces", sum(len(p.f) for l in L for p in l.parts.values()))
