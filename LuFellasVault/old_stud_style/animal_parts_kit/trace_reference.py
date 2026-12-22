#!/usr/bin/env python3
"""Trace a creature reference sheet instead of guessing it (numpy + Pillow; scipy/cv2 not needed).

Everything here MEASURES the reference image, so proportions, placements and colours come from pixels:

  sheet = load_sheet(path)                       RGB uint8 array (alpha composited on white)
  views = split_views(sheet)                     one View per figure, left to right (column-gap split)
  name_views(views, ["front","side","back"])     you confirm the order by LOOKING at the sheet first
  trace = trace_sheet(views, facing="right")     dict: per-view bbox, width profile, polygon, palette, landmarks,
                                                 calibration between views, loft rings, warnings
  rings = loft_rings(front, side, n=48)          (n,6) rows: y, cx, cz, rx, rz, nspans  (world units, height = 1)
  pos, idx = loft_mesh(rings, seg=12)            closed elliptical-section tube = a TRACED body blank
  m = project_silhouette(pos, idx, "front")      model silhouette mask to compare against the reference
  iou, diff = compare(view.mask, m)              overlap score + red/blue/grey diff image

CLI:  python trace_reference.py sheet.png [--names front,side,back] [--facing right] [--out DIR]
Writes DIR/trace.json and DIR/<view>_trace.png (contour, row samples, landmarks drawn on the crop).

World convention (same as the kit): +Y up, +Z forward, +X = right side of the picture in the front view.
Height is normalised to 1.0 so you can scale the whole trace to any pet height afterwards.
Never trust it blindly: open the *_trace.png images and look. A wrong background colour, a shadow or a
gradient background will show up there. Anything it cannot measure it reports in trace["warnings"].
"""
import numpy as np, json, os, sys, math
from dataclasses import dataclass, field
from PIL import Image, ImageDraw

# ------------------------------------------------------------------ loading / segmentation
def load_sheet(path):
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        im = Image.alpha_composite(bg, im)
    return np.asarray(im.convert("RGB"), dtype=np.uint8)

def _shift_or(m, r):
    o = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            o |= np.roll(np.roll(m, dy, 0), dx, 1)
    return o

def _clean(m, r):
    if r <= 0: return m
    p = np.pad(m, r)  # erode then dilate removes speckle, dilate-erode closes pinholes
    er = ~_shift_or(~p, r); op = _shift_or(er, r)
    cl = ~_shift_or(~_shift_or(op, r), r)
    return cl[r:-r, r:-r]

def foreground_mask(img, bg=None, tol=30, clean=1):
    """Pixels that differ from the background colour. bg defaults to the median of the image border.
    Returns (mask, bg). Check bg: a gradient or checkerboard background needs a higher tol or a manual bg."""
    h, w, _ = img.shape
    if bg is None:
        border = np.concatenate([img[0], img[-1], img[:, 0], img[:, -1]])
        bg = np.median(border, axis=0)
    d = np.sqrt(((img.astype(float) - np.asarray(bg, float)) ** 2).sum(-1))
    return _clean(d > tol, clean), np.asarray(bg, float)

@dataclass
class View:
    name: str; box: tuple          # (x0, y0, x1, y1) in sheet pixels, tight, x1/y1 exclusive
    mask: np.ndarray; rgb: np.ndarray

def split_views(img, bg=None, tol=30, gap_frac=0.02, min_frac=0.01, clean=1):
    """Split the sheet into figures by empty column gaps wider than gap_frac * sheet width.
    Parts that float off a figure (gems, horns) stay with it unless the gap is wider than that."""
    mask, _ = foreground_mask(img, bg, tol, clean)
    h, w = mask.shape
    cols = mask.any(0); gap = max(2, int(w * gap_frac))
    spans, x, start = [], 0, None
    last = -10 ** 9
    for x in range(w):
        if cols[x]:
            if start is None: start = x
            last = x
        elif start is not None and x - last >= gap:
            spans.append((start, last + 1)); start = None
    if start is not None: spans.append((start, last + 1))
    views = []
    for i, (x0, x1) in enumerate(spans):
        sub = mask[:, x0:x1]
        if sub.sum() < min_frac * h * w * 0.1 and sub.sum() < 50: continue
        rows = np.where(sub.any(1))[0]; y0, y1 = rows[0], rows[-1] + 1
        views.append(View(f"view{len(views)}", (int(x0), int(y0), int(x1), int(y1)), mask[y0:y1, x0:x1].copy(), img[y0:y1, x0:x1].copy()))
    return views

def name_views(views, names):
    if len(names) != len(views):
        raise ValueError(f"found {len(views)} views but got {len(names)} names; look at the sheet and fix the split")
    for v, n in zip(views, names): v.name = n
    return {v.name: v for v in views}

