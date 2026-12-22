#!/usr/bin/env python3
"""polish.py - Update 1 style workflows for the stud-style low-poly pets. numpy only.

A mesh is a dict: pos (N,3), idx (M,3), uv (N,2), nrm (N,3), optional col (N,4) linear RGBA.
Every function returns a NEW mesh (use `m = f(m, ...)`). Run polish BEFORE rigging: several
steps split vertices (deindex), which is fine because rig weights are computed from position.
Triangle count only changes in: shards(), eye(), star(), membrane(). Everything else is free.
Units are whatever the model uses; the numbers in style/style_profile.json are fractions of
figure height (height = 1).
"""
import math
import numpy as np

# ---------------------------------------------------------------- basics
def rgb(c):
    """'#rrggbb' or (r,g,b) 0-255/0-1 sRGB -> linear RGBA float (glTF vertex colours are linear)."""
    if isinstance(c, str):
        c = c.lstrip("#"); c = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = np.asarray(c, float)
    if c.max() > 1: c = c / 255
    c = c[:3]
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return np.r_[lin, 1.0]

def mesh(pos, idx, uv=None, nrm=None, col=None):
    pos = np.asarray(pos, float); idx = np.asarray(idx, int)
    m = dict(pos=pos, idx=idx, uv=np.zeros((len(pos), 2)) if uv is None else np.asarray(uv, float),
             nrm=np.zeros((len(pos), 3)) if nrm is None else np.asarray(nrm, float))
    if col is not None: m["col"] = np.asarray(col, float)
    if nrm is None: m["nrm"] = smooth_normals(m)
    return m

def tris(m): return len(m["idx"])

def face_normals(m, unit=True):
    p, i = m["pos"], m["idx"]
    n = np.cross(p[i[:, 1]] - p[i[:, 0]], p[i[:, 2]] - p[i[:, 0]])
    if unit:
        l = np.linalg.norm(n, axis=1, keepdims=True); l[l < 1e-12] = 1; n = n / l
    return n

def face_centers(m): return m["pos"][m["idx"]].mean(1)

def face_areas(m): return 0.5 * np.linalg.norm(face_normals(m, unit=False), axis=1)

def join(ms):
    """Concatenate meshes. Missing 'col' is filled with white."""
    ms = [x for x in ms if x is not None and len(x["idx"])]
    anycol = any("col" in x for x in ms); off = 0
    out = {k: [] for k in ("pos", "uv", "nrm", "idx")}; cols = []
    for x in ms:
        for k in ("pos", "uv", "nrm"): out[k].append(x[k])
        out["idx"].append(x["idx"] + off); off += len(x["pos"])
        if anycol: cols.append(x["col"] if "col" in x else np.ones((len(x["pos"]), 4)))
    r = {k: np.vstack(v) for k, v in out.items()}
    if anycol: r["col"] = np.vstack(cols)
    for k in [k for k in ms[0] if k not in ("pos", "uv", "nrm", "idx", "col") and all(k in x for x in ms)]:   # e.g. 'part' tags
        r[k] = np.concatenate([x[k] for x in ms])
    return r

def deindex(m):
    """Give every triangle its own 3 vertices (needed for per-face colour / UV / flat normals). Free in triangles."""
    n = len(m["pos"]); f = m["idx"].reshape(-1); out = {}
    for k, v in m.items():
        out[k] = v[f] if (isinstance(v, np.ndarray) and k != "idx" and len(v) == n) else v
    out["idx"] = np.arange(len(f)).reshape(-1, 3)
    return out

def is_flat(m): return len(m["pos"]) == 3 * len(m["idx"])

