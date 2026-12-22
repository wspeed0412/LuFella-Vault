#!/usr/bin/env python3
"""Christmas Kaiju v2: remake of christmas_kaiju.glb on the frost-kaiju pipeline (ONE unioned body, no floating pieces).
python examples/make_christmas_kaiju_v2.py out_dir [version]   (needs pip install manifold3d)
Keeps: dark plum hide, red armour + crystal mane, white horns/claws/fangs, red glowing eyes, Santa hat with bobble,
green/white scarf + gold bell, string lights on the tail, same 22 bones, clips Idle/Move/Roar/Grow.
"""
import sys, os, math, numpy as np, manifold3d as mf
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.join(ROOT, "studio_tools"))
import polish as P, glbio, rigkit, validate_glb, quick_render
out = sys.argv[1] if len(sys.argv) > 1 else "kaiju_out"; VER = sys.argv[2] if len(sys.argv) > 2 else "v1"; os.makedirs(out, exist_ok=True); BUDGET = 5000
A = lambda *v: np.array(v, float)
HIDE, HIDE2, RED, RED2, WHITE, GREEN, GOLD, EYE = "#2b1a27", "#3d2636", "#c8142e", "#7d0a1c", "#f4f1ea", "#1f9a46", "#f2b41e", "#ff2414"
CDEEP, CMID, CTIP = "#6a0616", "#d0162f", "#ffd9d9"          # candy-crystal ramp (root -> tip)
BULBS = ["#ff3030", "#2ee65a", "#ffc928", "#2f8bff"]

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

def star5(c, r, depth, inner=.45):
    """Chunky 5-point star facing +/-Z."""
    c = A(*c); V = [c + A(0, 0, depth), c - A(0, 0, depth)]
    for k in range(10):
        a = math.pi/2 + k*math.pi/5; rr = r if k % 2 == 0 else r*inner; V.append(c + A(math.cos(a)*rr, math.sin(a)*rr, 0))
    F = []
    for k in range(10):
        a, b = 2+k, 2+(k+1) % 10; F += [[0, a, b], [1, b, a]]
    return solid(V, F)

def M(s): return mf.Manifold(mf.Mesh(np.asarray(s[0], np.float32), np.asarray(s[1], np.uint32)))

# ---------------- skeleton (same names as christmas_kaiju)
BONES = [("Root", -1, (0, 0, 0)), ("Hips", 0, (0, .95, -.45)), ("Chest", 1, (0, 1.2, .1)), ("Neck", 2, (0, 1.55, .4)),
         ("Head", 3, (0, 1.82, .55)), ("Jaw", 4, (0, 1.68, .68))]
LEGS = []
for nm, sx, z, par in (("FL", 1, .42, 2), ("FR", -1, .42, 2), ("BL", 1, -.62, 1), ("BR", -1, -.62, 1)):
    i = len(BONES); x = .66*sx
    BONES += [(nm+"_Up", par, (x*.85, 1.05, z)), (nm+"_Low", i, (x, .6, z+.02)), (nm+"_Paw", i+1, (x, .24, z+.08))]; LEGS.append((nm, sx, z, i))
TAIL = [(0, .95, -.8), (0, .55, -1.3), (0, .62, -1.8), (0, 1.08, -2.05)]
t0 = len(BONES)
for k, p in enumerate(TAIL): BONES.append(("Tail%d" % (k+1), 1 if k == 0 else t0+k-1, p))
BI = {b[0]: i for i, b in enumerate(BONES)}

# ---------------- connected body
core = []
def body(s, col, *chain): core.append((s, col, [BI[c] for c in chain]))
def dense(secs):
    o = [secs[0]]
    for (a, w, h), (b, w2, h2) in zip(secs, secs[1:]): o += [(tuple((A(*a)+A(*b))/2), (w+w2)/2, (h+h2)/2), (b, w2, h2)]
    return o
