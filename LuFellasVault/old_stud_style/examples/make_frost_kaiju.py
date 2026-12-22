#!/usr/bin/env python3
"""Frostbite Kaiju: chunky-loft body unioned into ONE surface (needs manifold3d) + plates/crystals -> stud style -> rig.
python examples/make_frost_kaiju.py out_dir"""
import sys, os, math, json, numpy as np, manifold3d as mf
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, os.path.join(ROOT, "studio_tools"))
import polish as P, glbio, rigkit, validate_glb, quick_render
out = sys.argv[1] if len(sys.argv) > 1 else "frost_out"; os.makedirs(out, exist_ok=True); BUDGET = 5000
A = lambda *v: np.array(v, float)
HIDE, HIDE2, ARM, ICE, WHITE, CYAN = "#283460", "#3a4d85", "#3f8fd0", "#9fdcf5", "#eef8ff", "#35f4ff"

def solid(V, F):
    V = np.asarray(V, float); F = np.asarray(F, int)
    T = V[F]; vol = np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2])).sum()
    if vol < 0: F = F[:, [0, 2, 1]]
    return V, F

def loft(secs, c=0.32):
    """secs: [(centre, half_w, half_h)] -> chamfered-block tube (8-sided, flat ends)."""
    C = np.array([s[0] for s in secs], float); T = np.gradient(C, axis=0); V = []; F = []; n = len(secs)
    for (p, w, h), t in zip(secs, T):
        t = t / np.linalg.norm(t); u = A(1, 0, 0) - t * t[0]; u /= np.linalg.norm(u); v = np.cross(t, u)
        for x, y in ((1, 1-c), (1-c, 1), (c-1, 1), (-1, 1-c), (-1, c-1), (c-1, -1), (1-c, -1), (1, c-1)):
            V.append(np.asarray(p, float) + u*x*w + v*y*h)
    for i in range(n-1):
        for j in range(8):
            a, b = i*8+j, i*8+(j+1) % 8; F += [[a, b, b+8], [a, b+8, a+8]]
    for k in range(1, 7): F += [[0, k+1, k], [(n-1)*8, (n-1)*8+k, (n-1)*8+k+1]]
    return solid(V, F)

def spike(base, tip, w, th=None):
    """Faceted crystal: diamond cross-section, belly at 35% of length."""
    b, t = A(*base), A(*tip); d = t-b; u = np.cross(d, A(0, 1, 0) if abs(d[1]) < .9*np.linalg.norm(d) else A(1, 0, 0))
    u /= np.linalg.norm(u); v = np.cross(d, u); v /= np.linalg.norm(v); th = th or w*.55; m = b + d*.35
    V = [b, m+u*w, m+v*th, m-u*w, m-v*th, t]
    return solid(V, [[0, 2, 1], [0, 3, 2], [0, 4, 3], [0, 1, 4], [5, 1, 2], [5, 2, 3], [5, 3, 4], [5, 4, 1]])

def M(s): return mf.Manifold(mf.Mesh(np.asarray(s[0], np.float32), np.asarray(s[1], np.uint32)))

# ---------------- skeleton (same names as christmas_kaiju + clips)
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

# ---------------- connected body: (solid, colour, bone chain)
core = []
def body(s, col, *chain): core.append((s, col, [BI[c] for c in chain]))
body(loft([((0, .93, -1.0), .26, .24), ((0, .98, -.68), .5, .42), ((0, 1.04, -.22), .44, .38), ((0, 1.2, .2), .66, .54), ((0, 1.24, .52), .54, .46)]), HIDE, "Hips", "Chest")
body(loft([((0, 1.3, .28), .4, .34), ((0, 1.62, .45), .34, .31), ((0, 1.86, .6), .32, .3)]), HIDE, "Chest", "Neck", "Head")
body(loft([((0, 1.93, .36), .34, .26), ((0, 2.0, .6), .5, .34), ((0, 1.99, .88), .48, .31), ((0, 1.97, 1.04), .41, .25)]), HIDE, "Head")
body(loft([((0, 1.83, .88), .31, .17), ((0, 1.8, 1.2), .26, .135), ((0, 1.79, 1.43), .2, .11)]), HIDE2, "Head")      # muzzle
def dense(secs):
    o = [secs[0]]
    for (a, w, h), (b, w2, h2) in zip(secs, secs[1:]): o += [(tuple((A(*a)+A(*b))/2), (w+w2)/2, (h+h2)/2), (b, w2, h2)]
    return o
