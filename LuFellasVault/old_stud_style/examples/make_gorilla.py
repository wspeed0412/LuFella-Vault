#!/usr/bin/env python3
"""Gravemaw, the Void Gorilla (traced from the user's reference sheet): stud-style knuckle-walking gorilla, same pipeline as the
kaiju/ram examples. python examples/make_gorilla.py out_dir [version]   (needs pip install manifold3d)
Proportions TRACED from the sheet's FRONT and LEFT views (row-by-row silhouette widths, 312 px = 2.8 units, see
references/reference_tracing.md): huge shoulders + forearms, fists planted, short thick legs, hunched back, head pushed forward.
Black fur, light-grey face mask / chest plate / fists / feet, purple fur flames (crest, shoulders, forearms, thighs, back),
glowing purple eyes under a heavy angry brow. 18 bones; clips Idle / Move (knuckle walk) / Roar (fists-up roar) / Grow.
"""
import sys, os, math, random, numpy as np, manifold3d as mf
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.join(ROOT, "studio_tools"))
import polish as P, glbio, rigkit, validate_glb, quick_render
out = sys.argv[1] if len(sys.argv) > 1 else "gorilla_out"; VER = sys.argv[2] if len(sys.argv) > 2 else "v1"; os.makedirs(out, exist_ok=True); BUDGET = 5000
A = lambda *v: np.array(v, float)
# palette = the sheet's COLOR PALETTE row: near-black, grey, off-white, purple x3
BLACK, BLACK2, GREY, LIGHT, LIGHT2, MOUTH = "#363542", "#45444f", "#7f7e8a", "#dddce3", "#c3c2cc", "#3a1650"
PURPLE = ("#5a24b8", "#8445ea", "#a874f5")
FURP = ("#1c1b23", "#3b2a66", "#8445ea")             # purple-tipped crown spike          # root, body, tip
FURK = ("#1c1b23", "#2f2e39", "#4a4956")            # black fur shard ramp
FURW = ("#9d9ca8", "#cfced6", "#ecebf0")            # white fur accent
RNG = random.Random(5)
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

# ---------------- skeleton (traced joint positions; +X = the gorilla's left)
BONES = [("Root", -1, (0, 0, 0)), ("Hips", 0, (0, 1.0, -.16)), ("Chest", 1, (0, 1.62, -.04)), ("Neck", 2, (0, 2.14, .14)),
         ("Head", 3, (0, 2.36, .42)), ("Jaw", 4, (0, 2.12, .62))]
ARMS, LEGS = [], []
for nm, s in (("AL", 1), ("AR", -1)):
    i = len(BONES); BONES += [(nm+"_Up", 2, (s*.84, 2.02, .08)), (nm+"_Low", i, (s*1.06, 1.38, .3)), (nm+"_Hand", i+1, (s*1.12, .52, .46))]; ARMS.append((nm, s, i))
for nm, s in (("LL", 1), ("LR", -1)):
    i = len(BONES); BONES += [(nm+"_Up", 1, (s*.33, .98, -.16)), (nm+"_Low", i, (s*.38, .58, -.1)), (nm+"_Foot", i+1, (s*.4, .22, -.12))]; LEGS.append((nm, s, i))
BI = {b[0]: i for i, b in enumerate(BONES)}

# ---------------- connected body (black fur): torso barrel with shoulder hump, neck, head, arms, legs
core = []
def body(s, col, *chain): core.append((s, col, [BI[c] for c in chain]))
def dense(secs):
    o = [secs[0]]
    for (a, w, h), (b, w2, h2) in zip(secs, secs[1:]): o += [(tuple((A(*a)+A(*b))/2), (w+w2)/2, (h+h2)/2), (b, w2, h2)]
    return o
# torso sections along +Y: (centre, half-width, half-DEPTH); widths from the front trace, depth + hump from the side trace
TORSO = [((0, .8, -.2), .5, .5), ((0, 1.1, -.16), .6, .58), ((0, 1.45, -.06), .64, .64), ((0, 1.8, 0), .72, .7), ((0, 2.08, -.06), .74, .68), ((0, 2.3, -.18), .52, .5)]   # side trace: ~1.45 deep, hump behind the head
def yloft(secs, c=.32):
    """Loft along +Y with HORIZONTAL sections (frame fixed): a back that curves forward/back does not tilt the sections."""
    V_, F_ = loft([((0, p[1], 0), w, h) for p, w, h in secs], c); V_ = V_.copy()
    for k, (p, w, h) in enumerate(secs): V_[k*8:k*8+8, 0] += p[0]; V_[k*8:k*8+8, 2] += p[2]
    return V_, F_