body(loft([((0, .93, -1.0), .26, .24), ((0, .98, -.68), .5, .42), ((0, 1.04, -.22), .46, .4), ((0, 1.2, .2), .68, .56), ((0, 1.24, .52), .56, .47)]), HIDE, "Hips", "Chest")
body(loft([((0, 1.3, .28), .42, .36), ((0, 1.62, .45), .36, .32), ((0, 1.86, .6), .33, .3)]), HIDE, "Chest", "Neck", "Head")
# head: wide skull with a squared jowl, brow shelf built in
body(loft([((0, 1.9, .34), .34, .26), ((0, 2.0, .58), .52, .35), ((0, 1.98, .86), .5, .32), ((0, 1.95, 1.04), .42, .25)]), HIDE, "Head")
body(loft([((0, 1.82, .88), .32, .17), ((0, 1.79, 1.2), .27, .14), ((0, 1.78, 1.44), .21, .115)]), HIDE2, "Head")       # muzzle
TAILC = [((0, .98, -.85), .27, .25), ((0, .58, -1.3), .22, .2), ((0, .6, -1.8), .17, .16), ((0, 1.08, -2.05), .13, .12), ((0, 1.45, -1.98), .095, .09)]
for nm, sx, z, i in LEGS:
    x = .66*sx; front = nm[0] == "F"; r = 1.0 if front else .93
    body(loft(dense([((x*.62, 1.18 if front else 1.05, z-.02), .2*r, .24*r), ((x*.95, .94, z), .27*r, .31*r), ((x, .62, z+(0 if front else -.08)), .2*r, .22*r),
               ((x, .4, z+.05), .27*r, .28*r), ((x, .2, z+.1), .23*r, .24*r)])), HIDE, nm+"_Up", nm+"_Low", nm+"_Paw")
    body(loft([((x, .02, z+.12), .31*r, .29), ((x, .2, z+.14), .31*r, .29), ((x, .3, z+.1), .22*r, .2)]), HIDE2, nm+"_Paw")
body(loft(dense(TAILC)), HIDE, "Tail1", "Tail2", "Tail3", "Tail4")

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
        wb = cl((y-.8)/.35); wl = cl((.6-y)/.22+.5); wp = cl((.27-y)/.14+.5)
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
def add(s, col, bone=None, dst=None, follow=False):
    """bone: rigid to that bone. None: rigid with the body surface it is rooted on. follow=True: every vertex copies the
    weights of its nearest body vertex (long pieces lying along the body, e.g. scarf, light wire)."""
    global whole
    if len(s) == 3: col = s[2]; s = s[:2]
    x = M(s); assert (x ^ whole).volume() > 1e-7, "floating piece at %s" % s[0].mean(0).round(2)
    whole = whole + x
    if bone: w = [(BI[bone], 1.0)]; fn = lambda i: w
    elif follow:
        near = np.linalg.norm(s[0][:, None] - WV[None], axis=2).argmin(1); fn = lambda i: top4(W[near[i]])
    else:
        d = np.linalg.norm(s[0][:, None] - WV[None], axis=2); w = top4(W[d.min(0).argsort()[:6]].mean(0)); fn = lambda i: w
    (studs if dst is None else dst).append(finish(s[0], s[1], col, fn))

def crystal(base, tip, r, bone=None, cols=(CDEEP, CMID, CTIP)):
    b, t = A(*base), A(*tip); d = t-b; u = np.cross(d, A(0, 1, 0) if abs(d[1]) < .9*np.linalg.norm(d) else A(1, 0, 0))
    u /= np.linalg.norm(u); v = np.cross(d, u); v /= np.linalg.norm(v); Vc = []
    for at, rr in ((0, .7), (.58, 1.0)):
        Vc += [b+d*at+(u*math.cos(k*math.pi/3)+v*math.sin(k*math.pi/3))*r*rr for k in range(6)]
    Vc.append(t); Fc = [[0, k+1, k] for k in range(1, 5)]
    for k in range(6):
        n = (k+1) % 6; Fc += [[k, n, n+6], [k, n+6, k+6], [k+6, n+6, 12]]
    add(solid(Vc, Fc), [cols[0]]*6+[cols[1]]*6+[cols[2]], bone)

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

