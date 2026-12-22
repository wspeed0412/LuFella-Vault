#!/usr/bin/env python3
"""Frostfang, the crystal ice sword, TRACED 1:1 from the user's 8-frame turntable reference.
python make_ice_sword.py out_dir   (needs numpy, Pillow, manifold3d: every piece is a closed solid, fused into ONE connected watertight mesh)
Writes: ice_sword.glb (ONE fused mesh, 1 primitive, palette texture, flat facets), vfx/snowflake.png, vfx/sparkle.png,
vfx/frost_puff.png, roblox_ice_sword_vfx.lua (ParticleEmitters + light for a Roblox Tool).
Trace: frame 1 = flat view (widths), frame 3 = edge view (thickness). 238 px (tip y24 -> pommel point y262) = 4.0 units,
sword centre line x 90 px. Y up, blade up, pommel point at y = 0, flat of the blade faces +Z.
"""
import sys, os, json, math, struct, random, numpy as np
from PIL import Image, ImageDraw, ImageFilter
out = sys.argv[1] if len(sys.argv) > 1 else "ice_sword_out"; os.makedirs(os.path.join(out, "vfx"), exist_ok=True)
S = 4.0 / 238
Y = lambda py: (262 - py) * S          # reference pixel row -> height
X = lambda px: (px - 90) * S           # reference pixel column -> x
RNG = random.Random(11)
A = lambda *v: np.array(v, float)

# ---------------- palette (sampled from the reference: deep blue panels, cyan body, ice-white edges, navy grip)
# ---------------- ANIME / CEL colouring (research: references/anime_style_items.md)
# Every triangle gets a ROLE (what it is) instead of a random colour. The colour then comes from:
#   cel band  = facet normal vs one fixed key light (3 hard bands: shadow / mid / lit), the same light for the whole sword
#   height    = gradient along the sword (light at the tip, deeper at the guard), in hard steps, not smooth noise
#   role      = rim (edge highlight) > light > body > deep (inner panels), cool blue-violet shadows, cyan-white highlights
ROLES = {   # role: (shadow, mid, lit) at the guard end, (shadow, mid, lit) at the tip end
    "deep":  (("#141a7e", "#1b36b0", "#2452d6"), ("#1a2ea0", "#2350d2", "#2f72ec")),
    "body":  (("#1a4abc", "#2683ee", "#3aaaff"), ("#2468dc", "#3ba4ff", "#62ccff")),
    "light": (("#2f80ea", "#4cb4ff", "#80d4ff"), ("#3c9cf8", "#68c8ff", "#a4e2ff")),
    "rim":   (("#3ea2ff", "#6ccaff", "#aee6ff"), ("#56b8ff", "#8ad8ff", "#d2f2ff")),
    # grip measured on the hi-res frame: (2,11,48) shadow, (4,17,59) mid, (12,38,108) wrap highlights -> saturated navy, not black
    "grip0": (("#020a2e", "#04113e", "#071a52"),) * 2, "grip1": (("#04113e", "#071a56", "#0d2670"),) * 2,
    "grip2": (("#061646", "#0c2468", "#14338a"),) * 2, "grip3": (("#081a52", "#11307c", "#1d44a2"),) * 2,
    "dark":  (("#030826", "#071345", "#0d1f66"),) * 2,     # carved insets (pommel diamonds)
}
ICE_DEEP, ICE_MID, ICE_BODY, ICE_LIGHT, ICE_EDGE = ["deep"], ["body"], ["body"], ["light"], ["rim"]
GRIP = ["grip0", "grip1", "grip2", "grip3"]
KEY = np.array([-.45, .35, .82]); KEY /= np.linalg.norm(KEY)        # one key light from the upper left front (anime convention)
tris = {"ice": [], "grip": []}          # filled AFTER the union: (p0, p1, p2, role)
ALLT = []                               # every input triangle: (p0, p1, p2, role, piece id)
PIECE = [-1]                            # current piece; every piece is a CLOSED solid, all pieces are fused into one mesh (Update 11)
def new_piece(): PIECE[0] += 1
def tri(a, b, c, col, mat="ice"): ALLT.append((A(*a), A(*b), A(*c), col, PIECE[0]))
def quad(a, b, c, d, col, mat="ice"): tri(a, b, c, col, mat); tri(a, c, d, col, mat)
def pick(group): return RNG.choice(group)

def ring_band(r0, r1, cols, mat="ice", flip=False):
    n = len(r0)
    for i in range(n):
        j = (i + 1) % n; c = cols(i) if callable(cols) else pick(cols)
        if flip: quad(r0[i], r0[j], r1[j], r1[i], c, mat)
        else: quad(r0[i], r1[i], r1[j], r0[j], c, mat)