body(yloft(TORSO, .36), BLACK, "Hips", "Chest")
body(loft([((0, 2.08, .06), .4, .36), ((0, 2.32, .32), .36, .32)]), BLACK, "Chest", "Neck", "Head")
HEAD = [((0, 2.4, .12), .32, .32), ((0, 2.46, .38), .4, .37), ((0, 2.4, .6), .4, .34), ((0, 2.34, .74), .33, .28)]
body(loft(HEAD, .38), BLACK, "Head")
for nm, s, i in ARMS:          # shoulder -> elbow -> HUGE forearm -> wrist (traced forearm width 87 px = .78)
    body(loft([((s*.5, 2.08, .02), .3, .3), ((s*.82, 2.06, .06), .42, .4), ((s*.92, 1.78, .14), .36, .35), ((s*.98, 1.56, .22), .33, .32), ((s*1.05, 1.4, .28), .29, .29),
               ((s*1.11, 1.22, .32), .36, .37), ((s*1.16, 1.02, .36), .4, .41), ((s*1.15, .8, .41), .37, .37), ((s*1.12, .62, .44), .3, .3)], .29),   # deltoid ball, biceps, elbow, BARREL forearm (round c=.29)
         BLACK, "Chest", nm+"_Up", nm+"_Low", nm+"_Hand")
for nm, s, i in LEGS:          # short thick legs (traced leg width 65 px = .58)
    body(loft(dense([((s*.24, 1.04, -.18), .32, .32), ((s*.34, .8, -.15), .32, .34), ((s*.39, .52, -.1), .28, .28), ((s*.4, .26, -.12), .25, .25)]), .3),
         BLACK, "Hips", nm+"_Up", nm+"_Low", nm+"_Foot")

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
LEGB = [i for i, b in enumerate(BONES) if b[0].endswith(("_Up", "_Low", "_Hand", "_Foot"))]     # limbs (arms + legs)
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

def patch(base, nrm, dirs, ln, w, cols, bone=None, th=.05):
    """FLAT fur patch (the sheet's purple / white flames): shards lying ON the surface (normal nrm), fanning from one root,
    jagged tips; th small so it reads as a painted fur patch with a little relief, not a crystal."""
    b = A(*base); n_ = A(*nrm)/np.linalg.norm(nrm)
    for k, dv in enumerate(dirs):
        dv = A(*dv); dv = dv - n_*np.dot(dv, n_)*.85; dv /= np.linalg.norm(dv)
        leaf(b - n_*.03, b + dv*ln*(1 - .1*k), n_, w*(1 - .08*k), th, cols, bone)
def spikes(base, nrm, dirs, ln, w, cols=None, bone=None):
    """Spiky black fur on the silhouette (shoulders, back, head crown, elbows)."""
    b = A(*base); n_ = A(*nrm)/np.linalg.norm(nrm)
    for k, dv in enumerate(dirs):
        dv = A(*dv)/np.linalg.norm(dv); leaf(b - n_*.04, b + dv*ln*(1 - .1*(k % 2)), n_, w, w*.35, cols or FURK, bone)

