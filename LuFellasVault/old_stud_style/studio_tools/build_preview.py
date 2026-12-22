#!/usr/bin/env python3
"""build_preview.py - fill preview_template.html with a GLB. Replaces hand-writing the viewer every time.

    python build_preview.py pet.glb /mnt/user-data/outputs/pet_preview.html --title "Void Kraken" --emoji 🐙

Then publish that one .html file with the Artifact tool (same url on every revision). The template has: one
button per clip (Grow plays once, then returns to the last loop), speed, wireframe, skeleton, auto-rotate, reset
camera, stats, light/dark theme, phone layout. three.js is pinned to 0.160.0 on cdn.jsdelivr.net/npm.
"""
import sys, os, base64, html
HERE = os.path.dirname(os.path.abspath(__file__))

def build(glb, out, title="Pet preview", emoji="🐾"):
    t = open(os.path.join(HERE, "preview_template.html"), encoding="utf-8").read()
    b = base64.b64encode(open(glb, "rb").read()).decode()
    t = t.replace("__TITLE__", html.escape(title)).replace("__EMOJI__", emoji).replace("__GLB_B64__", b)
    open(out, "w", encoding="utf-8").write(t); return os.path.getsize(out)

if __name__ == "__main__":
    a = sys.argv[1:]; opt = {}
    for k in ("--title", "--emoji"):
        if k in a: i = a.index(k); opt[k[2:]] = a[i + 1]; del a[i:i + 2]
    print("wrote", a[1], build(a[0], a[1], **opt), "bytes")