def crystal(a, b, r, n=6, mid=.45, flat=1.0, twist=0.0, cols=None, up=(0, 0, 1)):
    """Bipyramid ice crystal from point a to point b, n-gon of radius r at fraction mid; flat squashes the z (depth) axis."""
    new_piece(); a, b = A(*a), A(*b); ax = (b - a) / np.linalg.norm(b - a)
    u = np.cross(ax, A(*up)); u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else A(1, 0, 0); v = np.cross(u, ax)
    c = a + (b - a) * mid
    rim = [c + u*r*math.cos(2*math.pi*k/n + twist) + v*r*flat*math.sin(2*math.pi*k/n + twist) for k in range(n)]
    cols = cols or (ICE_BODY + ICE_MID + ICE_LIGHT)
    for k in range(n):
        j = (k + 1) % n
        tri(a, rim[k], rim[j], cols[0]); tri(b, rim[j], rim[k], cols[-1] if len(cols) > 1 else cols[0])   # outward winding (checked)

# ======================= Update 12: FULL REBUILD (geometry, relief, proportions measured on the hi-res frame) =======================
import manifold3d as mf
CUTS = {}                                            # cutter piece -> piece it is carved out of (grooves, recesses, insets)
def new_cut(target): new_piece(); CUTS[PIECE[0]] = target
def facet_role(cols):
    """same role for every triangle of one flat facet (role picked from the facet normal) -> no patchwork"""
    return lambda n, c: cols[int(abs(n[0]*7.31 + n[1]*3.17 + n[2]*5.71)*9) % len(cols)]
def hull(pts, rolefn, cut=None):
    """closed convex solid around pts (manifold hull: outward, consistent winding); every triangle gets a role from its normal"""
    new_cut(cut) if cut is not None else new_piece()
    g = mf.Manifold.hull_points(np.array(pts, np.float32)).to_mesh()
    V = np.asarray(g.vert_properties)[:, :3].astype(float)
    for i, j, k in np.asarray(g.tri_verts):
        a, b, c = V[i], V[j], V[k]; n = np.cross(b - a, c - a); n /= np.linalg.norm(n) + 1e-12
        tri(a, b, c, rolefn(n, (a + b + c)/3))
    return PIECE[0]
def loft(rings, a0, a1, role):
    """closed loft: apex a0 -> rings -> apex a1, one consistent winding (checked edge by edge); role(ring_index, side_index)"""
    new_piece(); n = len(rings[0])
    for i in range(n):
        j = (i + 1) % n
        tri(a0, rings[0][i], rings[0][j], role(0, i))
        for k, (r0, r1) in enumerate(zip(rings, rings[1:])): quad(r0[i], r1[i], r1[j], r0[j], role(k, i))
        tri(a1, rings[-1][j], rings[-1][i], role(len(rings) - 1, i))
    return PIECE[0]
def frame(a, b, up=(0, 0, 1)):
    a, b = A(*a), A(*b); ax = (b - a)/np.linalg.norm(b - a)
    u = np.cross(ax, A(*up)); u = u/np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else A(1, 0, 0)
    return a, b, ax, u, np.cross(u, ax)
def xtal(a, b, r, n=6, mid=.42, flat=1.0, twist=0.0, cols=None, up=(0, 0, 1), jit=.16):
    """real crystal: short base prism, widest shoulder, long faceted point; irregular (radius + angle jitter) = fractured ice"""
    a, b, ax, u, v = frame(a, b, up); L = np.linalg.norm(b - a); pts = [a, b]
    for t, rs in ((.10, .72), (mid, 1.0), (mid + (1 - mid)*.35, .62)):
        c = a + (b - a)*t
        for k in range(n):
            ang = 2*math.pi*k/n + twist + RNG.uniform(-.18, .18); rr = r*rs*(1 + RNG.uniform(-jit, jit))
            pts.append(c + u*rr*math.cos(ang) + v*rr*flat*math.sin(ang))
    return hull(pts, facet_role(cols or ["body", "light", "body", "rim"]))
crystal = xtal

# ---------------- BLADE: traced jagged outline (Update 10), now a 12-sided DOUBLE-BEVEL section
HI_L = [(244, 86), (250, 140), (252, 205), (248, 248), (236, 254), (225, 300), (206, 355), (205, 395), (198, 430), (192, 490),
        (180, 545), (166, 578), (198, 584), (200, 615), (190, 650), (184, 700), (176, 732)]
HI_R = [(244, 86), (270, 125), (290, 175), (310, 230), (320, 270), (328, 320), (341, 372), (309, 380), (308, 410), (310, 440),
        (318, 480), (322, 520), (318, 560), (326, 600), (340, 640), (352, 670), (358, 700), (362, 732)]
to_old = lambda x, y: (90 + (x - 266)/4.916, 24 + (y - 86)/4.916)
def edge_at(pts, y):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if y0 <= y <= y1: return x0 + (x1 - x0)*(y - y0)/max(1e-9, y1 - y0)
    return pts[-1][0]
YS = sorted(set([y for _, y in HI_L] + [y for _, y in HI_R]))
OUT = [(to_old(edge_at(HI_L, y), y)[1], to_old(edge_at(HI_L, y), y)[0], to_old(edge_at(HI_R, y), y)[0]) for y in YS]
DENSE = []
for (p0, l0, r0), (p1, l1, r1) in zip(OUT, OUT[1:]):
    for f in ((0, .34, .67) if p1 - p0 > 6 else (0, .5) if p1 - p0 > 3 else (0,)): DENSE.append((p0 + (p1 - p0)*f, l0 + (l1 - l0)*f, r0 + (r1 - r0)*f))