# ---------------- face (light-grey mask, sheet HEAD CLOSE-UP): heavy brow, eye band, BIG muzzle, jaw, nose, frown, ears
add(loft([((0, 2.42, .66), .35, .16), ((0, 2.42, .79), .34, .15)], .4), LIGHT, "Head")                                  # eye band / cheeks
add(loft([((0, 2.22, .62), .35, .19), ((0, 2.2, .88), .34, .18), ((0, 2.17, .99), .27, .14)], .4), LIGHT, "Head")       # BIG muzzle
add(loft([((0, 2.32, .9), .2, .06), ((0, 2.31, 1.0), .17, .05)], .4), LIGHT2, "Head")                                   # nose pad
add(loft([((0, 2.05, .6), .29, .07), ((0, 2.03, .92), .25, .06)], .4), LIGHT2, "Jaw")                                   # lower jaw / chin
add(loft([((0, 2.11, .62), .2, .05), ((0, 2.1, .8), .16, .045)], .4), MOUTH, "Head")                                   # mouth inside (Roar)
for s in (1, -1):
    add(loft([((s*.02, 2.5, .82), .07, .05), ((s*.18, 2.56, .82), .1, .06), ((s*.37, 2.6, .7), .07, .05)], .4), LIGHT2, "Head")   # angry brow ridge
    add(loft([((s*.07, 2.32, .99), .045, .028), ((s*.09, 2.31, 1.02), .032, .02)], .4), "#16151b", "Head")                    # nostril
    add(loft([((s*.02, 2.1, .98), .07, .014), ((s*.2, 2.05, .92), .045, .014)], .4), "#16151b", "Head")                       # frown
    add(spike((s*.11, 2.09, .82), (s*.11, 2.0, .83), .026, .02), "#f4f3f7", "Head")                                           # fang (Roar)
    ein, eout = A(s*.07, 2.43), A(s*.26, 2.46); ec = (ein+eout)/2
    add(eye_plate(ec+(ein-ec)*1.32, ec+(eout-ec)*1.25, .075, .06, .76, .82, 0, ["#141319"]*3), "dummy", "Head")
    add(eye_plate(ein, eout, .055, .045, .78, .835, .01, ["#8b3cff", "#4d1a9c", "#e3c9ff"]), "dummy", "Head", flat)
    add(eye_plate(ec-A(s*.03, .005), ec+A(s*.03, .005), .03, .03, .81, .85, .005, ["#1d0838"]*3), "dummy", "Head", flat)
    hl = ec + A(s*.045, .022); add(spike((hl[0], hl[1], .82), (hl[0], hl[1], .86), .014, .014), "#ffffff", "Head", flat)
    add(loft([((s*.38, 2.44, .42), .06, .14), ((s*.5, 2.44, .42), .04, .12)], .4), LIGHT2, "Head")                           # ear
    add(loft([((s*.47, 2.44, .44), .03, .07), ((s*.52, 2.44, .44), .02, .06)], .4), GREY, "Head")                            # ear hollow
# head fur: spiky black crown + sideburns, PURPLE flame stripe from the brow up over the crown
for ang in (-70, -45, -22, 0, 22, 45, 70):
    a_ = math.radians(ang); b_ = (math.sin(a_)*.3, 2.62 + .06*math.cos(a_), .36)
    spikes(b_, (math.sin(a_), math.cos(a_), .2), [(math.sin(a_)*.9, math.cos(a_), -.35)], .3 - .001*abs(ang), .13, FURP if abs(ang) < 30 else None, bone="Head")
patch((0, 2.7, .5), (0, .7, .7), [(0, .6, -1), (.3, .5, -1), (-.3, .5, -1)], .42, .17, PURPLE, "Head", .06)
patch((0, 2.62, .66), (0, .5, 1), [(0, 1, .2), (.5, .9, .2), (-.5, .9, .2)], .34, .2, PURPLE, "Head", .06)
for s in (1, -1):
    spikes((s*.38, 2.36, .3), (s, 0, 0), [(s*1, -.3, -.3), (s*1, .2, -.4), (s*.8, -.6, -.2)], .3, .12, bone="Head")      # sideburns
spikes((0, 2.55, .14), (0, .4, -1), [(0, .5, -1), (.4, .4, -1), (-.4, .4, -1)], .32, .14, bone="Head")                 # back of head

# ---------------- chest plate: square grey pecs + six-pack, narrowing to the crotch (sheet FRONT)
add(loft([((0, .86, .32), .26, .06), ((0, 1.2, .46), .36, .07), ((0, 1.55, .6), .5, .08), ((0, 1.82, .67), .6, .08), ((0, 2.02, .62), .52, .07)], .4), LIGHT2)
for s in (1, -1):
    add(loft([((s*.28, 2.0, .68), .25, .08), ((s*.3, 1.68, .7), .28, .09), ((s*.25, 1.54, .64), .2, .06)], .4), LIGHT)    # pec
    for y, z in ((1.42, .62), (1.24, .54), (1.06, .46)):
        add(loft([((s*.1, y+.07, z), .09, .05), ((s*.1, y-.07, z-.02), .085, .05)], .4), LIGHT)                          # abs

# ---------------- fists (big, knuckles forward, fingers curled) and feet (toes)
for nm, s, i in ARMS:
    x = s*1.12; z = .5
    add(loft([((x, .03, z+.02), .33, .28), ((x, .3, z), .34, .3), ((x, .52, z-.03), .29, .26), ((x, .66, z-.05), .26, .24)], .36), LIGHT, nm+"_Hand")
    for k in range(4):
        fx = x - s*.22 + s*k*.147
        add(loft([((fx, .13, z+.2), .07, .12), ((fx, .12, z+.38), .066, .1)], .4), "#a9a8b3", nm+"_Hand")                     # curled fingers
    add(loft([((x - s*.3, .34, z+.06), .08, .09), ((x - s*.38, .22, z+.18), .065, .075)], .4), LIGHT2, nm+"_Hand")       # thumb
