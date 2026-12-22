#!/usr/bin/env python3
"""Low-poly stud-style animal parts kit (horns, ears, tails, snouts, feet, wings, fins).
Needs numpy + Pillow. Texture: textures/studs_texture_new.png (16x16 studs) if present, else studs_texture.png (4x4). Usage: python animal_parts_kit.py [outdir]
Every part: +Y = growth direction, +Z = forward, origin = attach point. Rigid parts -> one bone (Head etc.).
Studs: one texture cell = STUD world units (0.245); UVs wrap around each part so studs close at seams."""
import numpy as np, json, struct, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.abspath(__file__))
def _find(*names):
    for d in (os.path.join(HERE, "..", "textures"), os.path.join(HERE, "textures"), HERE):
        for n in names:
            if os.path.exists(os.path.join(d, n)): return os.path.join(d, n)
_NEW = _find("studs_texture_new.png", "studs.png")      # 16x16 studs, opaque greyscale (preferred when present; studs.png is the same file)
TEX = os.environ.get("STUD_TEX", _NEW or _find("studs_texture.png"))
GRID = int(os.environ.get("STUD_GRID", 16 if TEX == _NEW else 4))   # studs per texture side
CELL = 1.0 / GRID
STUD = float(os.environ.get("STUD_SIZE", 0.245))   # world size of one stud (was 0.35; now 70%)
d2r = math.radians

def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def rotX(a): c, s = math.cos(a), math.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def rotY(a): c, s = math.cos(a), math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rotZ(a): c, s = math.cos(a), math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def basis(z):
    z = unit(z); h = np.array([0,1.,0]) if abs(z[1]) < .95 else np.array([1.,0,0])
    x = unit(np.cross(h, z)); y = np.cross(z, x); return np.stack([x, y, z], 1)
def lerp(a, b): return lambda t: a + (b - a) * t
def taper(r0, r1, n, pw=1.): return r0 + (r1 - r0) * np.linspace(0, 1, n) ** pw

def finish(pos, uv, idx, refs=None):
    pos = np.asarray(pos, float); idx = np.asarray(idx, int)
    fn = np.cross(pos[idx[:,1]] - pos[idx[:,0]], pos[idx[:,2]] - pos[idx[:,0]])
    if refs is not None:
        fc = pos[idx].mean(1)
        if (fn * (fc - refs)).sum() < 0: idx = idx[:, [0,2,1]]; fn = -fn
    keys = np.round(pos / 1e-4).astype(np.int64)
    _, inv = np.unique(keys, axis=0, return_inverse=True); inv = inv.reshape(-1)
    acc = np.zeros((inv.max() + 1, 3))
    for k in range(3): np.add.at(acc, inv[idx[:, k]], fn)
    n = acc[inv]; l = np.linalg.norm(n, axis=1, keepdims=True); l[l < 1e-12] = 1
    return dict(pos=pos, uv=np.asarray(uv, float), idx=idx, nrm=n / l)

def join(pieces):
    off = 0; out = {k: [] for k in ("pos", "uv", "idx", "nrm")}
    for p in pieces:
        out["pos"].append(p["pos"]); out["uv"].append(p["uv"]); out["nrm"].append(p["nrm"]); out["idx"].append(p["idx"] + off); off += len(p["pos"])
    return {k: np.vstack(v) for k, v in out.items()}

def mirror(m):
    return dict(pos=m["pos"] * [-1,1,1], uv=m["uv"], idx=m["idx"][:, [0,2,1]], nrm=m["nrm"] * [-1,1,1])

def frames(P):
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.array([0,0,1.]) if abs(T[0][2]) < .9 else np.array([1.,0,0])
    N = np.cross(T[0], ref); N /= np.linalg.norm(N); out = []
    for i in range(len(P)):
        if i:
            ax = np.cross(T[i-1], T[i]); s = np.linalg.norm(ax)
            if s > 1e-9:
                ax /= s; a = math.atan2(s, float(np.dot(T[i-1], T[i])))
                N = N*math.cos(a) + np.cross(ax, N)*math.sin(a) + ax*np.dot(ax, N)*(1-math.cos(a))
        N = N - np.dot(N, T[i]) * T[i]; N /= np.linalg.norm(N); out.append((T[i], N, np.cross(T[i], N)))
    return out