DENSE.append(OUT[-1])
secs, ROWS, SEG = [], [], []
SEGB = (82, 124)                                     # the reference's jagged steps: right corner (old y 82), left corner (old y 124)
SEGX = (-.05, .07, -.03)                             # each stacked segment has its OWN ridge line (zig-zag spine)
for py, l, r in DENSE[1:]:
    sg = 0 if py < SEGB[0] else 1 if py < SEGB[1] else 2; SEG.append(sg)
    xl, xr = X(l), X(r); w = xr - xl; y = Y(py); t = min(.085, .03 + .16*w)
    # facet lines at FIXED fractions (tested: per-row jitter made blotchy camouflage patches) -> long crisp facet strips
    xm = (xl + xr)/2 + SEGX[sg]*w; b1, b2, f1, f2 = .065*w, .065*w, .22*w, .22*w
    fr = [A(xl, y, 0), A(xl + b1, y, t*.34), A(xl + f1, y, t*.8), A(xm, y, t), A(xr - f2, y, t*.76), A(xr - b2, y, t*.32), A(xr, y, 0)]
    secs.append(fr + [A(p[0], y, -p[2]) for p in fr[5:0:-1]]); ROWS.append((y, xl, xr, [p[0] for p in fr], [p[2] for p in fr]))
tip = A(X(to_old(244, 86)[0]), Y(24), 0); last = secs[-1]; base = A((last[0][0] + last[6][0])/2, last[0][1] - .02, 0)
BROLE = ["rim", "light", "body", "deep", "body", "rim"]*2      # two-tone across the ridge (lit half / shadow half), bright bevels
BROLE2 = ["rim", "body", "deep", "body", "light", "rim"]*2   # middle segment: shadow half swaps side -> reads as a separate crystal
BLADE = loft(secs, tip, base, lambda k, i: (BROLE2 if SEG[min(k, len(SEG) - 1)] == 1 else BROLE)[i])
def surf(x, y):
    """front surface height of the blade at (x, y) (back is the mirror)"""
    for (y0, *r0), (y1, *r1) in zip(ROWS, ROWS[1:]):
        if y1 <= y <= y0:
            f = (y0 - y)/max(1e-9, y0 - y1)
            return (1 - f)*np.interp(x, r0[2], r0[3]) + f*np.interp(x, r1[2], r1[3])
    return 0.0
def row_at(y):
    for (y0, l0, r0, *_), (y1, l1, r1, *_) in zip(ROWS, ROWS[1:]):
        if y1 <= y <= y0: f = (y0 - y)/max(1e-9, y0 - y1); return l0 + (l1 - l0)*f, r0 + (r1 - r0)*f
    return ROWS[-1][1], ROWS[-1][2]

# carved FROST CRACKS: thin V-grooves (bright walls) branching in from the bevel line, both flats (the reference's white crack lines)
def groove(p0, p1, sgn, hw=.012, d=.02, target=BLADE, role="rim"):
    z0 = min(surf(*p0), surf(*p1)); dd = min(d, z0*.45); H = .05; top = hw*(dd + H)/dd
    dirv = A(p1[0] - p0[0], p1[1] - p0[1], 0); dirv /= np.linalg.norm(dirv) + 1e-12; nrm = A(-dirv[1], dirv[0], 0)
    q0, q1 = A(*p0, 0) - dirv*.004, A(*p1, 0) + dirv*.004; pts = []
    for q in (q0, q1):
        pts += [q + A(0, 0, sgn*(z0 - dd)), q + nrm*top + A(0, 0, sgn*(z0 + H)), q - nrm*top + A(0, 0, sgn*(z0 + H))]
    hull(pts, lambda n, c: role, cut=target)
CR = random.Random(5)
for sgn in (1, -1):
    for _ in range(16):
        y = CR.uniform(Y(150), Y(40)); xl, xr = row_at(y); w = xr - xl
        side = CR.choice((-1, 1)); x = (xl + w*CR.uniform(.07, .12)) if side < 0 else (xr - w*CR.uniform(.07, .12))
        p = (x, y)
        for s in range(CR.choice((2, 3))):
            ang = math.radians(CR.uniform(25, 70))*(1 if CR.random() < .65 else -1)
            L = CR.uniform(.05, .11); q = (p[0] - side*L*math.cos(ang), p[1] + L*math.sin(ang))
            ql, qr = row_at(q[1]); qw = qr - ql
            q = (min(max(q[0], ql + qw*.09), qr - qw*.09), q[1])
            if abs(q[0] - p[0]) + abs(q[1] - p[1]) < .02: break
            groove(p, q, sgn); p = q