for nm, s, i in LEGS:
    x = s*.4; z = -.12
    add(loft([((x, .11, z-.26), .27, .11), ((x, .17, z+.06), .32, .18), ((x, .11, z+.42), .31, .11)], .4), LIGHT, nm+"_Foot")
    for k in range(4):
        add(loft([((x + s*(-.22 + k*.147), .08, z+.36), .07, .08), ((x + s*(-.22 + k*.147), .07, z+.54), .066, .07)], .4), LIGHT2, nm+"_Foot")   # toes

# ---------------- purple flames (big flat patches) + white flicks + spiky black fur on the outline
for nm, s, i in ARMS:
    patch((s*.82, 2.4, .08), (s*.35, 1, 0), [(s*1, -.4, 0), (s*.7, -.5, .7), (s*.7, -.5, -.7), (s*.4, .3, .1), (s*.5, -.6, .3)], .62, .28, PURPLE, nm+"_Up")   # shoulder (deltoid top)
    patch((s*1.05, 2.2, .3), (s*.6, .45, .66), [(s*.2, 1, .1), (s*.7, .5, .2), (s*-.2, 1, .2), (s*.9, -.2, .2)], .48, .24, PURPLE, nm+"_Up")   # shoulder front flame (FRONT view)
    patch((s*1.38, 1.1, .58), (s*.75, 0, .65), [(s*.3, -1, 0), (s*.3, -.8, .7), (s*.3, -.8, -.6), (s*.4, .6, .2), (s*.3, .4, .7)], .7, .32, PURPLE, nm+"_Low")     # forearm outer
    patch((s*1.12, .94, .8), (s*.2, 0, 1), [(s*.4, -1, 0), (s*-.2, -1, 0), (s*.8, -.5, 0)], .5, .24, FURW, nm+"_Low")                                     # white flick
    patch((s*1.52, .88, .42), (s, 0, .25), [(s*.1, -.5, 1), (s*.1, .3, 1), (s*.1, -1, .3)], .4, .2, FURW, nm+"_Low")                   # white flame, outer forearm (LEFT view)
    spikes((s*1.06, 1.42, -.02), (s*.3, 0, -1), [(s*.4, -.4, -1), (s*.1, -.7, -1)], .3, .13, bone=nm+"_Low")                                   # elbow fur
    spikes((s*.62, 2.38, -.12), (s*.3, 1, -.3), [(s*.3, 1, -.4), (s*.7, .7, -.5)], .32, .14, bone=nm+"_Up")                                   # shoulder spikes
for nm, s, i in LEGS:
    patch((s*.36, .68, .2), (s*.2, 0, 1), [(0, 1, .1), (s*1, .2, .1), (-s*1, .1, .1), (0, -1, .1)], .17, .15, PURPLE, nm+"_Low")   # knee spot (FRONT view)
    patch((s*.64, .82, -.12), (s, 0, .2), [(s*.2, -1, .3), (s*.2, -.8, -.5), (s*.3, .4, .2)], .36, .17, PURPLE, nm+"_Up")                       # thigh
    patch((s*.62, .56, -.28), (s*.6, 0, -.8), [(s*.3, -1, -.2)], .28, .13, FURW, nm+"_Low")
for s in (1, -1):
    patch((s*.42, 1.98, -.74), (0, .1, -1), [(s*.6, -.7, 0), (s*.1, -1, 0), (s*.8, .4, 0)], .42, .2, PURPLE)                                    # shoulder blade
    patch((s*.5, 1.22, -.66), (s*.3, 0, -1), [(s*.4, -1, 0), (s*.7, -.4, 0)], .32, .15, PURPLE)                                                # lower back
    patch((s*.5, 1.16, .22), (s*.7, 0, .7), [(s*.2, -1, .1), (s*.5, -.6, .2)], .28, .13, PURPLE)                                             # belly side
    spikes((s*.36, 2.28, -.5), (0, .6, -.8), [(s*.3, .8, -.6), (s*.6, .5, -.7)], .34, .15)                                                     # hump spikes
spikes((0, 2.3, -.56), (0, .6, -.8), [(0, .7, -.8), (.3, .6, -.8), (-.3, .6, -.8)], .38, .16)                                                  # hump ridge

# ---------------- style pipeline (KS: final scale, so the pet stands in the kaiju height range)
KS = float(os.environ.get("PET_SCALE", "1.0"))
def join(ms):
    r = P.join(ms); r["joints"] = np.vstack([m["joints"] for m in ms]); r["weights"] = np.vstack([m["weights"] for m in ms]); return r