def curve(L, N, theta, D, U=(0,1,0), drift=(0,0,0), start=(0,0,0)):
    U, D, drift = unit(U), unit(D), np.array(drift, float); P = [np.array(start, float)]; ds = L / (N - 1)
    for i in range(1, N):
        th = theta((i - .5) / (N - 1)); P.append(P[-1] + unit(math.cos(th)*U + math.sin(th)*D + drift) * ds)
    return np.array(P)

def cap(center, ring, normal):
    k = len(ring); pos = np.vstack([center, ring])
    c0 = CELL/2; uv = [[c0, c0]] + [[c0 + .36*CELL*math.cos(2*math.pi*j/k), c0 + .36*CELL*math.sin(2*math.pi*j/k)] for j in range(k)]
    idx = [[0, 1+j, 1+(j+1) % k] for j in range(k)]
    return finish(pos, uv, idx, refs=np.asarray(center) - np.asarray(normal))

def tube(P, R, sides=8, groove=0., twist=0., flat=None, fl=1., end="point", ridge=0., ridgef=0.):
    P = np.asarray(P, float); R = np.asarray(R, float); N = len(P); F = frames(P)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    nU = max(2, int(round(2 * math.pi * R.mean() / STUD))); pos = []; uv = []
    for i in range(N):
        T, Nn, B = F[i]; r = R[i] * (1 + ridge * math.sin(2*math.pi*ridgef*i/(N-1)))
        a = None
        if flat is not None:
            a = np.asarray(flat, float) - np.dot(flat, T) * T
            a = a / np.linalg.norm(a) if np.linalg.norm(a) > 1e-6 else None
        for j in range(sides + 1):
            th = 2*math.pi*j/sides; rad = r * (1 + groove * math.cos(3*th + twist*i/(N-1)))
            off = rad * (math.cos(th)*Nn + math.sin(th)*B)
            if a is not None: off = off - (1 - (fl if np.isscalar(fl) else fl[i])) * np.dot(off, a) * a   # fl may be per-ring
            pos.append(P[i] + off); uv.append((j/sides*nU*CELL, s[i]/STUD*CELL))
    idx = []
    for i in range(N - 1):
        for j in range(sides):
            a_ = i*(sides+1) + j; b_ = a_ + 1; c_ = a_ + sides + 1; d_ = c_ + 1; idx += [[a_, c_, b_], [b_, c_, d_]]
    refs = list(np.repeat(P[:N-1], 2*sides, axis=0))
    if end == "point":
        apex = P[-1] + F[-1][0] * (R[-1]*1.5 + .04); base = len(pos); last = (N-1)*(sides+1)
        for j in range(sides):
            pos.append(apex); uv.append(((j+.5)/sides*nU*CELL, (s[-1] + R[-1]*1.5 + .04)/STUD*CELL)); idx.append([last+j, base+j, last+j+1]); refs.append(P[-1])
    pieces = [finish(pos, uv, idx, refs=np.array(refs))]
    ring0 = np.array(pos[:sides]); pieces.append(cap(P[0], ring0, -F[0][0]))
    if end == "flat":
        ringN = np.array(pos[(N-1)*(sides+1):(N-1)*(sides+1)+sides]); pieces.append(cap(P[-1], ringN, F[-1][0]))
    return pieces

def ell(c, r, R=None, rings=5, segs=8):
    c = np.array(c, float); r = np.array(r, float); R = np.eye(3) if R is None else R
    nU = max(2, int(round(2*math.pi*(r[0]+r[2])/2/STUD))); arc = math.pi * r.mean(); pos = []; uv = []
    for k in range(rings + 1):
        th = math.pi*k/rings; pole = k in (0, rings)
        for j in range(segs + 1):
            ph = 2*math.pi*j/segs
            pos.append(c + R @ (r * np.array([math.sin(th)*math.cos(ph), math.cos(th), math.sin(th)*math.sin(ph)])))
            uv.append(((j + (.5 if pole else 0))/segs*nU*CELL, th*arc/math.pi/STUD*CELL))
    idx = []
    for k in range(rings):
        for j in range(segs):
            a = k*(segs+1) + j; b = a + 1; cc = a + segs + 1; d = cc + 1
            if k == 0: idx.append([b, cc, d])
            elif k == rings - 1: idx.append([a, cc, b])
            else: idx += [[a, cc, b], [b, cc, d]]
    return [finish(pos, uv, idx, refs=np.tile(c, (len(idx), 1)))]