# GEM PANELS: each sits in its own recess (bright gap = the crack lines around the reference's dark-blue panels)
PLATES = [(44, 88.5, 3.2, 26), (66, 86.5, 4.2, 24), (69, 95.5, 4.4, 26),
          (96, 83.5, 5.2, 26), (100, 93.5, 5.2, 30), (132, 82, 5.5, 14), (136, 95, 6.5, 18)]
for py, px, hw, hh in PLATES:
    for sgn in (1, -1):
        cx, cy = X(px), Y(py); hwu, hhu = hw*S, hh*S/2
        shape = [(-.85, .4), (.05, 1), (.85, .35), (.9, -.3), (-.05, -1), (-.9, -.35)]
        poly = lambda s: [A(cx + hwu*a*s, cy + hhu*b*s, 0) for a, b in shape]
        zs = [surf(p[0], p[1]) for p in poly(1.16)] + [surf(cx, cy)]; zmin, zmax = min(zs), max(zs)
        floor = max(zmin - .012, .55*zmin, .012)        # never carve through the thin tip (front + back recesses)
        hull([p + A(0, 0, sgn*floor) for p in poly(1.16)] + [p + A(0, 0, sgn*(zmax + .2)) for p in poly(1.16)], lambda n, c: "body" if abs(n[2]) > .8 else "rim", cut=BLADE)
        top = [A(cx + hwu*.05, cy + hhu*.5, sgn*(zmax + .03)), A(cx - hwu*.05, cy - hhu*.5, sgn*(zmax + .03))]
        hull([p + A(0, 0, sgn*(floor - .02)) for p in poly(1)] + [A(cx, cy, 0) + (p - A(cx, cy, 0))*.86 + A(0, 0, sgn*(zmax + .016)) for p in poly(1)] + top,
             lambda n, c, s=sgn: "deep" if n[2]*s > .75 else "rim")

# STEP LIPS: at each jagged step the upper crystal segment overlaps the lower one -> raised lip with a bright down-facing face
for pyb in SEGB:
    yb = Y(pyb)
    for sgn in (1, -1):
        xl, xr = row_at(yb - .05); w = xr - xl; pts = []
        for x in (xl + .03, xl + w*.3, (xl + xr)/2, xr - w*.3, xr - .03):
            z = min(surf(x, yb + .01), surf(x, yb - .1))
            pts += [A(x, yb + .015, sgn*(z - .012)), A(x, yb - .01, sgn*(z + .026)), A(x, yb - .11, sgn*(z - .006))]
        hull(pts, lambda n, c: "rim" if n[1] < -.3 else "light")

# EDGE SERRATIONS: small up-out shards all along both edges (the reference's jagged crystalline silhouette)
for k in []:   # (tested: rows of serration teeth read as thorns, not as the reference's big jagged chunks -> off)
    y, xl, xr = ROWS[k][:3]; w = xr - xl
    for side, x in ((-1, xl), (1, xr)):
        if RNG.random() < .4: continue
        L = RNG.uniform(.05, .09); ang = math.radians(RNG.uniform(14, 32))
        a = (x - side*.035, y - .03, 0); b = (x + side*L*math.cos(ang), y + L*math.sin(ang), 0)
        xtal(a, b, RNG.uniform(.026, .036), n=4, mid=.45, flat=.4, cols=["rim", "light"])
# original traced chips (notch + bigger chips, frames 1, 4, 5)
for (py, px, dx, dy) in [(104, 97, 4, -7), (70, 81.5, -3, -8), (118, 77.5, -4, -9), (132, 101.5, 4, -8), (88, 100, 3, -9),
                         (128, 77, -5, 6), (140, 76, -4, -7), (146, 103, 5, -6), (55, 95, 3, -8), (98, 78, -3, 7)]:
    xtal((X(px) - dx*S*.3, Y(py) - dy*S*.4, 0), (X(px + dx), Y(py + dy), 0), 2.2*S, n=5, mid=.35, flat=.6, cols=["light", "rim"])
# crystals growing out of BOTH FLATS at the blade root (edge view of the reference: spikes stick out front and back over the guard)
for sgn in (1, -1):
    for (px, py, dx, dy, dz, r) in [(84, 150, -5, -10, .15, 3), (95, 148, 6, -12, .17, 3.2), (90, 143, 1, -14, .12, 2.4), (80, 141, -6, -6, .09, 2)]:
        a = (X(px), Y(py), sgn*.02); b = (X(px + dx), Y(py + dy), sgn*dz)
        xtal(a, b, r*S, n=5, mid=.35, flat=.8, cols=["body", "light", "rim"], up=(1, 0, 0))

# ---------------- CROSSGUARD: traced cluster, every crystal now irregular + secondary crystals branching off the main ones
def gx(a, b, r, n=5, mid=.35, flat=.9, cols=None, kids=1):
    xtal(a, b, r, n=n, mid=mid, flat=flat, cols=cols)
    a, b = A(*a), A(*b)
    for _ in range(kids):
        s = a + (b - a)*RNG.uniform(.25, .45); d = (b - a)*RNG.uniform(.45, .6); ang = RNG.choice((-1, 1))*math.radians(RNG.uniform(22, 38))
        c, si = math.cos(ang), math.sin(ang); d2 = A(d[0]*c - d[1]*si, d[0]*si + d[1]*c, d[2] + RNG.uniform(-.06, .06))
        xtal(s, s + d2, r*RNG.uniform(.45, .6), n=4, mid=.3, flat=flat, cols=["light", "rim", "body"])