def blade(base, tip, w, bone=None):
    """Cheap 8-tri blade for secondary spines: dark-red root, bright tip."""
    s = spike(base, tip, w, w*.42); add(s, [CDEEP, CMID, CMID, CMID, CMID, CTIP], bone)

# ---------------- jaw + face
add(loft([((0, 1.62, .62), .31, .11), ((0, 1.55, .96), .28, .09), ((0, 1.53, 1.36), .19, .075)]), HIDE2, "Jaw")
add(loft([((0, 1.49, .72), .2, .055), ((0, 1.46, 1.33), .13, .045)]), RED2, "Jaw")                                    # tongue
add(loft([((0, 2.03, 1.0), .09, .05), ((0, 1.92, 1.4), .13, .05)]), RED, "Head")                                      # nose plate
for s in (1, -1):
    for x, z, ln, r in ((.16, 1.37, .2, .055), (.075, 1.41, .09, .035), (.22, 1.17, .11, .042), (.25, .99, .09, .038)):
        add(spike((s*x, 1.73, z), (s*(x+.012), 1.69-ln, z+.01), r), WHITE, "Head")
    for x, z in ((.1, 1.34), (.2, 1.08)):
        add(spike((s*x, 1.57, z), (s*x, 1.72, z+.01), .042), WHITE, "Jaw")
    add(loft([((s*.085, 1.875, 1.425), .042, .018), ((s*.1, 1.875, 1.465), .03, .014)]), "#0a0508", "Head")        # nostril
    # eye: dark socket -> glowing red iris (dark rim, hot centre) -> slit pupil of white-hot fire -> highlight
    ein, eout = A(s*.13, 2.0), A(s*.4, 2.11); ec = (ein+eout)/2; ea = (eout-ein)/np.linalg.norm(eout-ein)
    add(eye_plate(ec+(ein-ec)*1.28, ec+(eout-ec)*1.22, .095, .075, .95, 1.072, 0, ["#0b0408"]*3), "dummy", "Head")
    add(eye_plate(ein, eout, .068, .056, 1.0, 1.088, .022, ["#a8000e", "#7a0009", "#ff3a1c"]), "dummy", "Head", flat)
    eb = A(-ea[1], ea[0]) * (1 if ea[0]*s > 0 else -1); eb = eb if eb[1] > 0 else -eb; pc = ec
    add(eye_plate(pc-eb*.058, pc+eb*.058, .02, .02, 1.04, 1.106, .01, ["#ffb020", "#ffb020", "#fffbe0"]), "dummy", "Head", flat)
    hl = ec + (eout-ec)*.42 + eb*.03
    add(spike((hl[0], hl[1], 1.07), (hl[0], hl[1], 1.13), .02, .02), WHITE, "Head", flat)
    add(loft([((s*.03, 2.14, 1.09), .075, .05), ((s*.23, 2.225, 1.1), .1, .062), ((s*.5, 2.33, .93), .07, .05)]), HIDE2, "Head")    # angry brow
    # candy-cane horns: alternating red/white segments, sweep out-up-back then hook forward
    hp = [A(s*.36, 2.06, .5), A(s*.58, 2.24, .4), A(s*.78, 2.44, .3), A(s*.9, 2.64, .26), A(s*.92, 2.76, .34), A(s*.86, 2.83, .44)]
    hr = [.15, .13, .11, .09, .07, .05]
    pts = []; rs = []
    for k in range(len(hp)-1):
        for f in ((0, .5) if k < 3 else (0,)): pts.append(hp[k]*(1-f)+hp[k+1]*f); rs.append(hr[k]*(1-f)+hr[k+1]*f)
    pts.append(hp[-1]); rs.append(hr[-1])
    for k in range(len(pts)-1):
        add(loft([(pts[k], rs[k], rs[k]), (pts[k+1]+(pts[k+1]-pts[k])*.06, rs[k+1], rs[k+1])], .4), WHITE if k % 2 == 0 else RED, "Head")
    # crystal mane: long red candy blades fanning from the cheeks/neck
    for ang, ln, r, y in ((30, .82, .12, 2.0), (2, .9, .13, 1.84), (-28, .76, .115, 1.68), (-55, .56, .095, 1.54)):
        a = math.radians(ang); b = A(s*.3, y, .44)
        crystal(b, b + A(s*math.cos(a), math.sin(a), -.55)*ln, r, "Head")