# ---------------------------------------------------------------- parts
BONE, DARK, TAN, WARM = (.93, .88, .76), (.62, .55, .48), (.86, .8, .72), (.9, .72, .55)
PARTS = {}
def part(name, pair=None, tint=BONE, bone="Head", note=""):
    def deco(f): PARTS[name] = dict(fn=f, pair=pair, tint=tint, bone=bone, note=note); return f
    return deco

# ---- horns
@part("horn_ram", pair=.55, note="coiling ram horn, ~0.8 turn")
def _():
    P = curve(2.0, 20, lambda t: 2*math.pi*.8*t**1.2, (1,0,0), drift=(0,0,.3))
    return tube(P, taper(.28, .05, 20, .9), 8, ridge=.05, ridgef=5), {}
@part("horn_bull", pair=.6, note="out then up")
def _(): return tube(curve(1.7, 14, lerp(d2r(80), d2r(5)), (1,0,0), drift=(0,0,.15)), taper(.26, .04, 14, 1.1), 8), {}
@part("horn_goat", pair=.45, tint=DARK, note="back-swept scimitar with ridges")
def _(): return tube(curve(2.0, 16, lambda t: d2r(10) + d2r(95)*t**1.2, (0,0,-1), drift=(.18,0,0)), taper(.24, .04, 16), 8, ridge=.06, ridgef=4), {}
@part("horn_antelope", pair=.4, tint=DARK, note="long lyre/S curve, ridged")
def _(): return tube(curve(2.3, 16, lambda t: .35*math.sin(2*math.pi*t), (0,0,-1), drift=(.12,0,0)), taper(.2, .03, 16), 8, ridge=.1, ridgef=4), {}
@part("horn_devil", pair=.45, tint=DARK, note="small imp horn")
def _(): return tube(curve(.9, 8, lerp(0, d2r(70)), (.5,0,-.5)), taper(.2, .03, 8), 6), {}
@part("horn_ossicone", pair=.4, tint=TAN, note="giraffe nub with knob")
def _():
    P = curve(.85, 5, lambda t: 0, (1,0,0)); return tube(P, taper(.15, .13, 5), 7, end="flat") + ell(P[-1] + [0,.08,0], (.2,.18,.2), rings=4, segs=7), {}
@part("horn_rhino", tint=DARK, note="single nose horn (centered)")
def _(): return tube(curve(1.1, 9, lerp(0, d2r(35)), (0,0,-1)), taper(.45, .06, 9), 8), {}
@part("horn_unicorn", note="single spiral horn (centered)")
def _(): return tube(curve(1.8, 20, lambda t: 0, (1,0,0)), taper(.22, .03, 20), 9, groove=.22, twist=4*math.pi), {}
@part("horn_tusk", pair=.4, note="curved tusk, points down then forward-up")
def _(): return tube(curve(1.3, 10, lerp(d2r(170), d2r(60)), (0,0,1), drift=(.08,0,0)), taper(.2, .03, 10), 8), {}
@part("antlers", pair=.4, tint=(.8, .7, .55), note="main beam + 3 tines")
def _():
    M = curve(2.0, 12, lerp(d2r(5), d2r(50)), (0,0,-1), drift=(.12,0,0)); pcs = tube(M, taper(.17, .04, 12), 7)
    for k, i in enumerate((3, 6, 9)):
        pcs += tube(curve(.8 - .12*k, 6, lerp(d2r(20), d2r(60)), (0,0,1), U=(.35,1,.15), start=M[i]), taper(.09, .02, 6), 6)
    return pcs, {}
