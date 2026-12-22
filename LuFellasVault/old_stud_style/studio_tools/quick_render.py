#!/usr/bin/env python3
"""quick_render.py - ONE small PNG with front / side / back / three-quarter views of a GLB (numpy + Pillow).

    python quick_render.py pet.glb sheet.png [--size 300]

Replaces opening the three.js preview for every iteration: look at one image, fix, re-run.
Shows vertex colours + soft lighting + wings/eyes. It does NOT draw the stud texture (check studs in the real
preview once, at the end). Pet faces +Z, up is +Y. Orthographic, same scale in every view.
"""
import sys, math
import numpy as np
from PIL import Image
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from glbio import read_meshes

VIEWS = {"front": (0, 0), "side": (90, 0), "back": (180, 0), "3/4": (35, 18)}

def _rot(yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
    return Rx @ Ry

def render(meshes, size=300, views=VIEWS, ss=2, bg=(222, 232, 242)):
    allp = np.vstack([m["pos"] for m in meshes]); c = (allp.min(0) + allp.max(0)) / 2
    ext = np.linalg.norm(allp.max(0) - allp.min(0)) * 0.62; S = size * ss; sheets = []
    L = np.array([0.35, 0.8, 0.55]); L /= np.linalg.norm(L)
    for name, (yaw, pitch) in views.items():
        R = _rot(yaw, pitch); img = np.tile(np.array(bg, float) / 255, (S, S, 1)); zb = np.full((S, S), -1e9)
        for m in meshes:
            P = (m["pos"] - c) @ R.T; N = m["nrm"] @ R.T
            sx = (P[:, 0] / ext * 0.5 + 0.5) * S; sy = (0.5 - P[:, 1] / ext * 0.5) * S; z = P[:, 2]
            lin = m["col"][:, :3]; col = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.maximum(lin, 0) ** (1 / 2.4) - 0.055)
            for t in m["idx"]:
                x, y = sx[t], sy[t]
                x0, x1 = int(max(x.min(), 0)), int(min(x.max() + 1, S - 1)); y0, y1 = int(max(y.min(), 0)), int(min(y.max() + 1, S - 1))
                if x1 <= x0 or y1 <= y0: continue
                den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
                if abs(den) < 1e-9: continue
                gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
                a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den
                b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den
                cc = 1 - a - b; inside = (a >= -1e-6) & (b >= -1e-6) & (cc >= -1e-6)
                if not inside.any(): continue
                zz = a * z[t[0]] + b * z[t[1]] + cc * z[t[2]]
                sub = zb[y0:y1 + 1, x0:x1 + 1]; vis = inside & (zz > sub)
                if not vis.any(): continue
                n = a[..., None] * N[t[0]] + b[..., None] * N[t[1]] + cc[..., None] * N[t[2]]
                n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
                n = np.where((n[..., 2:3] < 0), -n, n)          # shade the side that faces the camera
                lam = 0.68 + 0.45 * np.clip(n @ (R @ L), 0, 1)
                cv = a[..., None] * col[t[0]] + b[..., None] * col[t[1]] + cc[..., None] * col[t[2]]
                px = np.clip(cv * lam[..., None], 0, 1)
                if m["mat"] == "wing":
                    base = img[y0:y1 + 1, x0:x1 + 1]; px = px * 0.7 + base * 0.3
                sub[vis] = zz[vis]; img[y0:y1 + 1, x0:x1 + 1][vis] = px[vis]
        sheets.append(Image.fromarray((img * 255).astype(np.uint8)).resize((size, size), Image.LANCZOS))
    out = Image.new("RGB", (size * len(sheets), size))
    for i, s in enumerate(sheets): out.paste(s, (i * size, 0))
    return out

if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; size = 300
    if "--size" in sys.argv: size = int(sys.argv[sys.argv.index("--size") + 1]); a = [x for x in a if x != str(size)]
    render(read_meshes(a[0]), size).save(a[1]); print("wrote", a[1])