gx((X(90), Y(164), 0), (X(90), Y(193), 0), 10*S, n=6, mid=.25, flat=1.0, cols=["body", "deep", "light"], kids=0)   # centre down-crystal
gx((X(90), Y(174), 0), (X(90), Y(152), 0), 8*S, n=6, mid=.4, flat=1.0, cols=["body", "light"], kids=0)            # collar into the blade
for sgn in (1, -1):
    ox = 90 + sgn*3
    gx((X(ox), Y(173), 0), (X(90 + sgn*20), Y(153), 0), 7*S, cols=["body", "light", "rim"], kids=1)       # main wing up-out
    gx((X(ox), Y(171), 0), (X(90 + sgn*16), Y(156), sgn*.06), 5*S, cols=["body", "light"], kids=0)            # second wing
    gx((X(90 + sgn*4), Y(172), 0), (X(90 + sgn*19), Y(187), 0), 5.5*S, cols=["body", "deep", "light"])  # point down-out
    gx((X(90 + sgn*5), Y(176), 0), (X(90 + sgn*9), Y(192), 0), 4*S, n=4, cols=["deep", "body"], kids=0)  # inner down point
    gx((X(90 + sgn*8), Y(169), 0), (X(90 + sgn*13), Y(156), 0), 3.5*S, n=4, cols=["light", "rim"], kids=0)
    gx((X(90), Y(172), 0), (X(90 + sgn*5), Y(168), sgn*.19), 6*S, flat=1, cols=["body", "light"], kids=0)          # front/back (edge-view depth)
    gx((X(90), Y(169), 0), (X(90 - sgn*7), Y(157), sgn*.13), 4*S, n=4, flat=1, cols=["light", "body"], kids=0)
    gx((X(90), Y(176), 0), (X(90 + sgn*6), Y(186), sgn*.14), 4*S, n=4, flat=1, cols=["body", "deep"], kids=0)
# collar of down-pointing V crystals biting onto the top of the grip (hi-res frame: V points over the grip)
for k in range(6):
    ang = 2*math.pi*k/6 + .3; cz, sz = math.cos(ang), math.sin(ang)
    xtal((.06*cz, 1.27, .055*sz), (.15*cz, 1.08, .12*sz), .035, n=4, mid=.3, flat=.7, cols=["body", "light", "deep"], up=(0, 1, 0))

# ---------------- GRIP (measured on the hi-res frame: visible 1.17 -> 0.62, ~0.22 wide, saturated navy (4,17,59) with lighter
# wrap highlights): a 16-sided core with a 2-start HELICAL WRAP carved into it (real relief, not paint)
GY0, GY1, GR, GD = .50, 1.30, .092, .0065     # grip:pommel width .54 like the reference
def wrapf(th, y):
    f = (th/(2*math.pi)*2 + y/.072) % 1.0
    return min(1.0, 3.4*(1 - abs(2*f - 1)))       # flat-topped band, narrow V gap between turns
grings = []
for y in np.arange(GY0, GY1 + 1e-9, .011):
    grings.append([A((GR + GD*wrapf(th, y))*math.cos(th), y, (GR + GD*wrapf(th, y))*.96*math.sin(th)) for th in np.arange(16)*2*math.pi/16])
def grip_role(k, i):
    th = (i + .5)*2*math.pi/16; y = GY0 + (k + .5)*.011; p = wrapf(th, y)
    return "grip0" if p < .35 else "grip1" if p < .7 else "grip2" if p < .97 else "grip3"
loft(grings, A(0, GY0 - .01, 0), A(0, GY1 + .01, 0), grip_role)

# ---------------- POMMEL (rebuilt from the hi-res frame + the user's side view): 4-way star crystal, widest at y .32,
# horns up-out at the top hugging the grip (front AND side), long point down, DARK DIAMOND INSET on all four faces
PR = [(.64, .085, .07, .065), (.56, .16, .12, .09), (.46, .17, .13, .1), (.33, .215, .155, .115), (.22, .14, .105, .08), (.10, .06, .047, .04)]
prings = []
for y, rx, rz, rd in PR:
    ring = []
    for k in range(8):
        ang = k*math.pi/4; rr = (rx if k in (0, 4) else rz if k in (2, 6) else rd)
        ring.append(A(rr*math.cos(ang), y, rr*math.sin(ang)))
    prings.append(ring)
