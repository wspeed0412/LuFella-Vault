#!/usr/bin/env python3
"""Stud-style deer: model -> style pipeline -> position+part weights -> rig -> Idle/Move/Grow. python make_deer.py out_dir [budget]"""
import sys, os, json, math, numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, os.path.join(ROOT, "studio_tools"))
import polish as P, glbio, rigkit, quick_render, validate_glb

out = sys.argv[1] if len(sys.argv) > 1 else "deer_out"; BUDGET = int(sys.argv[2]) if len(sys.argv) > 2 else 5000
os.makedirs(out, exist_ok=True); prof = json.load(open(os.path.join(ROOT, "style", "style_profile.json"))); H = 2.45
BODY, NECK, HEAD, EARL, EARR, ANT, TAIL, FL, FR, BL, BR = range(11)

# ---------------- model (+Z forward, +Y up, +X = the deer's left)
body = P.tag(P.uv_sphere((0.4, 0.38, 0.66), (0, 1.1, 0), 16, 24), BODY)
neck = P.tag(P.tube([(0, 1.22, .42), (0, 1.5, .58), (0, 1.74, .7)], [.21, .17, .14], 8), NECK)
head = P.tag(P.uv_sphere((.21, .2, .27), (0, 1.82, .82), 14, 20), HEAD)
snout = P.tag(P.uv_sphere((.1, .09, .13), (0, 1.74, 1.08), 8, 12), HEAD)
ears = []
for s, pid in ((1, EARL), (-1, EARR)):
    e = P.xform(P.uv_sphere((.045, .14, .03), (0, 0, 0), 8, 10), P.rot("z", -s * 55) @ P.rot("x", -15), (s * .2, 1.95, .66)); ears.append(P.tag(e, pid))
ant = []
for s in (1, -1):
    beam = [(.08, 1.97, .72), (.12, 2.1, .66), (.17, 2.25, .6), (.19, 2.4, .53)]
    t1 = [(.12, 2.1, .66), (.15, 2.22, .78), (.15, 2.32, .85)]; t2 = [(.17, 2.25, .6), (.26, 2.36, .62), (.31, 2.48, .6)]
    for pts, r in ((beam, [.045, .034, .027, .012]), (t1, [.03, .022, .01]), (t2, [.026, .02, .01])):
        ant.append(P.tag(P.tube([(s * x, y, z) for x, y, z in pts], r, 6), ANT))
tail = P.tag(P.tube([(0, 1.3, -.6), (0, 1.42, -.74), (0, 1.52, -.84)], [.1, .08, .03], 6), TAIL)
legs = []
for pid, x, z, back in ((FL, .22, .4, 0), (FR, -.22, .4, 0), (BL, .22, -.4, 1), (BR, -.22, -.4, 1)):
    pts = [(x, 1.0, z), (x, .68, z - .1 * back), (x, .36, z - .05 * back), (x, .12, z - .06 * back), (x, .0, z - .05 * back)] if back else \
          [(x, 1.0, z), (x, .64, z + .02), (x, .32, z), (x, .12, z + .01), (x, .0, z + .03)]
    legs.append(P.tag(P.tube(pts, [.15 if back else .13, .1, .066, .06, .078], 7), pid))
m = P.join([body, neck, head, snout] + ears + ant + [tail] + legs)