# ---------------------------------------------------------------- workflow 6: facet-soft normals
def smooth_normals(m, digits=4):
    p, i = m["pos"], m["idx"]
    fn = np.cross(p[i[:, 1]] - p[i[:, 0]], p[i[:, 2]] - p[i[:, 0]])
    _, inv = np.unique(np.round(p * 10 ** digits).astype(np.int64), axis=0, return_inverse=True)
    inv = inv.reshape(-1); acc = np.zeros((inv.max() + 1, 3))
    for k in range(3): np.add.at(acc, inv[i[:, k]], fn)
    n = acc[inv]; l = np.linalg.norm(n, axis=1, keepdims=True); l[l < 1e-12] = 1
    return n / l

def soften_facets(m, k=0.6):
    """Blend smooth and flat normals: k=1 fully smooth, k=0 fully faceted. ~0.6 gives the chiselled-but-round
    look of the reference pets. Use k=0.15 on crystals, shards and hems."""
    m = deindex(m); sm = smooth_normals(m)
    fn = np.repeat(face_normals(m), 3, axis=0)
    n = k * sm + (1 - k) * fn; l = np.linalg.norm(n, axis=1, keepdims=True); l[l < 1e-12] = 1
    m["nrm"] = n / l
    return m

# ---------------------------------------------------------------- colour (workflows 1, 2, 3, 4)
def paint(m, color):
    """Set a flat base colour on every vertex."""
    m = dict(m); m["col"] = np.tile(rgb(color), (len(m["pos"]), 1)); return m

def blend(m, color, w):
    """Blend `color` over the mesh by per-FACE weight w (M,) in 0..1. Deindexes the mesh."""
    m = deindex(m) if not is_flat(m) else dict(m)
    if "col" not in m: m["col"] = np.ones((len(m["pos"]), 4))
    col = m["col"].copy(); w = np.clip(np.asarray(w, float), 0, 1)
    c = rgb(color)
    for k in range(3):
        v = m["idx"][:, k]; col[v] = col[v] * (1 - w[:, None]) + c * w[:, None]
    m["col"] = col; return m

def ramp(m, axis, a, b):
    """Per-face weight 0..1 rising from a to b along an axis (0=x,1=y,2=z) of the face centroid.
    Countershading: blend(m, belly, ramp(m,1,0.55,0.25)) puts a light belly under a darker back."""
    c = face_centers(m)[:, axis]
    return np.clip((c - a) / (b - a + 1e-12), 0, 1)

def sphere_weight(m, center, radius, falloff=0.3):
    """Per-face weight 1 inside radius, fading to 0 over `falloff` x radius. For muzzle, ear inner, paw pads."""
    d = np.linalg.norm(face_centers(m) - np.asarray(center, float), axis=1)
    return np.clip((radius * (1 + falloff) - d) / (radius * falloff + 1e-12), 0, 1)

def jag(w, amount=0.25, gain=10.0, seed=0):
    """Turn a smooth weight into a hard SAWTOOTH boundary (the ragged fur hem between two colours in the
    sheep/fox/chicken references). Noise is per face, so the edge follows triangle edges: costs nothing."""
    r = np.random.default_rng(seed).random(len(w))
    return np.clip(0.5 + gain * (np.asarray(w, float) - 0.5 + amount * (r - 0.5)), 0, 1)

def facet_shade(m, amount=0.07, warm=0.02, seed=0):
    """Per-facet value jitter (+ slight warm/cool shift): the cut-gem variation visible on every reference pet.
    amount ~ 0.05-0.08 (measured 0.05-0.07). Deindexes the mesh."""
    m = deindex(m) if not is_flat(m) else dict(m)
    if "col" not in m: m["col"] = np.ones((len(m["pos"]), 4))
    r = np.random.default_rng(seed); M = len(m["idx"])
    v = np.clip(1 + amount * r.standard_normal(M), 0.7, 1.3); h = warm * (r.random(M) * 2 - 1)
    f = np.stack([v * (1 + h), v, v * (1 - h)], 1); col = m["col"].copy()
    for k in range(3): col[m["idx"][:, k], :3] *= f
    m["col"] = np.clip(col, 0, 1.6); return m