POM = loft(prings, A(0, .70, 0), A(0, 0, 0), lambda k, i: ("rim" if i % 2 == 0 else "light") if k < 4 else ("light" if i % 2 == 0 else "body"))
for sgn in (1, -1):
    xtal((sgn*.10, .50, 0), (sgn*.19, .72, 0), .055, n=5, mid=.3, flat=.6, cols=["light", "rim"])                # crown horns = the pommel's top corners          # horns (front view)
    xtal((0, .50, sgn*.075), (0, .69, sgn*.15), .046, n=5, mid=.3, flat=.6, cols=["light", "rim"], up=(1, 0, 0))   # horns (side view)
    for s2 in (1, -1):
        xtal((sgn*.045, .55, s2*.04), (sgn*.09, .66, s2*.085), .018, n=4, mid=.3, cols=["rim", "light"])        # small inner spikes
def rad_at(y, col):
    ys = [p[0] for p in PR][::-1]; rs = [p[col] for p in PR][::-1]; return float(np.interp(y, ys, rs))
for dvec, col in ((A(0, 0, 1), 2), (A(0, 0, -1), 2), (A(1, 0, 0), 1), (A(-1, 0, 0), 1)):
    side = np.cross(A(0, 1, 0), dvec); R = rad_at(.36, col)
    dia = lambda h, w, y0=.36: [A(0, y0 + h, 0), A(0, y0, 0) + side*w, A(0, y0 - h*1.15, 0), A(0, y0, 0) - side*w]
    cutp = [p + dvec*(R - .024 - abs(p[1] - .36)*.25) for p in dia(.13, .062)] + [p + dvec*(R + .12) for p in dia(.13, .062)]
    hull(cutp, lambda n, c: "dark", cut=POM)
    gem = [p + dvec*(R - .05) for p in dia(.095, .036)] + [A(0, .42, 0) + dvec*(R - .014), A(0, .30, 0) + dvec*(R - .014)]
    hull(gem, lambda n, c, d=dvec: "light" if np.dot(n, d) > .3 else "body")

# ---------------- FUSE: cutters carved out of their piece, then every piece unioned into ONE connected watertight mesh
def solid(rows):
    key = {}; V = []; F = []; FID = []
    for gi, (a, b, c, role, pc) in rows:
        ids = []
        for p in (a, b, c):
            k = tuple(np.round(p, 6))
            if k not in key: key[k] = len(V); V.append(p)
            ids.append(key[k])
        if len(set(ids)) == 3: F.append(ids); FID.append(gi)
    V = np.array(V); F = np.array(F)
    vol = sum(np.dot(V[i], np.cross(V[j], V[k])) for i, j, k in F)/6
    if vol < 0: F = F[:, ::-1]
    m = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32), face_id=np.array(FID, np.uint32)))
    return m, vol
groups = {}
for gi, tr in enumerate(ALLT): groups.setdefault(tr[4], []).append((gi, tr))
problems = []; SOL = {}
for pc in sorted(groups):
    m, vol = solid(groups[pc])
    if m.is_empty() or m.status() != mf.Error.NoError: problems.append(("not closed", pc, str(m.status()))); continue
    SOL[pc] = m
for pc, tgt in CUTS.items():
    if pc in SOL: SOL[tgt] = SOL[tgt] - SOL[pc]
pending = [(pc, m) for pc, m in sorted(SOL.items()) if pc not in CUTS]
whole = pending.pop(0)[1]                            # the blade
while pending:
    left = [(pc, m) for pc, m in pending if (m ^ whole).volume() <= 1e-9]
    for pc, m in pending:
        if (pc, m) not in left: whole = whole + m
    if len(left) == len(pending):
        problems += [("FLOATING", pc, np.round(groups[pc][0][1][0], 3).tolist()) for pc, _ in left]; break
    pending = left
parts = whole.decompose()
for p in parts: print("part vol", round(p.volume(), 6), np.round(np.asarray(p.to_mesh().vert_properties)[:, :3].mean(0), 3))
print("pieces", len(groups) - len(CUTS), "cutters", len(CUTS), "-> connected parts", len(parts), "problems", problems)
assert len(parts) == 1 and not problems, "sword is not one connected solid"
g = whole.to_mesh(); V = np.asarray(g.vert_properties)[:, :3].astype(float); F = np.asarray(g.tri_verts).astype(int); FID = np.asarray(g.face_id).astype(int)
for (i, j, k), fid in zip(F, FID):
    tris["ice"].append((V[i], V[j], V[k], ALLT[fid][3]))

# ---------------- palette texture + GLB (flat shading: own vertices per triangle)
RL = list(ROLES); NB, NH = 3, 8                     # 3 cel bands, 8 hard height steps
img = Image.new("RGB", (len(RL)*NB, NH)); px = img.load()
hexrgb = lambda h: np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], float)
for ri, r in enumerate(RL):
    lo_, hi_ = ROLES[r]
    for b in range(NB):
        for h in range(NH):
            f = h/(NH - 1); c = hexrgb(lo_[b])*(1 - f) + hexrgb(hi_[b])*f
            px[ri*NB + b, NH - 1 - h] = tuple(int(v) for v in c)