for nm, sx, z, i in LEGS:
    x = .66*sx; front = nm[0] == "F"; r = 1.0 if front else .93
    body(loft(dense([((x*.62, 1.18 if front else 1.05, z-.02), .2*r, .24*r), ((x*.95, .94, z), .27*r, .31*r), ((x, .62, z+(0 if front else -.08)), .2*r, .22*r),
               ((x, .4, z+.05), .27*r, .28*r), ((x, .2, z+.1), .23*r, .24*r)])), HIDE, nm+"_Up", nm+"_Low", nm+"_Paw")
    body(loft([((x, .02, z+.12), .31*r, .29), ((x, .2, z+.14), .31*r, .29), ((x, .3, z+.1), .22*r, .2)]), HIDE2, nm+"_Paw")
body(loft(dense([((0, .98, -.85), .27, .25), ((0, .58, -1.3), .22, .2), ((0, .6, -1.8), .17, .16), ((0, 1.08, -2.05), .13, .12), ((0, 1.45, -1.98), .09, .09)])),
     HIDE, "Tail1", "Tail2", "Tail3", "Tail4")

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
def chain_w(p, ch):
    if len(ch) == 1: return {ch[0]: 1.0}
    if ch[0] in LEGCH:
        up, lo, paw, par = LEGCH[ch[0]]; y = p[1]
        wb = cl((y-.8)/.35); wl = cl((.6-y)/.22+.5); wp = cl((.27-y)/.14+.5)
        return {par: wb, up: (1-wb)*(1-wl), lo: (1-wb)*wl*(1-wp), paw: (1-wb)*wl*wp}
    d = np.array([np.linalg.norm(p - A(*BONES[j][2])) for j in ch]); a, b = np.argsort(d)[:2]
    wa, wb = 1/(d[a]**4+1e-6), 1/(d[b]**4+1e-6); return {ch[a]: wa/(wa+wb), ch[b]: wb/(wa+wb)}

# ONE weight set per welded position, so touching surfaces can never pull apart
_, first, weld = np.unique(np.round(V, 4), axis=0, return_index=True, return_inverse=True); weld = weld.reshape(-1)
WV = V[first]; N = len(WV); W = np.zeros((N, len(BONES))); cnt = np.zeros(N)
for oid, (col, ch) in ids.items():
    for v in np.unique(weld[F[src == oid]]):
        for j, w in chain_w(WV[v], ch).items(): W[v, j] += w
        cnt[v] += 1
W /= cnt[:, None]
E0 = weld[F][:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2); E0 = np.vstack([E0, E0[:, ::-1]])
for _ in range(4):                                      # smooth weights along edges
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

whole = U; flat = []
def add(s, col, bone=None, dst=None):
    """bone=None: the piece moves rigidly with the body surface it is rooted on."""
    global whole
    x = M(s); assert (x ^ whole).volume() > 1e-7, "floating piece at %s" % s[0].mean(0).round(2)
    whole = whole + x
    if bone: w = [(BI[bone], 1.0)]
    else:
        d = np.linalg.norm(s[0][:, None] - WV[None], axis=2); w = top4(W[d.min(0).argsort()[:6]].mean(0))
    (studs if dst is None else dst).append(finish(s[0], s[1], col, lambda i: w))

DEEP, MID, TIP = "#1f56b8", "#62bdf0", "#f2fdff"
def crystal(base, tip, r, bone=None):
    b, t = A(*base), A(*tip); d = t-b; u = np.cross(d, A(0, 1, 0) if abs(d[1]) < .9*np.linalg.norm(d) else A(1, 0, 0))
    u /= np.linalg.norm(u); v = np.cross(d, u); v /= np.linalg.norm(v); Vc = []
    for at, rr in ((0, .7), (.58, 1.0)):
        Vc += [b+d*at+(u*math.cos(k*math.pi/3)+v*math.sin(k*math.pi/3))*r*rr for k in range(6)]
    Vc.append(t); Fc = [[0, k+1, k] for k in range(1, 5)]
    for k in range(6):
        n = (k+1) % 6; Fc += [[k, n, n+6], [k, n+6, k+6], [k+6, n+6, 12]]
    add(solid(Vc, Fc), [DEEP]*6+[MID]*6+[TIP], bone)
def cluster(base, tip, r, side, bone=None):
    b, t = A(*base), A(*tip); d = t-b; L = np.linalg.norm(d); o = A(*side)
    crystal(b, t, r, bone)
    for k, z in ((1, .1), (-.55, -.17)):
        crystal(b+o*r*.5*k+A(0, 0, z), b+d*.55+o*L*.28*k+A(0, 0, z*1.6), r*.62, bone)