def bake_light(m, up=(0, 1, 0), sky=0.18, ground=0.12):
    """Cheap baked light: faces turned up get lighter, faces turned down get darker. Reads like soft AO and
    keeps the pet from looking flat in viewers with weak lighting."""
    m = dict(m); up = np.asarray(up, float) / np.linalg.norm(up)
    if "col" not in m: m["col"] = np.ones((len(m["pos"]), 4))
    d = (m["nrm"] @ up)[:, None]; col = m["col"].copy()
    col[:, :3] *= 1 + np.where(d > 0, sky * d, ground * d)
    m["col"] = col; return m

# ---------------------------------------------------------------- workflow 5: world-space studs
def stud_uv(m, spacing, grid=16, jitter_cells=0):
    """Triplanar stud UVs: one stud every `spacing` world units on every part, whatever its size, so studs are
    EVEN across the pet. Each face is projected along its dominant normal axis. Pass spacing = 0.03 * height
    (style_profile.json). With textures/studs.png (16 x 16 studs) one texture cell = one stud."""
    m = deindex(m) if not is_flat(m) else dict(m)
    P = m["pos"][m["idx"]]; ax = np.abs(face_normals(m)).argmax(1)
    uv = np.zeros((len(P), 3, 2)); s = 1.0 / (spacing * grid)
    for a, (u, v) in {0: (2, 1), 1: (0, 2), 2: (0, 1)}.items():
        sel = ax == a
        uv[sel, :, 0] = P[sel][:, :, u] * s; uv[sel, :, 1] = -P[sel][:, :, v] * s
    m["uv"] = uv.reshape(-1, 2); return m

def make_sparse_texture(src, out, every=2, gap=159):
    """Widen the stud spacing without changing stud size: keep one stud per `every` x `every` cells, flat gap
    colour elsewhere. every=2 matches the sparse look in the references. Needs Pillow."""
    from PIL import Image
    im = np.asarray(Image.open(src).convert("RGB")).copy(); n = 16; c = im.shape[0] // n
    for i in range(n):
        for j in range(n):
            if i % every or j % every: im[i * c:(i + 1) * c, j * c:(j + 1) * c] = gap
    Image.fromarray(im).save(out); return out

