#!/usr/bin/env python3
"""Voltram, the Storm Ram (from the user's reference sheet): stud-style quadruped pet, same pipeline as the kaiju examples.
python examples/make_storm_ram.py out_dir [version]   (needs pip install manifold3d)
Layered leaf-shaped fleece tufts (shingled back-and-down, light lilac-grey, darker roots), charcoal face + legs, glowing cyan
eyes under a heavy angry brow, ridged golden spiral horns, leaf crest, cheek ruff + chest bib, yellow lightning bolts on the
thighs, fleece ankle cuffs, cloven hooves, hanging leaf tail. 20 bones (kaiju names, 2 tail bones); clips Idle/Move/Roar/Grow.
"""
import sys, os, math, random, numpy as np, manifold3d as mf
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.join(ROOT, "studio_tools"))
import polish as P, glbio, rigkit, validate_glb, quick_render
out = sys.argv[1] if len(sys.argv) > 1 else "ram_out"; VER = sys.argv[2] if len(sys.argv) > 2 else "v1"; os.makedirs(out, exist_ok=True); BUDGET = 5000
A = lambda *v: np.array(v, float)
FLEECE, DARK, DARK2, HOOF, NOSE, GOLD, GOLD2, BOLT = "#8f92a8", "#3f4250", "#6a6e7c", "#626672", "#17181d", "#f5b82c", "#e3a422", "#ffd21f"
TUFTS = [("#b9bccd", "#d3d5e1", "#eceef5"), ("#b0b3c6", "#c8cad9", "#e4e6ef"), ("#b8b3cc", "#d0cce2", "#e9e8f2")]   # root, body, tip (bright, lilac shadow)   # root, body, tip
RNG = random.Random(11)
def solid(V, F):
    V = np.asarray(V, float); F = np.asarray(F, int)
    T = V[F]; vol = np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2])).sum()
    if vol < 0: F = F[:, [0, 2, 1]]
    return V, F

def loft(secs, c=0.32):
    """secs: [(centre, half_w, half_h)] -> chamfered-block tube (8-sided, flat ends)."""
    C = np.array([s[0] for s in secs], float); T = np.gradient(C, axis=0); V = []; F = []; n = len(secs)
    for (p, w, h), t in zip(secs, T):
        t = t / np.linalg.norm(t); u = A(1, 0, 0) - t * t[0]
        if np.linalg.norm(u) < 1e-3: u = A(0, 0, 1) - t * t[2]
        u /= np.linalg.norm(u); v = np.cross(t, u)
        for x, y in ((1, 1-c), (1-c, 1), (c-1, 1), (-1, 1-c), (-1, c-1), (c-1, -1), (1-c, -1), (1, c-1)):
            V.append(np.asarray(p, float) + u*x*w + v*y*h)
    for i in range(n-1):
        for j in range(8):
            a, b = i*8+j, i*8+(j+1) % 8; F += [[a, b, b+8], [a, b+8, a+8]]
    for k in range(1, 7): F += [[0, k+1, k], [(n-1)*8, (n-1)*8+k, (n-1)*8+k+1]]
    return solid(V, F)

def spike(base, tip, w, th=None):
    b, t = A(*base), A(*tip); d = t-b; u = np.cross(d, A(0, 1, 0) if abs(d[1]) < .9*np.linalg.norm(d) else A(1, 0, 0))
    u /= np.linalg.norm(u); v = np.cross(d, u); v /= np.linalg.norm(v); th = th or w*.55; m = b + d*.35
    V = [b, m+u*w, m+v*th, m-u*w, m-v*th, t]
    return solid(V, [[0, 2, 1], [0, 3, 2], [0, 4, 3], [0, 1, 4], [5, 1, 2], [5, 2, 3], [5, 3, 4], [5, 4, 1]])

def M(s): return mf.Manifold(mf.Mesh(np.asarray(s[0], np.float32), np.asarray(s[1], np.uint32)))

# ---------------- skeleton (kaiju bone names; short 2-bone tail)
BONES = [("Root", -1, (0, 0, 0)), ("Hips", 0, (0, 1.35, -.7)), ("Chest", 1, (0, 1.42, .38)), ("Neck", 2, (0, 1.58, .74)),
         ("Head", 3, (0, 1.8, .95)), ("Jaw", 4, (0, 1.47, 1.2))]
LEGS = []
for nm, sx, z, par in (("FL", 1, .45, 2), ("FR", -1, .45, 2), ("BL", 1, -.78, 1), ("BR", -1, -.78, 1)):
    i = len(BONES); x = .46*sx
    BONES += [(nm+"_Up", par, (x*.85, 1.02, z)), (nm+"_Low", i, (x, .6, z+.01)), (nm+"_Paw", i+1, (x, .27, z+.02))]; LEGS.append((nm, sx, z, i))