pal_png = os.path.join(out, "ice_sword_palette.png"); img.save(pal_png)
BLADE0, BLADE1 = Y(152), Y(24)                       # height gradient runs guard -> tip (ice parts below the guard use the guard end)
def uv_of(role, n, y):
    d = float(np.dot(n, KEY)); b = 0 if d < -.15 else (1 if d < .5 else 2)
    if role == "rim": b = max(b, 1)                  # edge highlights never fall into the shadow band
    f = min(1, max(0, (y - BLADE0)/(BLADE1 - BLADE0))); h = min(NH - 1, int(f*NH))
    col = RL.index(role)*NB + b
    return ((col + .5)/(len(RL)*NB), (NH - 1 - h + .5)/NH)

def build(mat):
    P, N, U = [], [], []
    for a, b, c, col in tris[mat]:
        n = np.cross(b - a, c - a); L = np.linalg.norm(n)
        if L < 1e-12: continue
        n /= L; uv = uv_of(col, n, (a[1] + b[1] + c[1])/3)
        for p in (a, b, c): P.append(p); N.append(n); U.append(uv)
    return np.array(P, np.float32), np.array(N, np.float32), np.array(U, np.float32)

def write_glb(path):
    bin_ = bytearray(); views, accs, prims = [], [], []
    def view(data, target=None):
        b = data.tobytes(); views.append(dict(buffer=0, byteOffset=len(bin_), byteLength=len(b), **({"target": target} if target else {})))
        bin_.extend(b + b"\0"*(-len(b) % 4)); return len(views) - 1
    def acc(arr, typ, mm=False, target=34962, ctype=5126):
        a = dict(bufferView=view(arr, target), componentType=ctype, count=len(arr), type=typ)
        if mm: a["min"] = arr.min(0).tolist(); a["max"] = arr.max(0).tolist()
        accs.append(a); return len(accs) - 1
    raw = open(pal_png, "rb").read(); iv = view(np.frombuffer(raw, np.uint8))
    mats = [dict(name="Ice", pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=.1, roughnessFactor=.26),
                 emissiveTexture=dict(index=0), emissiveFactor=[.3, .3, .3])]   # one fused mesh -> one material
    ntri = 0
    for mi, m in enumerate(("ice", "grip")):
        if not tris[m]: continue
        P, Nn, U = build(m); ntri += len(P)//3
        idx = np.arange(len(P), dtype=np.uint32)
        prims.append(dict(attributes=dict(POSITION=acc(P, "VEC3", True), NORMAL=acc(Nn, "VEC3"), TEXCOORD_0=acc(U, "VEC2")),
                          indices=acc(idx, "SCALAR", target=34963, ctype=5125), material=mi))
    g = dict(asset=dict(version="2.0", generator="LuFellasVault make_ice_sword"), scene=0, scenes=[dict(nodes=[0])],
             nodes=[dict(name="Frostfang", mesh=0)], meshes=[dict(name="Frostfang", primitives=prims)], materials=mats,
             images=[dict(bufferView=iv, mimeType="image/png")], samplers=[dict(magFilter=9728, minFilter=9728)],
             textures=[dict(source=0, sampler=0)], accessors=accs, bufferViews=views, buffers=[dict(byteLength=len(bin_))])
    js = json.dumps(g, separators=(",", ":")).encode(); js += b" "*(-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js); f.write(struct.pack("<II", len(bin_), 0x004E4942)); f.write(bin_)
    return ntri