# jaw, mouth
add(loft([((0, 1.62, .62), .3, .11), ((0, 1.55, .96), .27, .09), ((0, 1.53, 1.36), .18, .075)]), HIDE2, "Jaw")
add(loft([((0, 1.49, .72), .2, .055), ((0, 1.46, 1.33), .13, .045)]), ARM, "Jaw")
# face
add(loft([((0, 2.02, 1.02), .085, .045), ((0, 1.91, 1.38), .12, .045)]), ARM, "Head")                              # nose bridge
for s in (1, -1):
    for x, z, ln, r in ((.155, 1.37, .2, .055), (.07, 1.41, .09, .035), (.21, 1.17, .11, .042), (.24, .99, .09, .038)):
        add(spike((s*x, 1.73, z), (s*(x+.012), 1.69-ln, z+.01), r), WHITE, "Head")
    for x, z in ((.1, 1.34), (.19, 1.08)):
        add(spike((s*x, 1.57, z), (s*x, 1.71, z+.01), .042), WHITE, "Jaw")
    add(loft([((s*.085, 1.885, 1.415), .042, .018), ((s*.1, 1.885, 1.455), .03, .014)]), "#070b1a", "Head")        # nostril
    add(loft([((s*.075, 2.055, 1.035), .02, .068), ((s*.41, 2.15, 1.025), .02, .115)], .5), "#060918", "Head")   # socket
    add(loft([((s*.11, 2.05, 1.06), .02, .042), ((s*.24, 2.09, 1.075), .02, .082), ((s*.375, 2.15, 1.045), .02, .068)], .5), CYAN, "Head", flat)
    add(loft([((s*.03, 2.15, 1.09), .075, .048), ((s*.22, 2.235, 1.1), .1, .06), ((s*.49, 2.34, .94), .07, .048)]), ARM, "Head")   # brow
    horn = [(s*.34, 2.18, .62), (s*.66, 2.36, .48), (s*.95, 2.46, .3), (s*1.12, 2.66, .22), (s*1.14, 2.92, .3)]
    for k in range(4):
        r = [.18, .15, .115, .072, .012]
        add(loft([(horn[k], r[k], r[k]), (horn[k+1], r[k+1], r[k+1])], .4), WHITE if k > 1 else ICE, "Head")
    for ang, ln, r, y in ((34, .86, .12, 2.02), (4, .92, .13, 1.85), (-27, .76, .115, 1.68), (-56, .56, .095, 1.54)):  # crystal mane
        a = math.radians(ang); b = A(s*.28, y, .46)
        crystal(b, b + A(s*math.cos(a), math.sin(a), -.55)*ln, r, "Head")
for nm, sx, z, i in LEGS:
    x = .66*sx; front = nm[0] == "F"; top = 1.06 if front else .98
    add(loft([((x*.9, top+.13, z), .2, .2), ((x*1.15, top-.02, z), .22, .29), ((x*1.18, top-.24, z), .12, .2)], .4), ARM)
    o = 0 if front else -.07
    add(loft([((x, .66, z+.21+o), .05, .025), ((x, .48, z+.31+o*.5), .13, .045), ((x, .28, z+.34), .08, .03)], .5), ARM)     # fitted shin blade
    if front: cluster((x*1.18, top, z), (x*1.62, top+.55, z-.3), .13, (0, .35, -1))
    else: crystal((x*1.18, top, z), (x*1.52, top+.34, z-.34), .1)
    for dx in (-.19, 0, .19):
        add(loft([((x+dx, .1, z+.34), .085, .1), ((x+dx, .08, z+.5), .075, .08), ((x+dx, .02, z+.62), .025, .025)], .4), WHITE, nm+"_Paw")
for p, h, r in (((0, 2.22, .6), .46, .1), ((0, 1.9, .2), .62, .13), ((0, 1.62, -.04), .9, .17),
                ((0, 1.34, -.34), .74, .155), ((0, 1.3, -.7), .58, .13), ((0, 1.1, -1.0), .4, .1)):
    crystal((0, p[1]-.18, p[2]+.05), (0, p[1]+h*.9, p[2]-h*.55), r)
    for sd in (1, -1): crystal((sd*.12, p[1]-.2, p[2]-.08), (sd*(.14+h*.34), p[1]+h*.34, p[2]-h*.5), r*.62)
for p in ((0, .72, -1.3), (0, .72, -1.78), (0, 1.12, -2.08)):
    crystal((0, p[1]-.1, p[2]), (0, p[1]+.3, p[2]-.16), .065)