# ------------------------------------------------------------------ measuring
def _runs(row):
    d = np.diff(np.concatenate([[0], row.astype(np.int8), [0]]))
    return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))

def width_profile(view, n=48, min_run=2):
    """Per row sample (top -> bottom): list of [x_left, x_right] spans in units of view height,
    x measured from the view's horizontal centre of mass of the silhouette. Multiple spans = limbs/horns/gaps."""
    m = view.mask; h, w = m.shape
    cx = np.nonzero(m)[1].mean()
    out = []
    for i in range(n):
        y = int((i + 0.5) / n * h); y = min(y, h - 1)
        spans = [(a, b) for a, b in _runs(m[y]) if b - a >= min_run]
        out.append({"t": round((i + 0.5) / n, 4),            # 0 = top, 1 = bottom
                    "y": round(1 - (i + 0.5) / n, 4),        # world-up height, bottom = 0, top = 1
                    "spans": [[round((a - cx) / h, 4), round((b - cx) / h, 4)] for a, b in spans]})
    return {"aspect_w_over_h": round(w / h, 4), "rows": out}

def _boundary(mask):
    """Moore-neighbour outer boundary of the largest blob (pixel coords x, y)."""
    m = np.pad(mask, 1)
    ys, xs = np.nonzero(m)
    if not len(xs): return []
    # start at the top-left-most pixel of the biggest 4-connected blob: approximate with first pixel
    start = (xs[ys.argmin()], ys.min())
    nb = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
    pts = [start]; cur = start; d = 6
    for _ in range(m.size):
        found = False
        for k in range(8):
            j = (d + 5 + k) % 8
            nx, ny = cur[0] + nb[j][0], cur[1] + nb[j][1]
            if m[ny, nx]:
                cur, d, found = (nx, ny), j, True; break
        if not found: break
        if cur == start and len(pts) > 2: break
        pts.append(cur)
    return [(x - 1, y - 1) for x, y in pts]

def _dp(pts, eps):
    if len(pts) < 3: return pts
    a, b = np.array(pts[0], float), np.array(pts[-1], float)
    p = np.array(pts, float); ab = b - a; L = np.hypot(*ab)
    q = p - a; d = np.abs(ab[0] * q[:, 1] - ab[1] * q[:, 0]) / L if L else np.hypot(q[:, 0], q[:, 1])
    i = int(d.argmax())
    if d[i] > eps: return _dp(pts[:i + 1], eps)[:-1] + _dp(pts[i:], eps)
    return [pts[0], pts[-1]]

def polygon(view, eps_frac=0.006):
    """Simplified outer silhouette in world-ish coords: x from centre of mass, y up, height = 1."""
    h = view.mask.shape[0]; cx = np.nonzero(view.mask)[1].mean()
    pts = _boundary(view.mask)
    if len(pts) < 4: return []
    # closed loop: simplify the two halves around the farthest point so DP has a stable chord
    far = int(np.argmax([(p[0] - pts[0][0]) ** 2 + (p[1] - pts[0][1]) ** 2 for p in pts]))
    s = _dp(pts[:far + 1], eps_frac * h)[:-1] + _dp(pts[far:] + [pts[0]], eps_frac * h)
    return [[round((x - cx) / h, 4), round(1 - y / h, 4)] for x, y in s]

def palette(view, k=8, bits=4):
    """Dominant colours inside the silhouette with where they sit (centroid + bbox, view-height units).
    Small compact colours (eyes, gems, markings) are landmarks: place the matching feature THERE."""
    m = view.mask; h, w = m.shape; rgb = view.rgb
    q = (rgb >> (8 - bits)).astype(np.int32)
    key = (q[..., 0] << (2 * bits)) | (q[..., 1] << bits) | q[..., 2]
    key = np.where(m, key, -1)
    vals, cnt = np.unique(key[key >= 0], return_counts=True)
    order = np.argsort(-cnt); total = cnt.sum(); out = []; used = []
    cx = np.nonzero(m)[1].mean()
    for i in order:
        c = np.array([(vals[i] >> (2 * bits)) & (2 ** bits - 1), (vals[i] >> bits) & (2 ** bits - 1), vals[i] & (2 ** bits - 1)])
        c = (c << (8 - bits)) + (1 << (7 - bits))
        if any(np.abs(c - u).sum() < 40 for u in used): continue   # merge near-duplicates
        used.append(c)
        sel = (key == vals[i]); ys, xs = np.nonzero(sel)
        out.append({"hex": "#%02x%02x%02x" % tuple(int(v) for v in c), "fraction": round(float(cnt[i] / total), 4),
                    "centroid": [round((xs.mean() - cx) / h, 4), round(1 - ys.mean() / h, 4)],
                    "bbox": [round((xs.min() - cx) / h, 4), round(1 - ys.max() / h, 4),
                             round((xs.max() - cx) / h, 4), round(1 - ys.min() / h, 4)]})
        if len(out) >= k: break
    return out