body_m = join(studs); glow = join(flat); body_m["pos"] = body_m["pos"]*KS; glow["pos"] = glow["pos"]*KS
BONES = [(n_, p_, tuple(A(*x_)*KS)) for n_, p_, x_ in BONES]
body_m = P.facet_shade(body_m, .03, seed=7); H = 2.9          
body_m = P.stud_uv(body_m, .03*H); body_m = P.soften_facets(body_m, .2); body_m = P.bake_light(body_m, sky=.22, ground=.14)
glow = P.soften_facets(glow, .2)
static = os.path.join(out, "_s.glb"); final = os.path.join(out, "gorilla_%s.glb" % VER)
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
def bump(t, c, w): return math.exp(-((t-c)/w)**2)
def idle(t):
    t = t % 1; d = {("Hips", "t"): .01+.01*S(t, 2), ("Chest", "r"): (2*S(t), 0, 0), ("Neck", "r"): (2*S(t, 1, -.6), 0, 0),
                    ("Head", "r"): (1.5*S(t, 1, -1.1), 8*S(t), 0), ("Jaw", "r"): (1+1*S(t, 2, -.8), 0, 0)}
    for nm, s, _ in ARMS: d[(nm+"_Up", "r")] = (-2*S(t, 1, -.4), 0, s*1.5*S(t, 1, -.4)); d[(nm+"_Hand", "r")] = (2*S(t, 1, -.4), 0, -s*1.5*S(t, 1, -.4))
    return d
def move(t):
    """Knuckle walk: diagonal pairs (left arm + right leg), fists roll over the knuckles, head trails the body bob."""
    t = t % 1; d = {("Hips", "t"): .075+.025*math.cos(4*math.pi*t), ("Chest", "r"): (3*S(t, 2), 4*S(t), 2*S(t)), ("Head", "r"): (-3*S(t, 2, -.8), -4*S(t, 1, -.5), 0)}
    for nm, ph in (("AL", 0), ("LR", 0), ("AR", .5), ("LL", .5)):
        a = 2*math.pi*(t+ph); end = "_Hand" if nm[0] == "A" else "_Foot"; sw = 22 if nm[0] == "A" else 18
        d[(nm+"_Up", "r")] = (-sw*math.sin(a), 0, 0); d[(nm+"_Low", "r")] = (24*max(0, math.cos(a)), 0, 0)
        d[(nm+end, "r")] = (sw*math.sin(a)-24*max(0, math.cos(a))-8*max(0, math.cos(a))**2, 0, 0)
    return d
def roar(t):
    """Fists-up roar (sheet pose 3): crouch, raise both arms out and up with bent elbows, head back, jaw wide, settle."""
    wind = bump(t, .2, .09); up = bump(t, .52, .17); settle = bump(t, .86, .06)
    d = {("Hips", "t"): .07*wind + .03*up, ("Chest", "r"): (6*wind-10*up+3*settle, 0, 0), ("Neck", "r"): (4*wind-8*up+3*settle, 0, 0),
         ("Head", "r"): (6*wind-14*up+5*settle, 0, 3*math.sin(t*70)*up), ("Jaw", "r"): (30*up + 5*bump(t, .9, .05), 0, 0)}
    for nm, s, _ in ARMS:
        d[(nm+"_Up", "r")] = (-25*up, 0, s*(95*up - 6*wind)); d[(nm+"_Low", "r")] = (0, 0, s*70*up); d[(nm+"_Hand", "r")] = (0, 0, -s*20*up)
    return d
def grow(t):
    keys = [(0, 1), (.2, .86), (.55, 1.25), (.78, .96), (1, 1)]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if a <= t <= b: s = x+(y-x)*(1-math.cos(math.pi*(t-a)/(b-a)))/2
    return {("Root", "s"): s, ("Head", "r"): (-10*bump(t, .55, .12), 0, 0), ("Jaw", "r"): (20*bump(t, .58, .12), 0, 0)}
clips = {"Idle": clip(96, idle), "Move": clip(30, move), "Roar": clip(60, roar), "Grow": clip(36, grow)}
for n_ in ("Roar", "Grow"):
    for _, _, vals in clips[n_]["tracks"]: vals[-1] = vals[0]
rigkit.add_rig(static, final, BONES, clips); os.remove(static)
quick_render.render(glbio.read_meshes(final), 420).save(os.path.join(out, "gorilla_%s_sheet.png" % VER))
r = validate_glb.check(final, BUDGET, list(clips)); print(r["ok"], r["tris"], r["bones"], r["problems"], r["bounds"])
