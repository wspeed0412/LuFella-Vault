#!/usr/bin/env python3
"""validate_glb.py - one command, one compact report for the production report (numpy only).

    python validate_glb.py pet.glb --budget 5000 [--clips Idle,Move,Grow] [--json]

Checks: triangle count vs budget, materials/texture embedded, vertex colours, UVs, single mesh + single skin,
bone count, weights (sum to 1, <= 4 influences, joint indices in range), clip names/durations, loop closure
(first == last key) per channel, rest-pose bounds. Anything it cannot check is listed under `not_verified`.
Ground penetration / torn edges in clips need a skinning pass: run studio_tools/skin_check.py (or qa_all.py, which runs it).
"""
import sys, json
import numpy as np
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from glbio import read_glb, accessor

def check(path, budget=None, clips=None):
    g, b = read_glb(path); r = {"ok": True, "problems": [], "not_verified": []}
    def bad(msg): r["ok"] = False; r["problems"].append(msg)
    meshes = g.get("meshes", []); T = 0; prim_n = 0; has_col = has_uv = True; joints_ok = True
    r["meshes"] = len(meshes)
    if len(meshes) != 1: bad(f"{len(meshes)} meshes (want exactly 1)")
    for me in meshes:
        for p in me["primitives"]:
            prim_n += 1; at = p["attributes"]
            T += (g["accessors"][p["indices"]]["count"] if "indices" in p else g["accessors"][at["POSITION"]]["count"]) // 3
            has_col &= "COLOR_0" in at; has_uv &= "TEXCOORD_0" in at
            if "JOINTS_0" in at:
                J = accessor(g, b, at["JOINTS_0"]).astype(int); W = accessor(g, b, at["WEIGHTS_0"]).astype(float)
                if g["accessors"][at["WEIGHTS_0"]]["componentType"] == 5123: W = W / 65535
                elif g["accessors"][at["WEIGHTS_0"]]["componentType"] == 5121: W = W / 255
                s = W.sum(1); r["weights_sum_err"] = float(np.abs(s - 1).max())
                if r["weights_sum_err"] > 2e-3: bad(f"weights do not sum to 1 (max err {r['weights_sum_err']:.4f})")
                nb = len(g["skins"][0]["joints"]) if g.get("skins") else 0
                if J[W > 0].max(initial=0) >= nb: bad("joint index out of range")
    r["tris"] = int(T); r["primitives"] = prim_n
    if budget is not None:
        r["budget"] = budget
        if T > budget: bad(f"{T} tris over budget {budget}")
    r["materials"] = [m.get("name", "?") for m in g.get("materials", [])]
    r["studs_texture"] = any("baseColorTexture" in m.get("pbrMetallicRoughness", {}) for m in g.get("materials", [])) and bool(g.get("images"))
    if not r["studs_texture"]: bad("no stud texture embedded in a material")
    r["vertex_colors"] = bool(has_col); r["uvs"] = bool(has_uv)
    if not has_uv: bad("missing UVs")
    skins = g.get("skins", []); r["skins"] = len(skins); r["bones"] = len(skins[0]["joints"]) if skins else 0
    if len(skins) != 1: bad(f"{len(skins)} skins (want exactly 1)")
    anims = g.get("animations", []); r["clips"] = {}
    for a in anims:
        dur = 0.0; loop_err = 0.0
        for ch in a["channels"]:
            s = a["samplers"][ch["sampler"]]; t = accessor(g, b, s["input"]); v = accessor(g, b, s["output"])
            dur = max(dur, float(t.max())); k = len(t)
            if v.ndim == 1: v = v.reshape(k, -1)
            if s.get("interpolation", "LINEAR") == "CUBICSPLINE": continue
            loop_err = max(loop_err, float(np.abs(v[0] - v[-1]).max()))
        r["clips"][a.get("name", "?")] = dict(seconds=round(dur, 3), loop_err=round(loop_err, 5))
        if loop_err > 1e-4: bad(f"clip {a.get('name')} first and last key differ by {loop_err:.4f}")
    if clips:
        for c in clips:
            if c not in r["clips"]: bad(f"missing clip {c}")
    if skins and not anims: bad("rigged but no animation clips")
    pos = accessor(g, b, meshes[0]["primitives"][0]["attributes"]["POSITION"]) if meshes else None
    if pos is not None:
        lo = np.min([accessor(g, b, p["attributes"]["POSITION"]).min(0) for p in meshes[0]["primitives"]], 0)
        hi = np.max([accessor(g, b, p["attributes"]["POSITION"]).max(0) for p in meshes[0]["primitives"]], 0)
        r["bounds"] = dict(min=[round(float(x), 3) for x in lo], max=[round(float(x), 3) for x in hi])
    r["not_verified"] += ["Roblox Studio import", "ground penetration / torn edges in clips (run studio_tools/skin_check.py or qa_all.py)", "stud look (needs real preview)"]
    return r

if __name__ == "__main__":
    a = sys.argv[1:]; budget = int(a[a.index("--budget") + 1]) if "--budget" in a else None
    clips = a[a.index("--clips") + 1].split(",") if "--clips" in a else None
    r = check(a[0], budget, clips)
    if "--json" in a: print(json.dumps(r, indent=1))
    else:
        print("PASS" if r["ok"] else "FAIL", f"tris={r['tris']}" + (f"/{budget}" if budget else ""), f"bones={r['bones']}", f"mats={r['materials']}",
              f"studs={r['studs_texture']} colors={r['vertex_colors']}")
        for n, c in r["clips"].items(): print(f"  clip {n}: {c['seconds']}s loop_err={c['loop_err']}")
        for p in r["problems"]: print("  PROBLEM:", p)
        print("  not verified:", "; ".join(r["not_verified"]))