# ------------------------------------------------------------------ combine views
def calibrate(front, side, tol=0.04):
    """Front and side figures should be the same height. Reports the mismatch instead of hiding it."""
    hf, hs = front.mask.shape[0], side.mask.shape[0]
    r = hs / hf; warn = []
    if abs(r - 1) > tol:
        warn.append(f"side view is {r:.3f}x the front height: heights differ by more than {tol:.0%}; "
                    "both are normalised to height 1, so proportions come from each view separately. Check the sheet is not perspective-scaled.")
    return {"side_over_front_height": round(r, 4)}, warn

def _extent(spans):
    return (min(s[0] for s in spans), max(s[1] for s in spans)) if spans else None

def loft_rings(front, side, n=48, facing="right"):
    """One ring per height: x-range from the front view, z-range from the side view (ellipse in between).
    Rows with several spans (legs, horns, tentacles) are merged to their overall extent and counted in
    nspans so you know where to build separate limb parts. Columns: y, cx, cz, rx, rz, nspans."""
    pf = width_profile(front, n)["rows"]; ps = width_profile(side, n)["rows"]
    sgn = 1.0 if facing == "right" else -1.0
    rings = []
    for rf, rs in zip(pf, ps):
        ef, es = _extent(rf["spans"]), _extent(rs["spans"])
        if ef is None or es is None: continue
        z0, z1 = sorted((sgn * es[0], sgn * es[1]))
        rings.append([rf["y"], (ef[0] + ef[1]) / 2, (z0 + z1) / 2, (ef[1] - ef[0]) / 2, (z1 - z0) / 2,
                      max(len(rf["spans"]), len(rs["spans"]))])
    return np.array(rings)