# ---- ears
@part("ear_pointy", pair=.5, tint=TAN, note="cat/fox ear")
def _(): return tube(curve(1.0, 5, lerp(d2r(10), d2r(22)), (1,0,0)), taper(.36, .03, 5), 6, flat=(0,0,1), fl=.4), {}
@part("ear_round", pair=.55, tint=TAN, note="bear/mouse disc ear")
def _(): return ell((.18, .3, 0), (.42, .38, .16)), {}
@part("ear_long", pair=.35, tint=TAN, note="bunny ear")
def _(): return ell((.1, .85, -.05), (.2, .9, .09), R=rotZ(d2r(-12)), rings=6), {}
@part("ear_floppy", pair=.6, tint=WARM, note="dog ear, hangs down")
def _():
    P = curve(1.0, 6, lerp(d2r(80), d2r(170)), (1,0,0)); return tube(P, taper(.28, .2, 6), 8, flat=(0,0,1), fl=.35, end="flat") + ell(P[-1], (.21,.2,.08), rings=4), {}
# ---- tails
@part("tail_fluffy", tint=WARM, bone="Tail", note="fox brush")
def _(): return tube(curve(1.8, 9, lerp(d2r(15), d2r(75)), (0,1,0), U=(0,0,-1)), [.12,.28,.38,.42,.38,.28,.16,.06,.02], 8), {}
@part("tail_chain", tint=TAN, bone="Tail1..Tail5", note="long tapered tail; joints = suggested bone positions")
def _():
    P = curve(2.4, 11, lambda t: .5*math.sin(math.pi*t), (0,1,0), U=(0,0,-1)); return tube(P, taper(.2, .04, 11, .8), 7), {"joints": P[[0,2,4,6,8]].round(3).tolist()}
@part("tail_fluke", tint=(.6, .72, .82), bone="Tail", note="whale/fish tail")
def _():
    P = curve(1.0, 5, lerp(0, d2r(35)), (0,1,0), U=(0,0,-1)); pcs = tube(P, taper(.28, .12, 5), 8, end="flat")
    for sg in (1, -1): pcs += ell(P[-1] + [sg*.55, .1, -.1], (.62, .06, .3), R=rotY(sg*.35), rings=4)
    return pcs, {}
@part("tail_curl", tint=(.95, .72, .72), bone="Tail", note="pig curly tail")
def _():
    a = np.linspace(0, 3*math.pi, 16); P = np.stack([.25*np.sin(a), .25*(1 - np.cos(a)), -.08*a], 1); return tube(P, taper(.07, .04, 16), 6), {}
# ---- snouts / beak
@part("snout_dog", tint=TAN, note="muzzle + nose ball")
def _(): return ell((0,0,.55), (.42,.34,.65), rings=6) + ell((0,.1,1.18), (.17,.13,.14), rings=4, segs=6), {}
@part("snout_pig", tint=(.95, .72, .72), note="flat snout + nostril bumps")
def _(): return ell((0,0,.3), (.46,.4,.3)) + sum([ell((x,0,.58), (.08,.1,.06), rings=3, segs=6) for x in (-.14, .14)], []), {}
@part("beak_bird", tint=(.95, .75, .25), note="upper + lower beak")
def _():
    up = tube(curve(.95, 6, lerp(0, d2r(25)), (0,-1,0), U=(0,0,1)), taper(.28, .02, 6), 6, flat=(1,0,0), fl=.7)
    lo = tube(curve(.7, 5, lerp(0, d2r(8)), (0,-1,0), U=(0,0,1), start=(0,-.12,0)), taper(.2, .02, 5), 6, flat=(1,0,0), fl=.7)
    return up + lo, {}
# ---- feet
@part("paw_round", tint=TAN, bone="Foot", note="cat/dog paw with 3 toe bumps")
def _(): return ell((0,.2,.1), (.36,.22,.44)) + sum([ell((x,.12,.52), (.1,.09,.12), rings=3, segs=6) for x in (-.2, 0, .2)], []), {}
@part("paw_claw", tint=TAN, bone="Foot", note="bird/dino 3-toe + back toe")
def _():
    pcs = ell((0,.35,-.1), (.2,.3,.2), rings=4)
    for ang, L in ((-35, .7), (0, .7), (35, .7), (180, .35)):
        d = (math.sin(d2r(ang)), 0, math.cos(d2r(ang))); pcs += tube(curve(L, 4, lerp(0, d2r(25)), (0,-1,0), U=d, start=(0,.12,0)), taper(.1, .04, 4), 6)
    return pcs, {}