t0 = len(BONES); BONES += [("Tail1", 1, (0, 1.78, -1.2)), ("Tail2", t0, (0, 1.9, -1.45))]
BI = {b[0]: i for i, b in enumerate(BONES)}

# ---------------- connected body: fleece barrel, neck, charcoal head + muzzle, short charcoal legs
core = []
def body(s, col, *chain): core.append((s, col, [BI[c] for c in chain]))
def dense(secs):
    o = [secs[0]]
    for (a, w, h), (b, w2, h2) in zip(secs, secs[1:]): o += [(tuple((A(*a)+A(*b))/2), (w+w2)/2, (h+h2)/2), (b, w2, h2)]
    return o
TORSO = [(-1.32, 1.48, .34, .3), (-1.12, 1.46, .54, .46), (-.7, 1.475, .62, .525), (-.2, 1.53, .68, .59), (.25, 1.59, .74, .65), (.58, 1.56, .72, .64), (.84, 1.46, .6, .56), (1.0, 1.39, .4, .39)]   # long low barrel: shoulder hump, back slopes to a round rump, chest drops under the chin
def vloft(secs, c=.32):
    """loft() with VERTICAL sections (frame fixed to X/Y): a path that rises/drops does not tilt the sections."""
    V_, F_ = loft([((0, 0, z), w, h) for z, y, w, h in secs], c); V_ = V_.copy()
    for k, (z, y, w, h) in enumerate(secs): V_[k*8:k*8+8, 1] += y
    return V_, F_
body(vloft(TORSO, .42), FLEECE, "Hips", "Chest")      # rounder barrel; vertical sections so surf() matches the real surface
body(loft([((0, 1.5, .5), .36, .36), ((0, 1.64, .78), .3, .3), ((0, 1.78, .9), .3, .3)]), FLEECE, "Chest", "Neck", "Head")
HEAD = [((0, 1.8, .7), .3, .3), ((0, 1.84, .92), .36, .33), ((0, 1.78, 1.12), .35, .3), ((0, 1.7, 1.27), .3, .25)]
body(loft(HEAD, .4), DARK, "Head")
body(loft([((0, 1.55, 1.08), .26, .17), ((0, 1.54, 1.38), .25, .16), ((0, 1.53, 1.5), .2, .13)]), DARK2, "Head")         # muzzle
for nm, sx, z, i in LEGS:
    x = .46*sx; front = nm[0] == "F"
    body(loft(dense([((x*.7, 1.12, z), .2, .24), ((x*.95, .92, z), .23, .26), ((x, .6, z), .18, .19), ((x, .36, z+.01), .16, .17), ((x, .15, z+.02), .155, .16)])),
         DARK, nm+"_Up", nm+"_Low", nm+"_Paw")
body(loft([((0, 1.74, -1.12), .14, .13), ((0, 1.82, -1.34), .12, .11), ((0, 1.92, -1.5), .08, .08)]), FLEECE, "Tail1", "Tail2")      # tail stub; the tuft sticks out back-up

man = []; ids = {}
for s, col, ch in core:
    x = M(s).as_original(); assert not x.is_empty(), "bad solid"; ids[x.original_id()] = (col, ch); man.append(x)