def loft_mesh(rings, seg=12):
    """Closed tube through the rings (triangles). Smooth normals are the caller's job (kit's join())."""
    rings = np.asarray(rings); n = len(rings)
    th = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    pos = []
    for y, cx, cz, rx, rz, _ in rings:
        rx, rz = max(rx, 1e-3), max(rz, 1e-3)
        pos += [[cx + rx * math.cos(t), y, cz + rz * math.sin(t)] for t in th]
    pos += [[rings[0][1], rings[0][0], rings[0][2]], [rings[-1][1], rings[-1][0], rings[-1][2]]]
    idx = []
    for i in range(n - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            c, d = (i + 1) * seg + j, (i + 1) * seg + (j + 1) % seg
            idx += [[a, c, b], [b, c, d]]
    lo, hi = n * seg, n * seg + 1                       # caps
    for j in range(seg):
        idx.append([lo, j, (j + 1) % seg])
        idx.append([hi, (n - 1) * seg + (j + 1) % seg, (n - 1) * seg + j])
    return np.array(pos, float), np.array(idx, int)

# ------------------------------------------------------------------ check the model against the trace
def project_silhouette(pos, idx, view="front", size=512, facing="right", like=None):
    """Orthographic silhouette of a mesh (front: X,Y   side: Z,Y with +Z toward `facing`; top: X,Z).
    Scaled so height = `size` px, centred on the silhouette's own centre of mass like the reference view.
    Pass like=<reference mask> to get exactly its pixel size (so the two align for compare())."""
    pos = np.asarray(pos, float)
    if view == "front": u, v = pos[:, 0], pos[:, 1]
    elif view == "side": u, v = (pos[:, 2] if facing == "right" else -pos[:, 2]), pos[:, 1]
    elif view == "top": u, v = pos[:, 0], pos[:, 2]
    else: raise ValueError("view must be front, side or top")
    H = like.shape[0] if like is not None else size
    W = like.shape[1] if like is not None else None
    span = v.max() - v.min(); s = (H - 1) / span if span else 1.0
    if W is None: W = int((u.max() - u.min()) * s) + 2
    img = Image.new("L", (W, H), 0); dr = ImageDraw.Draw(img)
    # centre by bbox centre (the reference trace uses centre of mass of the mask: compare() re-aligns anyway)
    ox = W / 2 - (u.min() + u.max()) / 2 * s
    px = u * s + ox; py = (v.max() - v) * s
    for t in np.asarray(idx):
        dr.polygon([(px[k], py[k]) for k in t], fill=255)
    return np.asarray(img) > 0

def compare(ref_mask, model_mask):
    """Silhouette IoU after aligning both bounding boxes (same height, same top-left). Returns (iou, diff_rgb).
    diff: grey = both, red = reference only (model is missing this), blue = model only (model has too much)."""
    def crop(m):
        ys, xs = np.nonzero(m); return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    a, b = crop(ref_mask), crop(model_mask)
    H = a.shape[0]; W = max(a.shape[1], int(round(b.shape[1] * H / b.shape[0])))
    bi = np.asarray(Image.fromarray((b * 255).astype(np.uint8)).resize((int(round(b.shape[1] * H / b.shape[0])), H), Image.NEAREST)) > 127
    A = np.zeros((H, W), bool); B = np.zeros((H, W), bool)
    A[:, :a.shape[1]] = a
    off = int(round((a.shape[1] - bi.shape[1]) / 2)) if a.shape[1] >= bi.shape[1] else 0
    B[:, max(off, 0):max(off, 0) + bi.shape[1]] = bi[:, :W - max(off, 0)]
    iou = float((A & B).sum() / max((A | B).sum(), 1))
    d = np.full((H, W, 3), 255, np.uint8)
    d[A & B] = (150, 150, 150); d[A & ~B] = (225, 60, 60); d[B & ~A] = (60, 90, 225)
    return iou, d

# ------------------------------------------------------------------ whole-sheet trace
def trace_sheet(views, facing="right", n=48):
    named = {v.name: v for v in views}
    out = {"views": {}, "warnings": [], "facing": facing}
    for v in views:
        x0, y0, x1, y1 = v.box
        out["views"][v.name] = {"box_px": [int(x0), int(y0), int(x1), int(y1)], "size_px": [int(x1 - x0), int(y1 - y0)],
                                "profile": width_profile(v, n), "polygon": polygon(v), "palette": palette(v)}
    if "front" in named and "side" in named:
        cal, warn = calibrate(named["front"], named["side"]); out["calibration"] = cal; out["warnings"] += warn
        r = loft_rings(named["front"], named["side"], n, facing); out["loft_rings"] = np.round(r, 4).tolist()
        multi = [round(float(y), 3) for y, *_, k in r if k > 1]
        if multi:
            out["warnings"].append(f"{len(multi)} rows have more than one span (limbs, horns, gaps) between y={min(multi)} and y={max(multi)}: "
                                   "the loft covers them as one blob, so build those parts separately from their own spans in the profile.")
        pos, idx = loft_mesh(r, 12)
        for nm, vw in (("front", named["front"]), ("side", named["side"])):
            iou, _ = compare(vw.mask, project_silhouette(pos, idx, nm, facing=facing, like=vw.mask))
            out.setdefault("loft_silhouette_iou", {})[nm] = round(iou, 3)
    else:
        out["warnings"].append("need both a 'front' and a 'side' view for loft rings; only per-view traces were produced")
    return out

def draw_trace(view, trace_view, path):
    im = Image.fromarray(view.rgb).convert("RGB"); dr = ImageDraw.Draw(im); h, w = view.mask.shape
    cx = np.nonzero(view.mask)[1].mean()
    P = lambda x, y: (x * h + cx, (1 - y) * h)
    poly = [P(*p) for p in trace_view["polygon"]]
    if len(poly) > 2: dr.line(poly + [poly[0]], fill=(255, 0, 255), width=2)
    for r in trace_view["profile"]["rows"]:
        for a, b in r["spans"]:
            dr.line([P(a, r["y"]), P(b, r["y"])], fill=(0, 200, 255), width=1)
    for c in trace_view["palette"]:
        x, y = P(*c["centroid"]); dr.ellipse([x - 4, y - 4, x + 4, y + 4], outline=(255, 160, 0), width=2)
    im.save(path)

def main(argv):
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("sheet"); ap.add_argument("--names", default="")
    ap.add_argument("--facing", default="right"); ap.add_argument("--out", default="trace_out")
    ap.add_argument("--tol", type=float, default=30); ap.add_argument("--rows", type=int, default=48)
    a = ap.parse_args(argv)
    img = load_sheet(a.sheet); views = split_views(img, tol=a.tol)
    print(f"found {len(views)} view(s):", [v.box for v in views])
    if a.names: name_views(views, a.names.split(","))
    tr = trace_sheet(views, a.facing, a.rows)
    os.makedirs(a.out, exist_ok=True)
    json.dump(tr, open(os.path.join(a.out, "trace.json"), "w"), indent=1)
    for v in views: draw_trace(v, tr["views"][v.name], os.path.join(a.out, f"{v.name}_trace.png"))
    for w in tr["warnings"]: print("WARNING:", w)
    if "loft_silhouette_iou" in tr: print("loft silhouette IoU vs reference:", tr["loft_silhouette_iou"])
    print("wrote", a.out)

if __name__ == "__main__":
    main(sys.argv[1:])