# ---------------------------------------------------------------- workflow 3/4: fur shards
def shards(m, n, length, width, where=None, lean=(0, -1, 0), lean_mix=0.45, spread=0.3,
           tint=1.12, seed=0, budget=None):
    """Add n spiky fur/feather/ruff tufts (3-triangle open pyramids) rooted on the surface of m and return
    join([m, tufts]). `where(centers)->weights 0..1` limits where they grow (chest ruff, hem, tail tip).
    `lean` bends them (down for wool/ruffs, back for tails). Colours come from the host faces (paint first).
    `budget` caps the total triangle count; the result never exceeds it."""
    if budget is not None: n = int(max(0, min(n, (budget - tris(m)) // 3)))
    if n == 0: return m
    r = np.random.default_rng(seed); A = face_areas(m); C = face_centers(m)
    p = A * (np.ones(len(A)) if where is None else np.asarray(where(C), float)); p = p / p.sum()
    f = r.choice(len(A), n, p=p); fn = face_normals(m)[f]
    b = r.random((n, 2)); flip = b.sum(1) > 1; b[flip] = 1 - b[flip]
    T = m["pos"][m["idx"][f]]; pt = T[:, 0] + b[:, :1] * (T[:, 1] - T[:, 0]) + b[:, 1:] * (T[:, 2] - T[:, 0])
    lean = np.asarray(lean, float); lean = lean / np.linalg.norm(lean)
    d = (1 - lean_mix) * fn + lean_mix * lean + spread * (r.random((n, 3)) * 2 - 1)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    L = length * (0.6 + 0.8 * r.random(n)); W = width * (0.75 + 0.5 * r.random(n))
    h = np.where(np.abs(d[:, 1:2]) < 0.9, np.array([[0, 1.0, 0]]), np.array([[1.0, 0, 0]]))
    t1 = np.cross(d, h); t1 /= np.linalg.norm(t1, axis=1, keepdims=True); t2 = np.cross(d, t1)
    ang = np.array([0, 2.0944, 4.1888]); root = pt - fn * (0.25 * W)[:, None]
    base = root[:, None, :] + W[:, None, None] * (np.cos(ang)[None, :, None] * t1[:, None, :] + np.sin(ang)[None, :, None] * t2[:, None, :])
    apex = pt + d * L[:, None]
    pos = np.concatenate([base, apex[:, None, :]], 1).reshape(-1, 3)          # 4 verts per tuft
    base_i = np.arange(n)[:, None] * 4; idx = []
    for k in range(3): idx.append(np.stack([base_i[:, 0] + k, base_i[:, 0] + (k + 1) % 3, base_i[:, 0] + 3], 1))
    idx = np.concatenate(idx)
    cen = pos[idx].mean(1); nrm = np.cross(pos[idx[:, 1]] - pos[idx[:, 0]], pos[idx[:, 2]] - pos[idx[:, 0]])
    out = (nrm * (cen - root[idx[:, 0] // 4])).sum(1) < 0; idx[out] = idx[out][:, [0, 2, 1]]
    host = m["col"][m["idx"][f]].mean(1) if "col" in m else np.ones((n, 4))
    col = np.repeat(host, 4, axis=0).reshape(n, 4, 4).copy(); col[:, 3, :3] = np.clip(host[:, :3] * tint, 0, 1.6)
    col[:, :3, :3] *= 0.92; col = col.reshape(-1, 4)
    s = mesh(pos, idx, col=col)
    if "part" in m: s["part"] = np.repeat(m["part"][m["idx"][f, 0]], 4)
    s = soften_facets(s, 0.15)
    return join([m, s])

# ---------------------------------------------------------------- workflow 7: eyes
def eye(radius=0.1, iris="#f2a900", pupil="round", segs=10, dome=0.4, center=(0, 0, 0), forward=(0, 0, 1)):
    """Glossy reference-style eye: coloured iris with hard dark pupil (round / slit / bead), dark rim, white
    highlight. 7*segs+6 triangles per eye. Use material 'eye' (low roughness). pupil='bead' = black bead eye
    (chicken). Place it so it sits ON the head surface, slightly sunk."""
    segs = int(segs); fr = [0.0, 0.34, 0.36, 0.8, 1.0]
    iris_c = rgb(iris); dark = rgb("#120b0b"); rim = iris_c * np.array([0.5, 0.5, 0.5, 1])
    if pupil == "bead": iris_c = dark; rim = dark
    cols = [dark, dark, iris_c, iris_c, rim]; pos = []; col = []
    for fi, c in zip(fr, cols):
        rings = 1 if fi == 0 else segs
        for j in range(rings):
            a = 2 * math.pi * j / segs; x, y = fi * radius * math.cos(a), fi * radius * math.sin(a)
            if pupil == "slit" and fi <= 0.36: x *= 0.4
            z = dome * radius * (1 - fi * fi); pos.append([x, y, z]); col.append(c)
    idx = [[0, 1 + j, 1 + (j + 1) % segs] for j in range(segs)]
    for r in range(4):
        a0 = 0 if r == 0 else 1 + (r - 1) * segs; a1 = 1 + r * segs
        for j in range(segs):
            j2 = (j + 1) % segs
            if r == 0: continue
            p0, p1, q0, q1 = a0 + j, a0 + j2, a1 + j, a1 + j2
            idx += [[p0, q0, q1], [p0, q1, p1]]
    hp = len(pos); hx, hy, hr = 0.3 * radius, 0.32 * radius, 0.2 * radius
    for k in range(6):
        a = 2 * math.pi * k / 6; pos.append([hx + hr * math.cos(a), hy + hr * math.sin(a), dome * radius * 0.92]); col.append(np.ones(4) * 1.0)
    pos.append([hx, hy, dome * radius * 0.95]); col.append(np.ones(4))
    idx += [[hp + 6, hp + k, hp + (k + 1) % 6] for k in range(6)]
    e = mesh(np.array(pos), np.array(idx), col=np.array(col))
    f = np.asarray(forward, float); f /= np.linalg.norm(f)
    h = np.array([0, 1.0, 0]) if abs(f[1]) < 0.95 else np.array([1.0, 0, 0])
    x = np.cross(h, f); x /= np.linalg.norm(x); y = np.cross(f, x); R = np.stack([x, y, f], 1)
    e["pos"] = e["pos"] @ R.T + np.asarray(center, float); e["nrm"] = e["nrm"] @ R.T
    e["idx"] = e["idx"].copy()
    fnrm = face_normals(e); fwd = fnrm @ f; bad = fwd < 0; e["idx"][bad] = e["idx"][bad][:, [0, 2, 1]]
    e["nrm"] = smooth_normals(e); return e

# ---------------------------------------------------------------- workflow 8: translucent wings
def membrane(fingers, sag=0.12, cols=4, color="#8fe3f0"):
    """Wing/fin membrane between finger polylines (list of (K,3) arrays, root -> tip, same K). The trailing
    edge scallops inward between fingers like the reference wings. Use material 'wing' (alpha blend,
    double-sided). Triangles: 2*(K-1)*cols per gap."""
    pieces = []; c = rgb(color)
    for A, B in zip(fingers[:-1], fingers[1:]):
        A = np.asarray(A, float); B = np.asarray(B, float); K = len(A); g = []
        for k in range(K):
            row = [A[k] + (B[k] - A[k]) * s for s in np.linspace(0, 1, cols + 1)]
            if k == K - 1:
                back = ((A[k] - A[0]) + (B[k] - B[0])) / 2; back /= np.linalg.norm(back) + 1e-12
                span = np.linalg.norm(B[k] - A[k])
                row = [r - back * sag * span * math.sin(math.pi * s) for r, s in zip(row, np.linspace(0, 1, cols + 1))]
            g.append(row)
        g = np.array(g); pos = g.reshape(-1, 3); ix = []
        for k in range(K - 1):
            for j in range(cols):
                a = k * (cols + 1) + j; b = a + 1; c2 = a + cols + 1; d = c2 + 1
                ix += [[a, b, d], [a, d, c2]]
        pieces.append(mesh(pos, np.array(ix), col=np.tile(c, (len(pos), 1))))
    return join(pieces)

# ---------------------------------------------------------------- workflow 9: emissive accents
def star(radius=0.08, center=(0, 0, 0), forward=(0, 0, 1), color="#ffffff"):
    """4-point sparkle (8 triangles, flat). Material 'glow'. For the glints on the dragon reference."""
    pos = [[0, 0, 0]]; col = [rgb(color)]
    for k in range(8):
        a = math.pi * k / 4; r = radius if k % 2 == 0 else radius * 0.3
        pos.append([r * math.cos(a), r * math.sin(a), 0]); col.append(rgb(color))
    idx = [[0, 1 + k, 1 + (k + 1) % 8] for k in range(8)]
    s = mesh(np.array(pos), np.array(idx), col=np.array(col)); f = np.asarray(forward, float); f /= np.linalg.norm(f)
    h = np.array([0, 1.0, 0]) if abs(f[1]) < 0.95 else np.array([1.0, 0, 0])
    x = np.cross(h, f); x /= np.linalg.norm(x); y = np.cross(f, x); R = np.stack([x, y, f], 1)
    s["pos"] = s["pos"] @ R.T + np.asarray(center, float); s["nrm"] = np.tile(f, (len(pos), 1)); return s

# ---------------------------------------------------------------- workflow 10: budget planner
def plan_budget(budget, wings=False, shards_on=True, eyes=2, eye_segs=10, tail=True):
    """Split a triangle budget into per-feature allowances BEFORE modelling. Returns a dict of ints that sums to
    `budget`. Spend where the curve shows (head, joints); shards and eyes are capped first."""
    eye_t = eyes * (7 * eye_segs + 6); sh = int(budget * (0.14 if shards_on else 0)) // 3 * 3
    w = {"head": .24, "torso": .22, "limbs": .22, "tail": .07 if tail else 0, "wings": .10 if wings else 0, "extras": .06}
    rest = budget - eye_t - sh; tot = sum(w.values()); out = {k: int(rest * v / tot) for k, v in w.items()}
    out["eyes"] = eye_t; out["shards"] = sh; out["torso"] += budget - sum(out.values()); return out

# ---------------------------------------------------------------- workflow 11: style check
def style_check(parts, budget, profile=None):
    """Numbers instead of eyeballing. parts = list of meshes (or one). Returns dict of metrics + pass flags."""
    m = join(parts if isinstance(parts, (list, tuple)) else [parts]); T = tris(m); prof = profile or {}
    fj = prof.get("facet_jitter", [0.03, 0.10]); sc = prof.get("soft_angle_deg", [5, 28])
    r = {"tris": T, "budget": budget, "within_budget": T <= budget}
    if "col" in m and is_flat(m):
        lum = m["col"][m["idx"][:, 0], :3].mean(1); lum = lum / (lum.mean() + 1e-9)
        res = lum - np.convolve(lum, np.ones(9) / 9, "same"); r["facet_jitter"] = float(1.4826 * np.median(np.abs(res - np.median(res))))   # per-facet spread around the local trend
        r["facet_ok"] = bool(fj[0] * 0.5 <= r["facet_jitter"] <= fj[1] * 1.5)
    else: r["facet_jitter"] = None
    fn = face_normals(m); ang = np.degrees(np.arccos(np.clip((np.repeat(fn, 3, axis=0) * m["nrm"][m["idx"].reshape(-1)]).sum(1), -1, 1)))
    r["soft_angle_deg"] = float(ang.mean()); r["soft_ok"] = bool(sc[0] <= r["soft_angle_deg"] <= sc[1])
    A = face_areas(m); P = m["pos"][m["idx"]]; U = m["uv"][m["idx"]]
    ua = 0.5 * np.abs((U[:, 1, 0] - U[:, 0, 0]) * (U[:, 2, 1] - U[:, 0, 1]) - (U[:, 2, 0] - U[:, 0, 0]) * (U[:, 1, 1] - U[:, 0, 1]))
    ok = (A > 1e-9) & (ua > 1e-12)
    if ok.sum() > 10:
        ratio = np.sqrt(ua[ok] / A[ok]); r["stud_scale_cv"] = float(ratio.std() / ratio.mean()); r["stud_even"] = bool(r["stud_scale_cv"] < 0.25)
    else: r["stud_scale_cv"] = None
    return r

# ---------------------------------------------------------------- helpers for demos / tests
def uv_sphere(radii=(1, 1, 1), center=(0, 0, 0), nlat=10, nlon=16):
    pos = []; idx = []
    for i in range(nlat + 1):
        t = math.pi * i / nlat
        for j in range(nlon):
            a = 2 * math.pi * j / nlon
            pos.append([radii[0] * math.sin(t) * math.cos(a), radii[1] * math.cos(t), radii[2] * math.sin(t) * math.sin(a)])
    pos = np.array(pos) + np.asarray(center, float)
    for i in range(nlat):
        for j in range(nlon):
            a = i * nlon + j; b = i * nlon + (j + 1) % nlon; c = a + nlon; d = b + nlon
            if i > 0: idx.append([a, c, b])
            if i < nlat - 1: idx.append([b, c, d])
    m = mesh(pos, np.array(idx)); fn = face_normals(m); cen = face_centers(m) - np.asarray(center, float)
    bad = (fn * cen).sum(1) < 0; m["idx"][bad] = m["idx"][bad][:, [0, 2, 1]]; m["nrm"] = smooth_normals(m); return m

def cone(base, tip, radius, sides=6):
    base = np.asarray(base, float); tip = np.asarray(tip, float); d = tip - base; d /= np.linalg.norm(d)
    h = np.array([0, 1.0, 0]) if abs(d[1]) < 0.95 else np.array([1.0, 0, 0]); x = np.cross(h, d); x /= np.linalg.norm(x); y = np.cross(d, x)
    ring = [base + radius * (math.cos(2 * math.pi * k / sides) * x + math.sin(2 * math.pi * k / sides) * y) for k in range(sides)]
    pos = np.array(ring + [tip, base]); idx = [[k, (k + 1) % sides, sides] for k in range(sides)] + [[(k + 1) % sides, k, sides + 1] for k in range(sides)]
    m = mesh(pos, np.array(idx)); fn = face_normals(m); cen = face_centers(m) - (base + tip) / 2
    bad = (fn * cen).sum(1) < 0; m["idx"][bad] = m["idx"][bad][:, [0, 2, 1]]; m["nrm"] = smooth_normals(m); return m


def tag(m, part):
    """Label every vertex with a part id (carried through deindex/join/shards) for position+part rig weights."""
    m = dict(m); m["part"] = np.full(len(m["pos"]), part, int); return m

def xform(m, R=None, t=(0, 0, 0)):
    m = dict(m); R = np.eye(3) if R is None else np.asarray(R, float)
    m["pos"] = m["pos"] @ R.T + np.asarray(t, float); m["nrm"] = m["nrm"] @ R.T; return m

def rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return {"x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
            "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]

def tube(pts, radii, sides=7):
    """Connected limb/neck/horn/tail: one smooth tube through points with a radius per point, closed ends.
    One tube per limb (hip->knee->ankle->hoof) keeps the joint a single flowing surface."""
    pts = np.asarray(pts, float); n = len(pts); rad = np.broadcast_to(np.asarray(radii, float), (n,))
    t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    h = np.array([0, 0, 1.0]) if abs(t[0] @ np.array([0, 0, 1.0])) < 0.9 else np.array([1.0, 0, 0])
    x = np.cross(h, t[0]); x /= np.linalg.norm(x); ang = 2 * math.pi * np.arange(sides) / sides; V = []
    for i in range(n):
        x = x - (x @ t[i]) * t[i]; x /= np.linalg.norm(x); y = np.cross(t[i], x)
        V += [pts[i] + rad[i] * (math.cos(a) * x + math.sin(a) * y) for a in ang]
    V += [pts[0], pts[-1]]; c0, c1 = n * sides, n * sides + 1; F = []; ref = []
    for i in range(n - 1):
        for j in range(sides):
            a, b, c, d = i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + j, (i + 1) * sides + (j + 1) % sides
            F += [[a, c, b], [b, c, d]]; ref += [pts[i], pts[i]]
    for j in range(sides):
        F.append([c0, (j + 1) % sides, j]); ref.append(pts[0] + t[0] * rad[0])
        o = (n - 1) * sides; F.append([c1, o + j, o + (j + 1) % sides]); ref.append(pts[-1] - t[-1] * rad[-1])
    m = mesh(np.array(V), np.array(F)); fn = face_normals(m); fc = face_centers(m)
    bad = (fn * (fc - np.array(ref))).sum(1) < 0; m["idx"][bad] = m["idx"][bad][:, [0, 2, 1]]; m["nrm"] = smooth_normals(m); return m