# ---------------- style pipeline (order matters)
m = P.paint(m, "#b98354")
C = lambda: P.face_centers(m)
inbody = lambda c: (((c[:, 0] / .46) ** 2 + ((c[:, 1] - 1.1) / .5) ** 2 + (c[:, 2] / .72) ** 2) < 1).astype(float)
m = P.blend(m, "#5e3b22", P.jag(P.ramp(m, 1, .72, .38), .25, 9, 1))                               # darker lower legs
m = P.blend(m, "#f3e6cf", P.jag(P.ramp(m, 1, 1.02, .78) * inbody(C()), .2, 9, 2))                  # cream belly, ragged
m = P.blend(m, "#f3e6cf", P.jag(P.sphere_weight(m, (0, 1.5, .62), .24, .5) * (C()[:, 2] > .5), .2, 9, 3))   # throat
m = P.blend(m, "#f3e6cf", P.jag(P.sphere_weight(m, (0, 1.74, 1.1), .14), .2, 9, 4))                 # muzzle
m = P.blend(m, "#2c1c12", P.jag(P.sphere_weight(m, (0, 1.76, 1.2), .06), .1, 9, 5))                  # nose
m = P.blend(m, "#2c1c12", P.jag(P.ramp(m, 1, .1, .02), .15, 9, 6))                                   # hooves
m = P.blend(m, "#f8f3ea", P.jag(P.sphere_weight(m, (0, 1.45, -.78), .17), .2, 9, 7))                  # tail
m = P.blend(m, "#e6d2a2", (m["part"][m["idx"][:, 0]] == ANT).astype(float))                          # antlers
rs = np.random.default_rng(8); top = np.where((C()[:, 1] > 1.3) & (np.abs(C()[:, 0]) < .3) & (np.abs(C()[:, 2]) < .55) & (m["part"][m["idx"][:, 0]] == BODY))[0]
spot = np.zeros(len(m["idx"]))
for i in rs.choice(top, 16, replace=False): spot = np.maximum(spot, P.sphere_weight(m, C()[i], .06, .25))
m = P.blend(m, "#f6ead4", P.jag(spot, .1, 12, 9))                                                    # fawn spots
m = P.facet_shade(m, prof["facet_jitter_default"], seed=3)
chest = lambda c: ((c[:, 2] > .45) & (c[:, 1] < 1.66) & (c[:, 1] > 1.2)).astype(float)
cheek = lambda c: ((np.abs(c[:, 0]) > .13) & (c[:, 1] > 1.7) & (c[:, 1] < 1.9) & (c[:, 2] < .85) & (c[:, 2] > .6)).astype(float)
m = P.shards(m, 150, .13, .045, chest, (0, -1, .25), seed=4, budget=BUDGET - 330)
m = P.shards(m, 36, .1, .035, cheek, (0, -.4, -1), seed=5, budget=BUDGET - 330)
m = P.shards(m, 30, .09, .035, lambda c: (c[:, 2] < -.7).astype(float), (0, .3, -1), seed=6, budget=BUDGET - 330)
m = P.stud_uv(m, prof["stud_spacing"] * H); m = P.soften_facets(m, prof["soften_k"]); m = P.bake_light(m)
eyes = P.join([P.eye(.07, "#d98a12", "round", 10, center=(s * .165, 1.865, .975), forward=(s * .7, .05, .7)) for s in (1, -1)]); eyes = P.tag(eyes, HEAD)

# ---------------- bones + position/part weights
BONES = [("Root", -1, (0, 0, 0)), ("Body", 0, (0, 1.1, 0)), ("Neck", 1, (0, 1.3, .45)), ("Head", 2, (0, 1.7, .72)),
         ("Ear_L", 3, (.2, 1.9, .64)), ("Ear_R", 3, (-.2, 1.9, .64)), ("Tail", 1, (0, 1.3, -.6)),
         ("FL_Up", 1, (.22, 1.0, .4)), ("FL_Low", 7, (.22, .6, .41)), ("FR_Up", 1, (-.22, 1.0, .4)), ("FR_Low", 9, (-.22, .6, .41)),
         ("BL_Up", 1, (.22, 1.0, -.4)), ("BL_Low", 11, (.22, .6, -.48)), ("BR_Up", 1, (-.22, 1.0, -.4)), ("BR_Low", 13, (-.22, .6, -.48))]
LEG = {FL: (7, 8), FR: (9, 10), BL: (11, 12), BR: (13, 14)}
cl = lambda v: min(max(v, 0.0), 1.0)
def vw(p, part):
    x, y, z = p
    if part == BODY: return [(1, 1)]
    if part == NECK: t = cl((y - 1.28) / .3); s = cl((y - 1.62) / .15); return [(1, 1 - t), (2, t * (1 - s)), (3, t * s)]
    if part in (HEAD, ANT): return [(3, 1)]
    if part in (EARL, EARR): s = cl((y - 1.85) / .08); return [(3, 1 - s), (4 if part == EARL else 5, s)]
    if part == TAIL: s = cl((-z - .6) / .12); return [(1, 1 - s), (6, s)]
    u, l = LEG[part]; wl = cl((.6 - y) / .16 + .5); wb = cl((y - .88) / .12)
    return [(1, wb), (u, (1 - wb) * (1 - wl)), (l, (1 - wb) * wl)]
def skin(mm):
    N = len(mm["pos"]); J = np.zeros((N, 4), int); W = np.zeros((N, 4))
    for i in range(N):
        v = [(j, w) for j, w in vw(mm["pos"][i], mm["part"][i]) if w > 1e-4]
        for k, (j, w) in enumerate(v): J[i, k] = j; W[i, k] = w
        W[i] /= W[i].sum()
    mm = dict(mm); mm["joints"], mm["weights"] = J, W; return mm
m, eyes = skin(m), skin(eyes)
r = glbio.write_glb(os.path.join(out, "_static.glb"), [(m, "studs"), (eyes, "eye")], os.path.join(ROOT, "textures", "studs.png"))