# ---------------- Santa hat (brim + drooping cone + bobble), all on Head
add(loft([((0, 2.26, .5), .47, .41), ((0, 2.36, .49), .5, .43), ((0, 2.43, .48), .47, .41)], .45), WHITE, "Head")         # fur brim
hat = [((0, 2.4, .48), .41, .36), ((.02, 2.56, .44), .34, .3), ((.08, 2.68, .38), .25, .22), ((.19, 2.76, .33), .17, .14),
       ((.33, 2.79, .31), .11, .095), ((.46, 2.73, .33), .07, .065)]
add(loft(hat, .35), RED, "Head")
bob = A(.54, 2.66, .34)
add(loft([(bob+A(0, -.12, 0), .06, .06), (bob+A(0, -.07, 0), .12, .12), (bob+A(0, .05, 0), .12, .12), (bob+A(0, .11, 0), .05, .05)], .4), WHITE, "Head")

# ---------------- scarf (striped collar + two hanging tails) and gold bell
NECK_A, NECK_B = A(0, 1.32, .3), A(0, 1.68, .5)
def neckpt(f): return NECK_A*(1-f)+NECK_B*f
for k, (f0, f1) in enumerate(((.12, .27), (.27, .42), (.42, .57))):
    add(loft([(neckpt(f0), .5, .44), (neckpt(f1), .5, .44)], .4), GREEN if k % 2 == 0 else WHITE, follow=True)
tailpts = [A(.24, 1.5, .78), A(.3, 1.32, .84), A(.33, 1.12, .86), A(.34, .94, .86)]
for k in range(len(tailpts)-1):
    add(loft([(tailpts[k], .11, .035), (tailpts[k+1]+(tailpts[k+1]-tailpts[k])*.08, .11, .035)], .3), WHITE if k % 2 else GREEN, "Chest")
add(loft([(tailpts[-1]+A(0, .02, 0), .13, .04), (tailpts[-1]+A(0, -.06, 0), .13, .04)], .3), WHITE, "Chest")          # fringe
add(loft([(A(.18, 1.52, .74), .06, .04), (A(.3, 1.44, .82), .07, .045)], .4), GREEN, "Chest")                         # knot
bell = A(-.02, 1.36, .86)
add(loft([(bell+A(0, .1, -.04), .035, .035), (bell+A(0, .04, 0), .08, .08), (bell+A(0, -.07, .01), .13, .13), (bell+A(0, -.11, .01), .14, .14)], .4), GOLD, "Chest")
add(loft([(bell+A(0, -.1, .01), .04, .04), (bell+A(0, -.16, .01), .035, .035)], .3), "#6b4a0a", "Chest")              # clapper

# ---------------- armour: red pauldrons, white fur cuffs, claws
for nm, sx, z, i in LEGS:
    x = .66*sx; front = nm[0] == "F"; top = 1.06 if front else .98; r = 1.0 if front else .93
    add(loft([((x*.9, top+.13, z), .21, .21), ((x*1.15, top-.02, z), .23, .3), ((x*1.18, top-.25, z), .13, .2)], .4), RED)
    add(loft([((x*1.2, top-.22, z), .14, .2), ((x*1.22, top-.3, z), .13, .19)], .4), WHITE)                            # fur trim
    o = 0 if front else -.07
    add(loft([((x, .66, z+.21+o), .05, .025), ((x, .48, z+.31+o*.5), .13, .045), ((x, .28, z+.34), .08, .03)], .5), RED)   # shin blade
    add(loft([((x, .27, z+.1), .3*r, .3*r), ((x, .38, z+.08), .29*r, .29*r)], .4), WHITE, nm+"_Paw")                    # fur cuff
    if front: crystal((x*1.18, top, z), (x*1.6, top+.55, z-.3), .13)
    else: blade((x*1.18, top, z), (x*1.5, top+.36, z-.34), .1)
    for dx in (-.19, 0, .19):
        add(loft([((x+dx, .1, z+.34), .085, .1), ((x+dx, .08, z+.5), .075, .08), ((x+dx, .02, z+.62), .025, .025)], .4), WHITE, nm+"_Paw")