# ---------------- VFX textures (Roblox ParticleEmitter / three.js sprites)
def snowflake(sz=256):
    im = Image.new("RGBA", (sz, sz)); d = ImageDraw.Draw(im); c = sz/2; R = sz*.44; w = max(2, sz//40)
    for k in range(6):
        a = math.pi/3*k; ex, ey = c + R*math.cos(a), c + R*math.sin(a); d.line((c, c, ex, ey), fill=(255, 255, 255, 255), width=w)
        for f, L in ((.45, .2), (.7, .16), (.88, .1)):
            px, py = c + R*f*math.cos(a), c + R*f*math.sin(a)
            for s in (1, -1):
                b = a + s*math.pi/4; d.line((px, py, px + R*L*math.cos(b), py + R*L*math.sin(b)), fill=(255, 255, 255, 255), width=w)
    d.ellipse((c - w*2, c - w*2, c + w*2, c + w*2), fill=(255, 255, 255, 255))
    glow = im.filter(ImageFilter.GaussianBlur(sz/60)); return Image.alpha_composite(glow, im)
def sparkle(sz=256):
    im = Image.new("L", (sz, sz)); px = im.load(); c = sz/2
    for y in range(sz):
        for x in range(sz):
            dx, dy = abs(x - c)/c, abs(y - c)/c
            v = max(math.exp(-dy*40)*(1 - dx)**2, math.exp(-dx*40)*(1 - dy)**2, .6*math.exp(-(dx*dx + dy*dy)*30))
            px[x, y] = int(255*min(1, v*1.6))
    return Image.merge("RGBA", (Image.new("L", (sz, sz), 255), Image.new("L", (sz, sz), 255), Image.new("L", (sz, sz), 255), im))
def frost_puff(sz=256):
    al = Image.new("L", (sz, sz)); d = ImageDraw.Draw(al); r = random.Random(3)
    for _ in range(9):
        cx, cy, rr = r.uniform(.3, .7)*sz, r.uniform(.3, .7)*sz, r.uniform(.14, .24)*sz
        d.regular_polygon((cx, cy, rr), 7, rotation=r.uniform(0, 60), fill=200)
    al = al.filter(ImageFilter.GaussianBlur(sz/40))
    return Image.merge("RGBA", (Image.new("L", (sz, sz), 150), Image.new("L", (sz, sz), 200), Image.new("L", (sz, sz), 255), al))
snowflake().save(os.path.join(out, "vfx", "snowflake.png")); sparkle().save(os.path.join(out, "vfx", "sparkle.png")); frost_puff().save(os.path.join(out, "vfx", "frost_puff.png"))

LUA = r'''-- Frostfang VFX for a Roblox Tool (traced from the reference turntable). NOT verified in Roblox Studio.
-- Setup:
-- 1. Import ice_sword.glb (Avatar/3D Importer) as a MeshPart, name it "Handle", put it in a Tool.
--    The model is 4 studs long, pommel point at the bottom; the grip centre is 1.03 studs above the pommel point,
--    0.97 below the Handle centre. Starting point for the hand: tool.Grip = CFrame.new(0, -0.97, 0) (adjust in Studio).
--    Suggested: Handle.Material = Enum.Material.Glass, Handle.Transparency = 0.05 (or keep SmoothPlastic + the texture).
-- 2. Upload vfx/snowflake.png, vfx/sparkle.png, vfx/frost_puff.png as images and paste their ids below.
-- 3. Put this Script (server Script) inside the Tool.
local SNOW, SPARK, PUFF = "rbxassetid://0", "rbxassetid://0", "rbxassetid://0"   -- <- your uploaded image ids

local tool = script.Parent
local handle = tool:WaitForChild("Handle")

-- invisible box over the blade + guard so the particles come from the whole blade, like the reference
local fx = Instance.new("Part")
fx.Name = "BladeFX"; fx.Size = Vector3.new(0.7, 2.4, 0.3); fx.Transparency = 1
fx.CanCollide = false; fx.CanQuery = false; fx.CanTouch = false; fx.Massless = true
fx.CFrame = handle.CFrame * CFrame.new(0, 0.8, 0)   -- blade + guard span 1.6..4.0 studs -> centre 0.8 above the Handle centre
local weld = Instance.new("WeldConstraint"); weld.Part0 = handle; weld.Part1 = fx; weld.Parent = fx
fx.Parent = tool

local light = Instance.new("PointLight")
light.Color = Color3.fromRGB(110, 180, 255); light.Brightness = 2; light.Range = 8; light.Parent = fx

local function ns(points) local k = {} for i, p in ipairs(points) do k[i] = NumberSequenceKeypoint.new(p[1], p[2]) end return NumberSequence.new(k) end

local function emitter(name, tex, rate, life, size, speed, transparency, rotSpeed, color, lightEmission)
	local p = Instance.new("ParticleEmitter")
	p.Name = name; p.Texture = tex; p.Rate = rate
	p.Lifetime = NumberRange.new(life[1], life[2]); p.Size = size
	p.Speed = NumberRange.new(speed[1], speed[2]); p.SpreadAngle = Vector2.new(180, 180)
	p.Transparency = transparency; p.Rotation = NumberRange.new(0, 360); p.RotSpeed = NumberRange.new(-rotSpeed, rotSpeed)
	p.Color = ColorSequence.new(color); p.LightEmission = lightEmission
	p.Shape = Enum.ParticleEmitterShape.Box; p.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	p.Acceleration = Vector3.new(0, 0.5, 0); p.Drag = 1
	p.Parent = fx
	return p
end

-- soft light-blue frost puffs (most of the cloud in the reference)
emitter("FrostPuffs", PUFF, 16, {0.8, 1.6}, ns({{0, 0.25}, {0.5, 0.5}, {1, 0.65}}), {0.1, 0.4},
	ns({{0, 1}, {0.2, 0.55}, {1, 1}}), 30, Color3.fromRGB(150, 195, 255), 0.6)
-- white snowflakes
emitter("Snowflakes", SNOW, 5, {1.2, 2.0}, ns({{0, 0.22}, {1, 0.32}}), {0.2, 0.5},
	ns({{0, 1}, {0.2, 0.05}, {0.8, 0.2}, {1, 1}}), 60, Color3.fromRGB(235, 245, 255), 0.5)
-- quick 4-point star glints
emitter("Sparkles", SPARK, 4, {0.25, 0.45}, ns({{0, 0}, {0.35, 0.9}, {1, 0}}), {0, 0.05},
	ns({{0, 0}, {1, 0}}), 0, Color3.fromRGB(255, 255, 255), 1)
'''
open(os.path.join(out, "roblox_ice_sword_vfx.lua"), "w").write(LUA)
n = write_glb(os.path.join(out, "ice_sword.glb"))
P = np.concatenate([build(m)[0] for m in tris if tris[m]])
print("tris", n, "bounds", P.min(0).round(3).tolist(), P.max(0).round(3).tolist())