U = man[0]
for x in man[1:]: U = U + x
assert len(U.decompose()) == 1, "body is not one connected piece"
g = U.to_mesh(); V = np.asarray(g.vert_properties)[:, :3].astype(float); F = np.asarray(g.tri_verts).astype(int)
runs = list(g.run_index); src = np.zeros(len(F), int)
for k, oid in enumerate(g.run_original_id): src[runs[k]//3:(runs[k+1]//3 if k+1 < len(runs) else len(F))] = oid

cl = lambda v: min(max(v, 0.0), 1.0)
LEGCH = {BI[n+"_Up"]: (BI[n+"_Up"], BI[n+"_Low"], BI[n+"_Paw"], BI["Chest" if n[0] == "F" else "Hips"]) for n, *_ in LEGS}
def seg_dist(p, ch, k):
    """Distance from p to bone ch[k] as a SEGMENT (its joint -> next joint in the chain; the last bone extends 60 % of the previous
    segment). Nearest-JOINT distance gave the chest front 53 % Head weight (neck front is closer to the Head joint)."""
    a = A(*BONES[ch[k]][2])
    if k+1 < len(ch): e = A(*BONES[ch[k+1]][2])
    elif k > 0: e = a + (a - A(*BONES[ch[k-1]][2]))*.6
    else: return float(np.linalg.norm(p - a))
    v = e - a; t = min(max(np.dot(p - a, v)/max(np.dot(v, v), 1e-9), 0.0), 1.0); return float(np.linalg.norm(p - (a + v*t)))
def chain_w(p, ch):
    if len(ch) == 1: return {ch[0]: 1.0}
    if ch[0] in LEGCH:
        up, lo, paw, par = LEGCH[ch[0]]; y = p[1]
        wb = cl((y-.86)/.3); wl = cl((.62-y)/.2+.5); wp = cl((.3-y)/.1+.5)
        return {par: wb, up: (1-wb)*(1-wl), lo: (1-wb)*wl*(1-wp), paw: (1-wb)*wl*wp}
    d = np.array([seg_dist(p, ch, k) for k in range(len(ch))]); a, b = np.argsort(d)[:2]      # capsule weighting
    wa, wb = 1/(d[a]**4+1e-6), 1/(d[b]**4+1e-6); return {ch[a]: wa/(wa+wb), ch[b]: wb/(wa+wb)}

_, first, weld = np.unique(np.round(V, 4), axis=0, return_index=True, return_inverse=True); weld = weld.reshape(-1)
WV = V[first]; N = len(WV); W = np.zeros((N, len(BONES))); cnt = np.zeros(N)
for oid, (col, ch) in ids.items():
    for v in np.unique(weld[F[src == oid]]):
        for j, w in chain_w(WV[v], ch).items(): W[v, j] += w
        cnt[v] += 1
W /= cnt[:, None]
E0 = weld[F][:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2); E0 = np.vstack([E0, E0[:, ::-1]])
for _ in range(4):
    acc = np.zeros_like(W); deg = np.zeros(N); np.add.at(acc, E0[:, 0], W[E0[:, 1]]); np.add.at(deg, E0[:, 0], 1)
    W = .5*W + .5*acc/np.maximum(deg, 1)[:, None]

def top4(w):
    j = np.argsort(w)[::-1][:4]; v = w[j]/w[j].sum(); return [(int(a), float(b)) for a, b in zip(j, v)]
def finish(V_, F_, col, weights):
    m = P.mesh(V_, F_); n = len(V_); J = np.zeros((n, 4), int); Q = np.zeros((n, 4))
    for i in range(n):
        for k, (j, w) in enumerate(weights(i)): J[i, k] = j; Q[i, k] = w
    m["joints"], m["weights"] = J, Q
    if isinstance(col, str): return P.paint(m, col)
    m["col"] = np.array([P.rgb(c) for c in col]); return m

studs = []
for oid, (col, ch) in ids.items():
    f = F[src == oid]
    if not len(f): continue
    used, inv = np.unique(f, return_inverse=True); studs.append(finish(V[used], inv.reshape(-1, 3), col, lambda i: top4(W[weld[used[i]]])))

whole = U; flat = []; NFLOAT = [0]
LEGB = [i for i, b in enumerate(BONES) if b[0].endswith(("_Up", "_Low", "_Paw"))]
HEADB = [BI[n] for n in ("Neck", "Head", "Jaw")]
BODYV = (W[:, LEGB].sum(1) < .5) & (W[:, HEADB].sum(1) < .25)
# skinned add-ons (fleece) copy weights from TRUNK skin only: fleece beside a leg must not follow the leg, and back fleece must not
# take Head weight that smoothing leaked onto the shoulder top. Head fleece (crest, ruff) is bound to Head explicitly.
def add(s, col, bone=None, dst=None, follow=False, render=None):
    """bone: rigid to that bone. None: rigid with the body surface it is rooted on. follow=True: every vertex copies the
    weights of its nearest body vertex (long pieces lying along the body, e.g. scarf, light wire)."""
    global whole
    if len(s) == 3: col = s[2]; s = s[:2]
    x = M(s); assert (x ^ whole).volume() > 1e-7, "floating piece at %s" % s[0].mean(0).round(2)
    whole = whole + x
    if bone: w = [(BI[bone], 1.0)]; fn = lambda i: w
    elif follow:
        q_ = s[0][0] + (s[0] - s[0][0])*.35        # anchored at the root (vertex 0): weights vary smoothly along the piece, mostly from the root's skin
        near = np.linalg.norm(q_[:, None] - WV[BODYV][None], axis=2).argmin(1); fn = lambda i: top4(W[BODYV][near[i]])
    else:
        d = np.linalg.norm(s[0][:, None] - WV[None], axis=2); w = top4(W[d.min(0).argsort()[:6]].mean(0)); fn = lambda i: w
    if render is not None: s, col = render[:2], render[2]
    (studs if dst is None else dst).append(finish(s[0], s[1], col, fn))

def eye_plate(inner, outer, top_h, bot_h, zb, zf, dome, cols):
    """Almond eye plate on the face (+Z): 8-point outline from inner to outer corner, flat back at zb, domed front at zf.
    cols = (front rim, back, front centre) -> radial gradient on the front."""
    inner, outer = A(*inner), A(*outer); a = outer-inner; L = np.linalg.norm(a); a /= L; b = A(-a[1], a[0])
    if b[1] < 0: b = -b
    ring = [(0, 0)] + [(t, top_h*math.sin(math.pi*t**.8)) for t in (.25, .5, .75)] + [(1, 0)] + [(t, -bot_h*math.sin(math.pi*t)) for t in (.75, .5, .25)]
    P2 = [inner + a*t*L + b*y for t, y in ring]; c2 = sum(P2)/len(P2); n = len(P2)
    V = [A(p[0], p[1], zf) for p in P2] + [A(p[0], p[1], zb) for p in P2] + [A(c2[0], c2[1], zf+dome), A(c2[0], c2[1], zb)]
    F = []
    for k in range(n):
        j = (k+1) % n; F += [[2*n, k, j], [2*n+1, n+j, n+k], [k, n+k, n+j], [k, n+j, j]]
    s_ = solid(V, F); return s_[0], s_[1], [cols[0]]*n + [cols[1]]*n + [cols[2], cols[1]]

def leaf(base, tip, nrm, w, th=None, cols=None, bone=None, dst=None):
    """Leaf-shaped fleece tuft (8 tris): flat diamond lying along the surface (width across, thin ridge along nrm),
    root buried in the body. cols = (root, body, tip): dark root -> light tip reads as layered fluff."""
    cols = cols or RNG.choice(TUFTS); b, t = A(*base), A(*tip); d = t-b; nrm = A(*nrm)
    sd = np.cross(d, nrm); sd /= np.linalg.norm(sd); up = np.cross(sd, d); up /= np.linalg.norm(up)
    if np.dot(up, nrm) < 0: up = -up
    th = th or w*.55; m = b + d*.42
    V = [b, m+sd*w, m+up*th, m-sd*w, m-up*th*.5, t]
    add(solid(V, [[0, 2, 1], [0, 3, 2], [0, 4, 3], [0, 1, 4], [5, 1, 2], [5, 2, 3], [5, 3, 4], [5, 4, 1]]),
        [cols[0], cols[1], cols[2], cols[1], cols[1], cols[2]], bone, dst, follow=bone is None)   # SKINNED: per-vertex body weights, no rigid chunks

def torso_at(z):
    zs = [s[0] for s in TORSO]; return [np.interp(z, zs, [s[k] for s in TORSO]) for k in (1, 2, 3)]
def surf(z, phi):
    """Point on the barrel's ellipse at angle phi (0 = +X side, 90 = top) and its outward normal."""
    """The barrel is a chamfered OCTAGON (vloft c=.42: |x|<=1, |y|<=1, |x|+|y|<=1.58 in section units), not an ellipse: on the
    diagonal faces the ellipse lies ~.08 inside, which buried those shards. Cast the ray onto the real octagon instead."""
    y, w, h = torso_at(z); c, s = math.cos(phi), math.sin(phi); ac, as_ = abs(c), abs(s)
    cand = [(1/ac if ac > 1e-6 else 9, A(np.sign(c)/w, 0, 0)), (1/as_ if as_ > 1e-6 else 9, A(0, np.sign(s)/h, 0)), (1.58/(ac+as_), A(np.sign(c)/w, np.sign(s)/h, 0))]
    t, n = min(cand, key=lambda q: q[0]); p = A(w*c*t, y+h*s*t, z); return p, n/np.linalg.norm(n)

# ---------------- fleece: EVEN scale pattern. Rows every .26 along the body, shards every .3 of ARC LENGTH around the octagon
# section (equal angles bunch shards on the flat faces and leave gaps on the corners), staggered half a step per row,
# one size and one direction everywhere (down-and-back), all lifted the same amount.
def arc_points(z, step, offset):
    ph = np.radians(np.linspace(-70, 250, 641)); P_ = [surf(z, f) for f in ph]; pts = np.array([q[0] for q in P_])
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]); out_ = []
    for t in np.arange(offset*step + step*.25, s_[-1] - step*.25, step):
        i = min(np.searchsorted(s_, t), len(ph)-1); out_.append(P_[i])
    return out_