@part("hoof", tint=DARK, bone="Foot", note="flat-bottom hoof; origin at top")
def _(): return tube(curve(.42, 3, lambda t: 0, (1,0,0), U=(0,-1,0), start=(0,.42,0)), [.22,.29,.32], 8, end="flat"), {}
# ---- wing / fin / mane
@part("wing_feather", pair=.0, tint=(.92, .9, .88), bone="Wing", note="arm + 5 feather blades")
def _():
    P = curve(1.2, 5, lerp(0, d2r(25)), (0,0,-1), U=(1,0,0)); pcs = tube(P, taper(.16, .08, 5), 6)
    for i, (al, ln) in enumerate(zip((38, 52, 66, 80, 94), (.75, .95, 1.05, 1.0, .85))):
        d = (math.cos(d2r(al)), 0, -math.sin(d2r(al))); pcs += ell(P[i] + np.array(d)*ln/2, (.14, .06, ln/2), R=basis(d), rings=4)
    return pcs, {}
@part("fin_dorsal", tint=(.6, .72, .82), bone="Body", note="shark/dolphin back fin (centered)")
def _(): return tube(curve(1.1, 7, lerp(0, d2r(55)), (0,0,-1)), taper(.3, .02, 7), 6, flat=(1,0,0), fl=.25), {}
@part("mane_crest", tint=WARM, bone="Head/Neck", note="row of 5 spikes along -Z (centered)")
def _():
    pcs = []
    for z, h in zip((0, -.3, -.6, -.9, -1.2), (.7, .8, .8, .7, .55)): pcs += tube(curve(h, 4, lerp(0, d2r(25)), (0,0,-1), start=(0, 0, z)), taper(.15, .02, 4), 5)
    return pcs, {}

# ---- creature parts: swept horns, brow ridge + nub, brow crystal, hooked tail + barb (modelled from a reference creature, used with permission)
PEACH, MAUVE, CREAM, BROW, RUBY = (.96, .80, .66), (.42, .28, .34), (.98, .90, .76), (.66, .38, .35), (.85, .18, .25)

def faceted(tris, refc):
    """Flat-shaded mesh from raw triangles (crystals). One vertex set per face -> hard facet edges; UVs are planar per face so studs stay square."""
    pos = []; uv = []; idx = []; nrm = []
    for k, t in enumerate(tris):
        t = np.asarray(t, float); n = np.cross(t[1] - t[0], t[2] - t[0]); n /= np.linalg.norm(n)
        if np.dot(n, t.mean(0) - refc) < 0: t = t[[0, 2, 1]]; n = -n
        u = unit(t[1] - t[0]); v = np.cross(n, u); c = t.mean(0)          # facet centre -> centre of one stud cell
        for p in t: pos.append(p); nrm.append(n); uv.append(((p - c) @ u / STUD * CELL + CELL/2, (p - c) @ v / STUD * CELL + CELL/2))
        idx.append([3*k, 3*k+1, 3*k+2])
    return dict(pos=np.array(pos), uv=np.array(uv), idx=np.array(idx), nrm=np.array(nrm))

@part("horn_swoop", pair=.6, tint=PEACH, note="thick swept horn: out and slightly up, tip flicks upward (creature reference)")
def _():
    N = 16; t = np.linspace(0, 1, N); R = .44 - .40 * t ** 1.15; R[1] = R[0] * 1.04      # slight flare just above the root
    P = curve(2.4, N, lambda t: d2r(84) - d2r(78) * t ** 1.8, (1,0,0), drift=(0,0,-.22))
    return tube(P, R, 8), {}

@part("brow_ridge", pair=.5, tint=BROW, note="heavy angry brow over the eye (inner end low, outer end high) + round brow nub; pair spread = eye spacing")
def _():
    t = np.linspace(0, 1, 9)
    P = np.stack([-.45 + 1.05*t, -.10 + .30*t + .10*np.sin(np.pi*t), .10 - .22*t**1.5], 1)
    R = np.array([.13, .2, .25, .27, .25, .21, .15, .08, .03])
    return tube(P, R, 8, flat=(0,1,0), fl=.7) + ell(P[3] + [0, .21, .03], (.16, .13, .16), rings=4, segs=7), {}