# spine: centre crystals + paired side blades
for p, h, r in (((0, 1.9, .2), .62, .13), ((0, 1.62, -.04), .9, .17), ((0, 1.34, -.34), .74, .155), ((0, 1.3, -.7), .58, .13), ((0, 1.1, -1.0), .4, .1)):
    crystal((0, p[1]-.18, p[2]+.05), (0, p[1]+h*.9, p[2]-h*.55), r)
    for sd in (1, -1): blade((sd*.12, p[1]-.2, p[2]-.08), (sd*(.16+h*.36), p[1]+h*.36, p[2]-h*.5), r*.7)
for p in ((0, .72, -1.3), (0, .72, -1.78)):
    blade((0, p[1]-.1, p[2]), (0, p[1]+.3, p[2]-.16), .07)
for y, z, w in ((1.02, .72, .17), (.8, .4, .15)):                                                       # chest plates
    add(loft([((0, y+.14, z-.13), w, .06), ((0, y, z), w*1.15, .075), ((0, y-.13, z-.08), w*.6, .05)], .45), RED)

# ---------------- tail: fur band + gold star tip + string lights spiralling down the tail
add(loft([((0, 1.16, -2.08), .17, .16), ((0, 1.3, -2.06), .16, .15)], .4), WHITE, "Tail4")
add(loft([((0, 1.4, -1.98), .06, .06), ((0, 1.56, -1.98), .07, .07)], .4), GOLD, "Tail4")                              # star stem
add(star5((0, 1.64, -1.98), .3, .08), GOLD, "Tail4")
def tail_at(f):
    """Point, frame and half sizes along the tail centre line (f in 0..1)."""
    k = min(int(f*(len(TAILC)-1)), len(TAILC)-2); a = f*(len(TAILC)-1)-k
    p = A(*TAILC[k][0])*(1-a)+A(*TAILC[k+1][0])*a; w = TAILC[k][1]*(1-a)+TAILC[k+1][1]*a; h = TAILC[k][2]*(1-a)+TAILC[k+1][2]*a
    t = A(*TAILC[k+1][0])-A(*TAILC[k][0]); t /= np.linalg.norm(t); u = A(1, 0, 0)-t*t[0]; u /= np.linalg.norm(u); v = np.cross(t, u)
    return p, u, v, w, h
NW = 14; wire = []
for i in range(NW+1):
    f = .06+.78*i/NW; p, u, v, w, h = tail_at(f); th = 2*math.pi*2.2*i/NW
    wire.append((p + (u*math.cos(th)*w + v*math.sin(th)*h)*.98, math.cos(th), math.sin(th), u, v))
add(loft([(q[0], .022, .022) for q in wire], .4), "#16331d", follow=True)
for n_, i in enumerate(range(1, NW, 2)):
    q, cu, sv, u, v = wire[i]; nrm = u*cu+v*sv; nrm /= np.linalg.norm(nrm)
    add(spike(q - nrm*.015, q + nrm*.15, .065, .065), BULBS[n_ % 4], None, flat, follow=True)

# ---------------- style pipeline
def join(ms):
    r = P.join(ms); r["joints"] = np.vstack([m["joints"] for m in ms]); r["weights"] = np.vstack([m["weights"] for m in ms]); return r