for r, z in enumerate(np.arange(-1.22, .9, .26)):
    for p, n in arc_points(z, .3, .5*(r % 2)):
        g = A(0, -1, 0) - n*n[1]; side = min(1.0, abs(n[0])*1.4)
        if z > .72: d = A(0, -.7, .3) + n*.25                                  # chest: fall down-forward
        else: d = A(0, 0, -.8) + g*(.25 + .5*side) + n*(.1 + .2*side)     # top shards lie flatter: lifted ones show dark edge-on slits from behind
        d /= np.linalg.norm(d)
        leaf(p - n*(.08 if z > .72 else .025), p + d*.42, n, .25, .08)
# belly + thigh fringe: long shards hang over the tops of the legs (jagged lower outline)
for z in np.linspace(-1.05, .7, 7):
    for phi in (-20, -62, -118, -160):
        p, n = surf(z, math.radians(phi)); d = A(0, -1, -.2) + n*.25; d /= np.linalg.norm(d)
        leaf(p - n*.04, p + d*.42, n, .22, .07)

# rump cap: shards on the tapering back end (seen from behind), falling down-back
for fr, phis in ((.92, (-160, -125, -90, -55, -20, 15, 165)), (.5, (-130, -90, -50, 50, 130))):
    for ph in phis:
        p, n = surf(-1.25, math.radians(ph)); y0 = torso_at(-1.25)[0]; p = A(p[0]*fr, y0 + (p[1]-y0)*fr, -1.3); nn = n*.4 + A(0, 0, -1); nn /= np.linalg.norm(nn)
        d = A(0, -1, -.35) + n*.25; d /= np.linalg.norm(d); leaf(p - nn*.03, p + d*.4, nn, .22, .07)