@part("brow_gem", tint=RUBY, note="red faceted crystal for the forehead (centered, flat-shaded, tilted back 12 deg); base sinks into the skull")
def _():
    h, Rr, sd = 1.15, .26, 6
    ang = [2*math.pi*j/sd + math.pi/6 for j in range(sd)]
    ring = lambda y, r: [np.array([r*math.cos(a), y, r*math.sin(a)]) for a in ang]
    bot, top = np.array([0, -.14*h, 0]), np.array([0, h, 0]); r1, r2 = ring(.1*h, .72*Rr), ring(.42*h, Rr); T = []
    for j in range(sd):
        k = (j + 1) % sd
        T += [[bot, r1[j], r1[k]], [r1[j], r2[j], r2[k]], [r1[j], r2[k], r1[k]], [r2[j], top, r2[k]]]
    Rt = rotX(d2r(-12)); T = [[Rt @ p for p in tri] for tri in T]
    return [faceted(T, Rt @ np.array([0, .4*h, 0]))], {}

@part("tail_hook", tint=MAUVE, bone="Tail1..Tail5", note="thick tail runs back, rises and hooks over forward (~210 deg) ending in a cream barb (node tail_hook_barb, own material)")
def _():
    N = 19; th = lambda t: d2r(6) + d2r(205) * t ** 1.35
    P = curve(4.4, N, th, (0,1,0), U=(0,0,-1))
    R = taper(.36, .2, N, .8); body = tube(P, R, 10, end="flat")
    te = th((N - 1.5) / (N - 1)); M = 6
    Pb = curve(.78, M, lambda t: te + d2r(4) + d2r(48) * t, (0,1,0), U=(0,0,-1), start=P[-1])
    barb = tube(Pb, [.2, .225, .2, .145, .09, .05], 8, flat=(1,0,0), fl=np.linspace(1, .55, M))
    return body, {"joints": P[[0, 4, 8, 12, 17]].round(3).tolist(), "_nodes": [("tail_hook_barb", barb, CREAM)]}

def baked_png(tint):
    """studs_texture.png is a semi-transparent overlay: composite it over the part's base colour -> opaque PNG."""
    from PIL import Image; import io
    src = Image.open(TEX); buf = io.BytesIO()
    if src.convert("RGBA").getextrema()[3][0] < 255:       # semi-transparent overlay -> composite over base colour
        ov = src.convert("RGBA"); base = Image.new("RGBA", ov.size, tuple(int(round(c * 255)) for c in tint) + (255,))
        Image.alpha_composite(base, ov).convert("RGB").save(buf, "PNG"); return buf.getvalue()
    g = np.asarray(src.convert("L"), float); ratio = g / np.median(g)    # opaque greyscale: flat area = tint, studs lighter, shadows darker
    out = np.clip(np.asarray(tint, float)[None, None, :] * 255 * ratio[..., None], 0, 255).astype(np.uint8)
    Image.fromarray(out, "RGB").save(buf, "PNG"); return buf.getvalue()