body_m = join(studs); body_m = P.facet_shade(body_m, .06, seed=7); H = 2.9
body_m = P.stud_uv(body_m, .03*H); body_m = P.soften_facets(body_m, .2); body_m = P.bake_light(body_m, sky=.22, ground=.14)
glow = P.soften_facets(join(flat), .2)
static = os.path.join(out, "_s.glb"); final = os.path.join(out, "christmas_kaiju_%s.glb" % VER)
glbio.write_glb(static, [(body_m, "studs"), (glow, "flat")], os.path.join(ROOT, "textures", "studs.png"))

# ---------------- clips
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
def idle(t):
    t = t % 1; d = {("Hips", "t"): .015+.012*S(t, 2), ("Chest", "r"): (1.5*S(t), 0, 0), ("Neck", "r"): (2*S(t, 1, -.6), 0, 0),
                    ("Head", "r"): (1.2*S(t, 1, -1.1), 5*S(t), 2*S(t, 1, 1.2)), ("Jaw", "r"): (3+3*S(t, 2, -.8), 0, 0)}   # head + jaw trail the breath
    d.update(tail(t, 8)); return d
def move(t):
    t = t % 1; d = {("Hips", "t"): .06+.03*math.cos(4*math.pi*t), ("Chest", "r"): (2*S(t, 2), 0, 1.5*S(t)), ("Head", "r"): (-2*S(t, 2, -.8), 0, -3*S(t, 1, -.5))}   # head trails the body bob
    for nm, ph in (("FL", 0), ("BR", 0), ("FR", .5), ("BL", .5)):
        a = 2*math.pi*(t+ph); d[(nm+"_Up", "r")] = (-20*math.sin(a), 0, 0); d[(nm+"_Low", "r")] = (24*max(0, math.cos(a)), 0, 0); d[(nm+"_Paw", "r")] = (20*math.sin(a)-24*max(0, math.cos(a))-8*max(0, math.cos(a))**2, 0, 0)   # sole stays level, toes lift on swing
    d.update(tail(t, 11)); return d
def bump(t, c, w): return math.exp(-((t-c)/w)**2)
def roar(t):
    env = math.sin(math.pi*t)**2; open_ = bump(t, .55, .2)*env**.2; wind = bump(t, .22, .1)*env**.2
    settle = bump(t, .82, .07)                                    # follow-through: nod forward + jaw settle after the roar
    d = {("Neck", "r"): (8*wind-14*open_+3*settle, 0, 0), ("Head", "r"): (8*wind-16*open_+6*settle, 0, 2.5*math.sin(t*90)*open_), ("Jaw", "r"): (32*open_+6*bump(t, .87, .05), 0, 0),
         ("Chest", "r"): (3*wind-5*open_, 0, 0), ("Hips", "t"): .03*wind}
    for nm in ("FL", "FR"): d[(nm+"_Up", "r")] = (-6*open_, 0, 0)
    d.update({k: (v[0], v[1]*env, v[2]) for k, v in tail(t, 14, 2).items()}); return d
def grow(t):
    keys = [(0, 1), (.2, .86), (.55, 1.25), (.78, .96), (1, 1)]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if a <= t <= b: s = x+(y-x)*(1-math.cos(math.pi*(t-a)/(b-a)))/2
    return {("Root", "s"): s, ("Head", "r"): (-10*bump(t, .55, .12), 0, 0), ("Jaw", "r"): (20*bump(t, .58, .12), 0, 0)}
clips = {"Idle": clip(96, idle), "Move": clip(30, move), "Roar": clip(60, roar), "Grow": clip(36, grow)}
for n_ in ("Roar", "Grow"):
    for _, _, vals in clips[n_]["tracks"]: vals[-1] = vals[0]
rigkit.add_rig(static, final, BONES, clips); os.remove(static)
quick_render.render(glbio.read_meshes(final), 420).save(os.path.join(out, "christmas_%s_sheet.png" % VER))
r = validate_glb.check(final, BUDGET, list(clips)); print(r["ok"], r["tris"], r["bones"], r["problems"], r["bounds"])