# ---------------- head: crest, cheek ruff, chest bib, ears
HC = A(0, 1.84, .95)
add(loft([((0, 1.8, .62), .33, .33), ((0, 1.86, .8), .39, .36), ((0, 1.9, .98), .37, .3)], .4), FLEECE, "Head")   # fleece hood over skull back/top; face stays a charcoal mask
for k, ang in enumerate((-52, -30, -12, 6, 24, 44, 62)):                        # leaf crest fanning up from the brow
    a = math.radians(ang); b = HC + A(.17*math.sin(a), .26, .12 - .02*abs(ang)/60)
    ln = .6 - .004*abs(ang-6)*1.5; leaf(b, b + A(math.sin(a)*.85, math.cos(a), -.25)/1.33*ln, A(0, 0, 1), .17, bone="Head", cols=TUFTS[0])
for k, ang in enumerate((-30, 0, 30)):
    a = math.radians(ang); b = HC + A(.14*math.sin(a), .22, -.1)
    leaf(b, b + A(math.sin(a)*.6, .8, -.55)*.48, A(0, .3, -1), .18, bone="Head", cols=TUFTS[1])
for s in (1, -1):
    for y, z, dx, dy in ((1.97, 1.02, .9, .15), (1.8, 1.05, 1, -.25), (1.62, 1.08, .8, -.65), (1.56, 1.04, .45, -.9)):   # cheek ruff framing the face
        b = A(s*.27, y, z); leaf(b, b + A(s*dx, dy, -.35)/np.linalg.norm(A(dx, dy, .35))*.46, A(0, 0, 1), .19, bone="Head")
    for y, z in ((1.9, .78), (1.66, .8)):
        b = A(s*.3, y, z); leaf(b, b + A(s*.75, -.3, -.6)*.5, A(s, 0, 0), .2, bone="Head")
for x in (-.26, -.09, .09, .26):                                                     # chest bib under the chin
    for y, z, ln in ((1.52, .92, .5), (1.28, .94, .48), (1.12, .84, .42)):
        b = A(x, y, z); leaf(b, b + A(x*.5, -1, .38)/1.08*ln, A(0, 0, 1), .21, .07, bone="Chest")   # hangs from the chest: must not take Head weight from the chin above
for s in (1, -1):                                                                # small charcoal ears, under the horns
    leaf(A(s*.3, 1.76, .86), A(s*.68, 1.62, .98), A(0, 1, .2), .1, .04, (DARK, DARK2, "#8a8fa0"), "Head")

