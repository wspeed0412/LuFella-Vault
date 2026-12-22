#!/usr/bin/env python3
"""check_export.py - check a GLB that came OUT of Blender before it goes back into the vault pipeline (numpy only).

    python blender_support/check_export.py pet.glb [--budget 5000] [--clips Idle,Move,Grow] [--json]

Runs studio_tools/validate_glb.check (tris, one mesh, one skin, weights, clips, loops, texture) and adds the checks that
matter after a Blender round trip: mesh nodes carrying a rotation/scale/translation (quick_render.py and rigkit.py
ignore node transforms, so a pet can look rotated or tiny), more than 4 primitives, missing vertex colours,
clip names, and the Y-up / +Z-forward / feet-on-ground convention. Exit code 0 = no problems, 1 = problems.
"""
import sys, os, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "studio_tools"))
from glbio import read_glb, accessor
import validate_glb


def node_report(g):
    out = []
    for i, n in enumerate(g.get("nodes", [])):
        if "mesh" not in n:
            continue
        t = n.get("translation", [0, 0, 0]); r = n.get("rotation", [0, 0, 0, 1]); s = n.get("scale", [1, 1, 1])
        ident = (np.abs(np.array(t)).max() < 1e-4 and np.abs(np.array(r) - [0, 0, 0, 1]).max() < 1e-4
                 and np.abs(np.array(s) - 1).max() < 1e-4 and "matrix" not in n)
        out.append(dict(node=n.get("name", i), identity=bool(ident), translation=t, rotation=r, scale=s, skinned="skin" in n))
    return out


def check(path, budget=None, clips=None):
    r = validate_glb.check(path, budget, clips)
    g, b = read_glb(path)
    r["blender_checks"] = {}
    def bad(m): r["ok"] = False; r["problems"].append(m)
    def warn(m): r.setdefault("warnings", []).append(m)
    nodes = node_report(g)
    r["blender_checks"]["mesh_nodes"] = nodes
    for n in nodes:
        if not n["identity"] and not n["skinned"]:
            warn("mesh node %s has a transform; quick_render/rigkit ignore it. Apply transforms in Blender (export-glb does)." % n["node"])
    if r.get("primitives", 0) > 4:
        bad("%d primitives (vault allows <= 4: studs, eye, wing, glow)" % r["primitives"])
    if not r.get("vertex_colors"):
        warn("no COLOR_0 vertex colours; the vault style pipeline paints with them")
    b0 = r.get("bounds")
    if b0:
        lo, hi = np.array(b0["min"]), np.array(b0["max"]); size = hi - lo
        r["blender_checks"]["size"] = [round(float(x), 3) for x in size]
        if abs(lo[1]) > 0.05 * max(size[1], 1e-6):
            warn("lowest point is at Y=%.3f; the pet should stand on Y=0 (Y is up in the GLB)" % lo[1])
        if size[2] > size[1] * 3 and size[1] > 0:
            warn("very long along Z and short in Y: the pet may be lying down (Z-up not converted?)")
        zc = (lo[2] + hi[2]) / 2
        r["blender_checks"]["z_range"] = [round(float(lo[2]), 3), round(float(hi[2]), 3)]
    names = set(r.get("clips", {}))
    for c in ("Idle", "Move", "Grow"):
        if r.get("skins") and c not in names:
            warn("no clip named %s (names are case sensitive; found %s)" % (c, sorted(names) or "none"))
    r["not_verified"] = list(r.get("not_verified", [])) + ["facing direction (+Z forward) needs a render: use quick_render.py"]
    return r


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); sys.exit(0)
    budget = int(a[a.index("--budget") + 1]) if "--budget" in a else None
    clips = a[a.index("--clips") + 1].split(",") if "--clips" in a else None
    r = check(a[0], budget, clips)
    if "--json" in a:
        print(json.dumps(r, indent=1, default=str))
    else:
        print("PASS" if r["ok"] else "FAIL", "tris=%s" % r["tris"], "prims=%s" % r["primitives"], "bones=%s" % r["bones"], "clips=%s" % list(r["clips"]))
        for p in r["problems"]: print("  PROBLEM:", p)
        for w in r.get("warnings", []): print("  warning:", w)
        print("  size (x,y,z):", r.get("blender_checks", {}).get("size"))
        print("  not verified:", "; ".join(r["not_verified"]))
    sys.exit(0 if r["ok"] else 1)