# ---------------------------------------------------------------- GLB io
def write_glb(path, name, items, tint, meta):
    # items = (node_name, mesh, translation[, tint]); a 4th element gives that node its own tinted "Studs" material (e.g. cream barb on a purple tail)
    tints = [tuple(tint)]
    for it in items:
        if len(it) > 3 and tuple(it[3]) not in tints: tints.append(tuple(it[3]))
    bin_ = bytearray(); bvs = []; accs = []; meshes = []; nodes = []
    def add(data, target=None):
        while len(bin_) % 4: bin_.append(0)
        bv = {"buffer": 0, "byteOffset": len(bin_), "byteLength": len(data)}
        if target: bv["target"] = target
        bvs.append(bv); bin_.extend(data); return len(bvs) - 1
    for ni, it in enumerate(items):
        nn, m, tr = it[:3]; mi = tints.index(tuple(it[3])) if len(it) > 3 else 0
        pos = m["pos"].astype("<f4"); nrm = m["nrm"].astype("<f4"); uv = m["uv"].astype("<f4")
        big = len(pos) > 65535; idx = m["idx"].astype("<u4" if big else "<u2").reshape(-1); a0 = len(accs)
        accs += [{"bufferView": add(pos.tobytes(), 34962), "componentType": 5126, "count": len(pos), "type": "VEC3", "min": pos.min(0).tolist(), "max": pos.max(0).tolist()},
                 {"bufferView": add(nrm.tobytes(), 34962), "componentType": 5126, "count": len(nrm), "type": "VEC3"},
                 {"bufferView": add(uv.tobytes(), 34962), "componentType": 5126, "count": len(uv), "type": "VEC2"},
                 {"bufferView": add(idx.tobytes(), 34963), "componentType": 5125 if big else 5123, "count": len(idx), "type": "SCALAR"}]
        meshes.append({"name": nn, "primitives": [{"attributes": {"POSITION": a0, "NORMAL": a0+1, "TEXCOORD_0": a0+2}, "indices": a0+3, "material": mi}]})
        nodes.append({"name": nn, "mesh": ni, "translation": list(map(float, tr))})
    nodes.append({"name": name, "children": list(range(len(items))), "extras": meta}); imgs = [add(baked_png(t)) for t in tints]
    js = {"asset": {"version": "2.0", "generator": "animal_parts_kit.py"}, "scene": 0, "scenes": [{"nodes": [len(nodes) - 1]}], "nodes": nodes, "meshes": meshes,
          "materials": [{"name": "Studs" if k == 0 else f"Studs_{k+1}", "doubleSided": False, "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1], "baseColorTexture": {"index": k}, "metallicFactor": 0, "roughnessFactor": .65}} for k in range(len(tints))],
          "textures": [{"source": k, "sampler": 0} for k in range(len(tints))], "samplers": [{"wrapS": 10497, "wrapT": 10497}], "images": [{"bufferView": b, "mimeType": "image/png"} for b in imgs],
          "buffers": [{"byteLength": len(bin_)}], "bufferViews": bvs, "accessors": accs}
    j = json.dumps(js, separators=(",", ":")).encode(); j += b" " * ((4 - len(j) % 4) % 4); b = bytes(bin_) + b"\0" * ((4 - len(bin_) % 4) % 4)
    open(path, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(b)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(b), 0x004E4942) + b)

def read_glb(path):
    """Robust reader (see model_import.py): .glb/.gltf, all primitives, full node transforms baked, missing normals/UVs repaired.
    Returns (json, bin, meshes) like before; meshes[i]['t'] is now zero because transforms are baked into 'pos'."""
    from model_import import load_model, _split_glb
    js, bn = (_split_glb(open(path, "rb").read()) if open(path, "rb").read(4) == b"glTF" else (json.load(open(path)), None))
    m = load_model(path)
    return js, bn, [dict(name=p.name, pos=p.pos, nrm=p.nrm, uv=p.uv, idx=p.idx, t=np.zeros(3)) for p in m.parts]

def build(outdir):
    os.makedirs(outdir, exist_ok=True); manifest = {}
    for name, p in PARTS.items():
        pcs, extra = p["fn"](); m = join(pcs); items = []; extra = dict(extra)
        extra_nodes = [(nn, join(pc), tint) for nn, pc, tint in extra.pop("_nodes", [])]
        if p["pair"] is None: items.append((name, m, (0, 0, 0))); items += [(nn, em, (0, 0, 0), tint) for nn, em, tint in extra_nodes]
        else: items += [(name + "_PlusX", m, (p["pair"], 0, 0)), (name + "_MinusX", mirror(m), (-p["pair"], 0, 0))]
        tris = sum(len(i[1]["idx"]) for i in items)
        meta = {"attach_bone": p["bone"], "triangles": tris, "paired": p["pair"] is not None, "note": p["note"], **extra}
        write_glb(os.path.join(outdir, name + ".glb"), name, items, p["tint"], meta); manifest[name] = meta
    json.dump(manifest, open(os.path.join(outdir, "parts_manifest.json"), "w"), indent=1); return manifest

if __name__ == "__main__":
    mf = build(sys.argv[1] if len(sys.argv) > 1 else "parts_out")
    for k, v in mf.items(): print(f"{k:16s} {v['triangles']:5d} tris  bone={v['attach_bone']}")