# ---------------- face: muzzle, nose, mouth, eyes under an angry brow
add(loft([((0, 1.6, 1.46), .1, .045), ((0, 1.6, 1.53), .085, .04)], .45), NOSE, "Head")
add(loft([((0, 1.62, 1.42), .035, .02), ((0, 1.58, 1.51), .025, .02)], .45), NOSE, "Head")
add(loft([((0, 1.44, 1.13), .2, .06), ((0, 1.42, 1.38), .17, .05), ((0, 1.43, 1.47), .12, .04)]), DARK, "Jaw")
for s in (1, -1):
    add(loft([((s*.02, 1.47, 1.5), .05, .012), ((s*.12, 1.49, 1.46), .04, .012)], .45), NOSE, "Head")             # mouth line
    ein, eout = A(s*.06, 1.76), A(s*.29, 1.79); ec = (ein+eout)/2
    add(eye_plate(ec+(ein-ec)*1.3, ec+(eout-ec)*1.25, .085, .07, 1.2, 1.3, 0, ["#15161c"]*3), "dummy", "Head")
    add(eye_plate(ein, eout, .065, .055, 1.24, 1.315, .012, ["#18c8f0", "#0a7fa8", "#b8faff"]), "dummy", "Head", flat)
    add(eye_plate(ec-A(s*.035, .01), ec+A(s*.035, .01), .03, .03, 1.28, 1.33, .006, ["#0b5a7a", "#0b5a7a", "#0e6d92"]), "dummy", "Head", flat)
    hl = ec + A(s*.05, .025); add(spike((hl[0], hl[1], 1.3), (hl[0], hl[1], 1.345), .016, .016), "#ffffff", "Head", flat)
    add(loft([((s*.03, 1.83, 1.27), .05, .035), ((s*.18, 1.9, 1.29), .09, .04), ((s*.36, 1.95, 1.2), .07, .04)]), "#2a2c35", "Head")   # brow slopes down to the nose

# ---------------- golden spiral horns: ridged 8-sided tube (parallel-transport frames, no twisting) on a tilted spiral
def tube(pts, rads, cols):
    pts = [A(*p) for p in pts]; T = [pts[1]-pts[0]] + [pts[k+1]-pts[k-1] for k in range(1, len(pts)-1)] + [pts[-1]-pts[-2]]
    T = [t/np.linalg.norm(t) for t in T]; u = np.cross(T[0], A(0, 1, 0)); u /= np.linalg.norm(u); V = []; F = []; C_ = []
    for k, (p, t, r) in enumerate(zip(pts, T, rads)):
        if k: u = u - t*np.dot(u, t); u /= np.linalg.norm(u)
        v = np.cross(t, u)
        for j in range(8):
            a_ = 2*math.pi*(j+.5)/8; V.append(p + (u*math.cos(a_) + v*math.sin(a_))*r)
        C_ += [cols[k]]*8
    n = len(pts)
    for i in range(n-1):
        for j in range(8):
            a_, b_ = i*8+j, i*8+(j+1) % 8; F += [[a_, b_, b_+8], [a_, b_+8, a_+8]]
    for k in range(1, 7): F += [[0, k+1, k], [(n-1)*8, (n-1)*8+k, (n-1)*8+k+1]]
    v_, f_ = solid(V, F); return v_, f_, C_
for s in (1, -1):
    al = math.radians(22); dd = A(s*math.sin(al), 0, math.cos(al)); C = A(s*.62, 1.86, .86)
    pts = [A(s*.18, 1.98, .9), A(s*.4, 2.18, .88)]; rad = [.16, .18]
    n = 18
    for k in range(n+1):
        f = k/n; th = math.radians(75 + 325*f); r = .42 - .22*f
        pts.append(C + (dd*math.cos(th) + A(0, 1, 0)*math.sin(th))*r + A(s*.22*f, 0, 0)); rad.append(.18 - .11*f**1.1)
    rr = [r*(1.09 if k % 2 else .97) for k, r in enumerate(rad)]
    add(tube(pts, rr, [GOLD if k % 2 else GOLD2 for k in range(len(pts))]), None, "Head")

# ---------------- legs: lightning bolts on the thighs, fleece ankle cuffs, cloven hooves
BOLT2D = [(-.05, .2), (.09, .2), (.025, .045), (.1, .045), (-.07, -.23), (-.01, -.035), (-.085, -.035)]
def ear_clip(P2):
    idx = list(range(len(P2))); T = []
    area = sum(P2[i][0]*P2[(i+1) % len(P2)][1] - P2[(i+1) % len(P2)][0]*P2[i][1] for i in range(len(P2)))
    sg = 1 if area > 0 else -1
    def cr(o, a, b): return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    while len(idx) > 3:
        for k in range(len(idx)):
            i0, i1, i2 = idx[k-1], idx[k], idx[(k+1) % len(idx)]
            if sg*cr(P2[i0], P2[i1], P2[i2]) <= 0: continue
            if any(sg*cr(P2[i0], P2[i1], P2[j]) > 0 and sg*cr(P2[i1], P2[i2], P2[j]) > 0 and sg*cr(P2[i2], P2[i0], P2[j]) > 0 for j in idx if j not in (i0, i1, i2)): continue
            T.append((i0, i1, i2)); idx.pop(k); break
    T.append(tuple(idx)); return T