# ---------------- animation (30 fps, world-aligned axes, identity rest)
def q(axis, deg):
    a = math.radians(deg) / 2; v = [0, 0, 0, math.cos(a)]; v["xyz".index(axis)] = math.sin(a); return v
def qq(rx=0, ry=0, rz=0):
    def mul(a, b): return [a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1], a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0], a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3], a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]]
    return mul(mul(q("z", rz), q("y", ry)), q("x", rx))
def clip(n, fn):
    """fn(i, th) -> dict{bone: ('r',rx,ry,rz) | ('t',dy) | ('s',k)}; th loops 0..2pi, last frame == first."""
    tr = {}
    for i in range(n + 1):
        th = 2 * math.pi * (i % n) / n if n else 0
        for b, v in fn(i, th).items():
            tr.setdefault((b, v[0]), []).append(v[1:])
    out = []
    for (b, k), vals in tr.items():
        if k == "r": out.append((b, "rotation", [qq(*v) for v in vals]))
        elif k == "t": out.append((b, "translation", [np.array(BONES[b][2]) - np.array(BONES[BONES[b][1]][2]) + [0, v[0], 0] for v in vals]))
        else: out.append((b, "scale", [[v[0]] * 3 for v in vals]))
    return out
sn = lambda th, k=1, ph=0: math.sin(k * th + ph)
def idle(i, th):
    f = lambda ph: max(0, sn(th, 1, ph)) ** 8
    return {1: ("t", .012 * sn(th)), 2: ("r", 3 * sn(th, 1, -.5), 0, 0), 3: ("r", 3 * sn(th, 2), 8 * sn(th), 0),
            4: ("r", 0, 0, 16 * f(0)), 5: ("r", 0, 0, -16 * f(2.2)), 6: ("r", 4 * sn(th, 2), 14 * sn(th, 3), 0)}
def move(i, th):
    d = {1: ("t", .025 * math.cos(2 * th)), 2: ("r", 4 * sn(th, 2, 1), 0, 0), 3: ("r", 5 * sn(th, 2, 1.6), 0, 0), 6: ("r", 0, 12 * sn(th, 2), 0)}
    for u, l, ph, back in ((7, 8, 0, 0), (9, 10, math.pi, 0), (11, 12, math.pi, 1), (13, 14, 0, 1)):
        a = th + ph; d[u] = ("r", -(26 if not back else 22) * sn(a), 0, 0); d[l] = ("r", (42 if not back else 30) * max(0, math.cos(a)) ** 1.5, 0, 0)
    return d
GK = [(0, 1), (.25, .88), (.6, 1.26), (.85, .97), (1.2, 1)]
def kf(t):
    for (t0, a), (t1, b) in zip(GK, GK[1:]):
        if t0 <= t <= t1: u = (t - t0) / (t1 - t0); return a + (b - a) * (1 - math.cos(math.pi * u)) / 2
def grow(i, th):
    t = i / 30; s = kf(t); return {0: ("s", s), 1: ("t", -.05 * math.exp(-((t - .25) / .12) ** 2) * math.sin(math.pi * t / 1.2)), 3: ("r", -8 * math.exp(-((t - .6) / .15) ** 2), 0, 0)}
def grow_clip():
    n = 36; tr = {}
    for i in range(n + 1):
        for b, v in grow(i, 0).items(): tr.setdefault((b, v[0]), []).append(v[1:])
    o = []
    for (b, k), vals in tr.items():
        if k == "r": o.append((b, "rotation", [qq(*v) for v in vals]))
        elif k == "t": o.append((b, "translation", [np.array(BONES[b][2]) - np.array(BONES[BONES[b][1]][2]) + [0, v[0], 0] for v in vals]))
        else: o.append((b, "scale", [[v[0]] * 3 for v in vals]))
    return o
clips = {"Idle": dict(fps=30, n=97, tracks=clip(96, idle)), "Move": dict(fps=30, n=25, tracks=clip(24, move)), "Grow": dict(fps=30, n=37, tracks=grow_clip())}
final = os.path.join(out, "deer.glb"); print(rigkit.add_rig(os.path.join(out, "_static.glb"), final, BONES, clips)); os.remove(os.path.join(out, "_static.glb"))
quick_render.render(glbio.read_meshes(final), 280).save(os.path.join(out, "deer_sheet.png"))
print(P.style_check(m, BUDGET, prof)); v = validate_glb.check(final, BUDGET, ["Idle", "Move", "Grow"]); print(v["ok"], v["tris"], v["bones"], v["clips"], v["problems"])