tip = A(0, 1.47, -1.97)                                                                                           # crystal mace
for d, r in (((0, .85, .06), .17), ((0, .32, -.56), .13), ((.52, .42, -.05), .12), ((-.52, .42, -.05), .12), ((0, .36, .5), .11),
             ((.3, .6, -.36), .095), ((-.3, .6, -.36), .095)):
    crystal(tip - A(0, .12, 0), tip + A(*d), r, "Tail4")
for y, z, w in ((1.45, .72, .17), (1.3, .86, .2), (1.02, .7, .17), (.8, .36, .15)):                                # chest plates
    add(loft([((0, y+.14, z-.13), w, .06), ((0, y, z), w*1.15, .075), ((0, y-.13, z-.08), w*.6, .05)], .45), ARM)
add(spike((0, .86, .8), (0, 1.34, .92), .18, .11), CYAN, "Chest", flat)                                            # frost core

# ---------------- style pipeline
def join(ms):
    r = P.join(ms); r["joints"] = np.vstack([m["joints"] for m in ms]); r["weights"] = np.vstack([m["weights"] for m in ms]); return r
body_m = join(studs); body_m = P.facet_shade(body_m, .06, seed=3); H = 2.9
body_m = P.stud_uv(body_m, .03*H); body_m = P.soften_facets(body_m, .2); body_m = P.bake_light(body_m, sky=.22, ground=.14)
glow = P.soften_facets(join(flat), .2)
static = os.path.join(out, "_s.glb"); final = os.path.join(out, "frost_kaiju.glb")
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
def tail(t, a, k=1): return {("Tail%d" % i, "r"): (0, a*S(t, k, -.7*i), 0) for i in range(1, 5)}
def idle(t):
    t = t % 1; d = {("Chest", "r"): (1.5*S(t), 0, 0), ("Neck", "r"): (2*S(t, 1, -.6), 0, 0), ("Head", "r"): (0, 5*S(t), 0), ("Jaw", "r"): (3+3*S(t, 2), 0, 0)}
    d.update(tail(t, 7)); return d
def move(t):
    t = t % 1; d = {("Hips", "t"): .03*math.cos(4*math.pi*t), ("Chest", "r"): (2*S(t, 2), 0, 3*S(t)), ("Head", "r"): (-2*S(t, 2), 0, -3*S(t))}
    for nm, ph in (("FL", 0), ("BR", 0), ("FR", .5), ("BL", .5)):
        a = 2*math.pi*(t+ph); d[(nm+"_Up", "r")] = (-20*math.sin(a), 0, 0); d[(nm+"_Low", "r")] = (24*max(0, math.cos(a)), 0, 0); d[(nm+"_Paw", "r")] = (-6*max(0, math.cos(a)), 0, 0)
    d.update(tail(t, 10)); return d
def bump(t, c, w): return math.exp(-((t-c)/w)**2)
def roar(t):
    env = math.sin(math.pi*t)**2; open_ = bump(t, .55, .2)*env**.2; wind = bump(t, .22, .1)*env**.2
    d = {("Neck", "r"): (8*wind-14*open_, 0, 0), ("Head", "r"): (8*wind-16*open_, 0, 2.5*math.sin(t*90)*open_), ("Jaw", "r"): (32*open_, 0, 0), ("Chest", "r"): (3*wind-4*open_, 0, 0)}
    d.update({k: (v[0], v[1]*env, v[2]) for k, v in tail(t, 14, 2).items()}); return d
def grow(t):
    keys = [(0, 1), (.2, .86), (.55, 1.25), (.78, .96), (1, 1)]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if a <= t <= b: s = x+(y-x)*(1-math.cos(math.pi*(t-a)/(b-a)))/2
    return {("Root", "s"): s, ("Head", "r"): (-10*bump(t, .55, .12), 0, 0), ("Jaw", "r"): (20*bump(t, .58, .12), 0, 0)}
clips = {"Idle": clip(96, idle), "Move": clip(30, move), "Roar": clip(60, roar), "Grow": clip(36, grow)}
# endpoints of one-shots are forced to rest so the loop check passes
for n_ in ("Roar", "Grow"):
    for _, _, vals in clips[n_]["tracks"]: vals[-1] = vals[0]
rigkit.add_rig(static, final, BONES, clips); os.remove(static)
quick_render.render(glbio.read_meshes(final), 420).save(os.path.join(out, "frost_sheet.png"))
r = validate_glb.check(final, BUDGET, list(clips)); print(r["ok"], r["tris"], r["bones"], r["problems"], r["bounds"])