def prism2d(P2, c, ua, ub, nrm, back, front):
    V = [c + ua*x + ub*y + nrm*front for x, y in P2] + [c + ua*x + ub*y + nrm*back for x, y in P2]; m = len(P2); F = []
    for t in ear_clip(P2): F += [list(t), [t[0]+m, t[2]+m, t[1]+m]]
    for k in range(m):
        j = (k+1) % m; F += [[k, k+m, j+m], [k, j+m, j]]
    return solid(V, F)
for nm, sx, z, i in LEGS:
    x = .46*sx; front = nm[0] == "F"; be = math.radians(28 if front else -28)
    nrm = A(sx*math.cos(be), 0, math.sin(be)); ua = np.cross(A(0, 1, 0), nrm)*sx; c = A(x*.95, .78, z) + nrm*.2
    add(prism2d(BOLT2D, c, ua*1.3, A(0, 1, 0)*1.3, nrm, -.05, .035), BOLT, nm+"_Up")
    add(loft([((x, .25, z+.02), .2, .21), ((x, .4, z+.01), .21, .22)], .45), FLEECE, nm+"_Paw")
    for k in range(6):
        a = 2*math.pi*k/6 + .2; o = A(math.cos(a), 0, math.sin(a)); b = A(x, .42, z+.02) + o*.17
        leaf(b, b + (o*.45 + A(0, -1, 0))/1.1*.27, o, .13, bone=nm+"_Paw")
    hz = z+.04
    for dx in (-.085, .085):
        add(loft([((x+dx, 0, hz+.01), .085, .2), ((x+dx, .1, hz+.01), .088, .2), ((x+dx, .22, hz-.01), .075, .17)], .35), HOOF, nm+"_Paw")
    add(loft([((x, .03, hz-.12), .14, .06), ((x, .2, hz-.12), .13, .05)], .35), HOOF, nm+"_Paw")

# ---------------- tail tuft: shards fan back-and-up from the top of the rump
TAILC = ("#c3c6d6", "#dfe1eb", "#f6f7fb")                                         # light roots: the tuft is seen from behind
for dx, dy, ln, w in ((0, .35, .44, .22), (-.18, .15, .38, .2), (.18, .15, .38, .2), (-.1, -.12, .34, .19), (.1, -.12, .34, .19)):
    b = A(dx*.5, 1.88, -1.42); dd_ = A(dx*1.6, dy, -1)
    leaf(b, b + dd_/np.linalg.norm(dd_)*ln, A(1 if dx >= 0 else -1, .35, 0), w, w*.3, TAILC, "Tail2")      # faces sideways: a fan, not edge-on prongs from the side
# ---------------- style pipeline (KS: final scale, so the pet stands in the kaiju height range)
KS = float(os.environ.get("RAM_SCALE", "1.1"))
def join(ms):
    r = P.join(ms); r["joints"] = np.vstack([m["joints"] for m in ms]); r["weights"] = np.vstack([m["weights"] for m in ms]); return r
body_m = join(studs); glow = join(flat); body_m["pos"] = body_m["pos"]*KS; glow["pos"] = glow["pos"]*KS
BONES = [(n_, p_, tuple(A(*x_)*KS)) for n_, p_, x_ in BONES]
body_m = P.facet_shade(body_m, .03, seed=7); H = 2.9          # tuft colour gradients already add facet variety: half the kaiju jitter
body_m = P.stud_uv(body_m, .03*H); body_m = P.soften_facets(body_m, .2); body_m = P.bake_light(body_m, sky=.22, ground=.14)
glow = P.soften_facets(glow, .2)
static = os.path.join(out, "_s.glb"); final = os.path.join(out, "storm_ram_%s.glb" % VER)
glbio.write_glb(static, [(body_m, "studs"), (glow, "flat")], os.path.join(ROOT, "textures", "studs.png"))

def q(rx=0, ry=0, rz=0):
    def one(i, d):
        a = math.radians(d)/2; v = [0, 0, 0, math.cos(a)]; v[i] = math.sin(a); return v
    def mul(a, b): return [a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1], a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],
                           a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3], a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]]
    return mul(mul(one(2, rz), one(1, ry)), one(0, rx))
def clip(n, fn):
    frames = [fn(i/n) for i in range(n+1)]; tr = []
    for name in frames[0]:
        j = BI[name[0]]; kind = name[1]; vals = [f[name] for f in frames]
        if kind == "r": tr.append((j, "rotation", [q(*v) for v in vals]))
        elif kind == "t":
            rest = A(*BONES[j][2]) - (A(*BONES[BONES[j][1]][2]) if BONES[j][1] >= 0 else 0)
            tr.append((j, "translation", [rest + A(0, v, 0) for v in vals]))
        else: tr.append((j, "scale", [[v]*3 for v in vals]))
    return dict(fps=30, n=n+1, tracks=tr)
