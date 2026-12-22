"""Synthetic sheet test: draw a known creature front/side/back, trace it, check the numbers come back.
Run: python tests/test_trace_reference.py"""
import os, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import trace_reference as T

def make_sheet(path):
    im = Image.new("RGB", (900, 400), (240, 240, 235)); d = ImageDraw.Draw(im)
    # front (x 100..260): body ellipse + head ellipse + red gem
    d.ellipse([130, 160, 230, 360], fill=(120, 160, 90)); d.ellipse([140, 60, 220, 160], fill=(120, 160, 90))
    d.ellipse([172, 90, 188, 106], fill=(200, 30, 40))
    # side (x 400..520): body is deeper than wide
    d.ellipse([400, 160, 520, 360], fill=(120, 160, 90)); d.ellipse([430, 60, 510, 160], fill=(120, 160, 90))
    # back
    d.ellipse([650, 160, 750, 360], fill=(120, 160, 90)); d.ellipse([660, 60, 740, 160], fill=(120, 160, 90))
    im.save(path)

def main():
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "sheet.png"); make_sheet(p)
        v = T.split_views(T.load_sheet(p)); assert len(v) == 3, len(v)
        T.name_views(v, ["front", "side", "back"])
        tr = T.trace_sheet(v, "right", 48)
        f, s = v[0], v[1]
        # width of the body rows must match the drawn ellipse (100 px wide of a ~300 px tall figure)
        rows = tr["views"]["front"]["profile"]["rows"]
        wide = max(r["spans"][0][1] - r["spans"][0][0] for r in rows)
        assert abs(wide - 100 / 300) < 0.03, wide
        # the red gem is found as a landmark, near the head height, centred in x
        gem = [c for c in tr["views"]["front"]["palette"] if c["hex"].startswith("#c") or c["hex"].startswith("#d")]
        assert gem and abs(gem[0]["centroid"][0]) < 0.05 and gem[0]["centroid"][1] > 0.75, gem
        # side is deeper than front: loft rz > rx at the body
        r = np.array(tr["loft_rings"]); mid = r[len(r) // 4 * 3]
        assert mid[4] > mid[3], mid
        assert min(tr["loft_silhouette_iou"].values()) > 0.9, tr["loft_silhouette_iou"]
        # a deliberately wrong model (half width) must score clearly lower
        pos, idx = T.loft_mesh(r, 12); pos[:, 0] *= 0.5
        iou, diff = T.compare(f.mask, T.project_silhouette(pos, idx, "front", like=f.mask))
        assert iou < 0.8 and diff.shape[2] == 3, iou
        out = os.path.join(td, "o"); T.main([p, "--names", "front,side,back", "--out", out])
        assert os.path.exists(os.path.join(out, "trace.json")) and os.path.exists(os.path.join(out, "front_trace.png"))
    print("ok")

if __name__ == "__main__":
    main()