S = lambda t, k=1, ph=0: math.sin(2*math.pi*k*t + ph) if ph else math.sin(2*math.pi*k*(t % 1))
def tail(t, a, k=1):
    """Overlapping action: each segment lags the previous (phase -.9 per bone) and swings wider toward the tip (x.75 .. x1.35)."""
    return {("Tail%d" % i, "r"): (0, a*(.55+.2*i)*S(t, k, -.9*i), 0) for i in range(1, 5)}
S = lambda t, k=1, ph=0: math.sin(2*math.pi*k*t + ph) if ph else math.sin(2*math.pi*k*(t % 1))
def tail(t, a, k=1):
    """Overlapping action: tail tip lags the root (phase -.9 per bone) and swings wider."""
    return {("Tail%d" % i, "r"): (0, a*(.55+.3*i)*S(t, k, -.9*i), 0) for i in (1, 2)}
def idle(t):
    t = t % 1; d = {("Hips", "t"): .012+.01*S(t, 2), ("Chest", "r"): (1.5*S(t), 0, 0), ("Neck", "r"): (2*S(t, 1, -.6), 0, 0),
                    ("Head", "r"): (1.5*S(t, 1, -1.1), 6*S(t), 2*S(t, 1, 1.2)), ("Jaw", "r"): (2+2*S(t, 2, -.8), 0, 0)}
    d.update(tail(t, 10)); return d
def move(t):
    t = t % 1; d = {("Hips", "t"): .05+.03*math.cos(4*math.pi*t), ("Chest", "r"): (2*S(t, 2), 0, 1.5*S(t)), ("Head", "r"): (-3*S(t, 2, -.8), 0, -3*S(t, 1, -.5))}
    for nm, ph in (("FL", 0), ("BR", 0), ("FR", .5), ("BL", .5)):
        a = 2*math.pi*(t+ph); d[(nm+"_Up", "r")] = (-20*math.sin(a), 0, 0); d[(nm+"_Low", "r")] = (24*max(0, math.cos(a)), 0, 0); d[(nm+"_Paw", "r")] = (20*math.sin(a)-24*max(0, math.cos(a))-8*max(0, math.cos(a))**2, 0, 0)
    d.update(tail(t, 14)); return d
def bump(t, c, w): return math.exp(-((t-c)/w)**2)
def roar(t):
    """Ram 'roar' = stomp + head-butt: rear back, slam the horns down-forward, bleat, settle."""
    env = math.sin(math.pi*t)**2; wind = bump(t, .25, .1); butt = bump(t, .5, .1); settle = bump(t, .8, .07)
    d = {("Neck", "r"): (-12*wind+22*butt-4*settle, 0, 0), ("Head", "r"): (-10*wind+16*butt-5*settle, 0, 3*math.sin(t*90)*butt), ("Jaw", "r"): (14*bump(t, .62, .09)+4*bump(t, .86, .05), 0, 0),
         ("Chest", "r"): (-5*wind+6*butt, 0, 0), ("Hips", "t"): .04*wind}
    for nm in ("FL", "FR"): d[(nm+"_Up", "r")] = (-12*wind+4*butt, 0, 0); d[(nm+"_Paw", "r")] = (12*wind-4*butt, 0, 0)
    d.update({k: (v[0], v[1]*env, v[2]) for k, v in tail(t, 18, 2).items()}); return d
def grow(t):
    keys = [(0, 1), (.2, .86), (.55, 1.25), (.78, .96), (1, 1)]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if a <= t <= b: s = x+(y-x)*(1-math.cos(math.pi*(t-a)/(b-a)))/2
    return {("Root", "s"): s, ("Head", "r"): (-10*bump(t, .55, .12), 0, 0), ("Jaw", "r"): (12*bump(t, .58, .12), 0, 0)}
clips = {"Idle": clip(96, idle), "Move": clip(30, move), "Roar": clip(60, roar), "Grow": clip(36, grow)}
for n_ in ("Roar", "Grow"):
    for _, _, vals in clips[n_]["tracks"]: vals[-1] = vals[0]
rigkit.add_rig(static, final, BONES, clips); os.remove(static)
quick_render.render(glbio.read_meshes(final), 420).save(os.path.join(out, "storm_ram_%s_sheet.png" % VER))
r = validate_glb.check(final, BUDGET, list(clips)); print(r["ok"], r["tris"], r["bones"], r["problems"], r["bounds"])
