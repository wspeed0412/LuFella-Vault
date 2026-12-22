#!/usr/bin/env python3
"""qa_all.py - every check in one run, one PASS/FAIL verdict, JSON report.
python3 qa_all.py VAULT_DIR pet.glb [--budget 5000] [--clips Idle,Move,Roar,Grow] [--json out.json] [--compare original.glb]
Gates: validate_glb ok; weights normalized (joint_stress.py); tris <= budget; seam gap == 0 in every checked pose; lowest point >= -0.03 in every checked pose;
height 2.6..3.0 (kaiju scale); style_check facet_ok, soft_ok, stud_even. Needs skin_check.py next to this file (studio_tools/). From the vault root:
  python3 studio_tools/qa_all.py . pet.glb --compare MODELTEMPLATES-DONOTCOPYUNLESSTOLD/christmas_kaiju.glb"""
import sys, os, json, ast, argparse, subprocess, tempfile, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("vault"); ap.add_argument("glb"); ap.add_argument("--budget", type=int, default=5000)
ap.add_argument("--clips", default="Idle,Move,Roar,Grow"); ap.add_argument("--json"); ap.add_argument("--compare")
ap.add_argument("--height", default="2.6,3.0"); a = ap.parse_args()
V = os.path.abspath(a.vault); sys.path.insert(0, os.path.join(V, "studio_tools")); HERE = os.path.dirname(os.path.abspath(__file__))
import glbio, validate_glb, polish as P, joint_stress

def style(path):
    g, b = glbio.read_glb(path); pr = g["meshes"][0]["primitives"][0]; m = glbio.read_meshes(path)[0]
    m = {k: np.asarray(m[k]) for k in ("pos", "nrm", "col", "idx")}; m["uv"] = np.asarray(glbio.accessor(g, b, pr["attributes"]["TEXCOORD_0"]), float)
    f = m["idx"].reshape(-1)                         # de-index: style_check needs 3 own vertices per triangle (true after culling too)
    m = {k: m[k][f] for k in ("pos", "nrm", "col", "uv")} | {"idx": np.arange(len(f)).reshape(-1, 3)}
    r = P.style_check(m, a.budget, json.load(open(os.path.join(V, "style", "style_profile.json"))))
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}

def poses(path):
    png = os.path.join(tempfile.mkdtemp(), "poses.png")
    out = subprocess.run([sys.executable, os.path.join(HERE, "skin_check.py"), V, path, png], capture_output=True, text=True, check=True).stdout
    gaps, lows = out.strip().split(" min y per pose: "); gaps, lows = ast.literal_eval(gaps), ast.literal_eval(lows)
    return dict(max_seam_gap=max(gaps.values()), lowest=min(lows.values()), worst_pose=min(lows, key=lows.get), frames=len(gaps), sheet=png)

def report(path):
    v = validate_glb.check(path, a.budget, a.clips.split(","))
    allp = np.vstack([m["pos"] for m in glbio.read_meshes(path)])
    return dict(file=path, validate_ok=v["ok"], problems=v["problems"], tris=v["tris"], bones=v["bones"],
                bounds=dict(min=allp.min(0).round(3).tolist(), max=allp.max(0).round(3).tolist()), height=round(float(allp[:, 1].max()), 3),
                style=style(path), pose=poses(path), joints=joint_stress.check(V, path))

r = report(a.glb); hlo, hhi = map(float, a.height.split(","))
gates = {"validate": r["validate_ok"], "budget": r["tris"] <= a.budget, "seams_closed": r["pose"]["max_seam_gap"] == 0.0,
         "no_ground_sink": r["pose"]["lowest"] >= -0.03, "height": hlo <= r["height"] <= hhi,
         "facet": bool(r["style"].get("facet_ok")), "soft": bool(r["style"].get("soft_ok")), "studs_even": bool(r["style"].get("stud_even")),
         "weights_normalized": r["joints"]["weights"]["ok"]}
r["gates"] = gates; r["verdict"] = "PASS" if all(gates.values()) else "FAIL"
r["not_verified"] = ["Roblox Studio import", "stud look in the live preview (use the clean renderer)"]
if a.compare: r["original"] = report(a.compare)
print("%s  %s  tris %d/%d  height %.3f  seam %.4f  lowest %.3f (%s)  facet %.3f soft %.2f studCV %.3f" % (
    r["verdict"], os.path.basename(a.glb), r["tris"], a.budget, r["height"], r["pose"]["max_seam_gap"], r["pose"]["lowest"], r["pose"]["worst_pose"],
    r["style"]["facet_jitter"] or 0, r["style"]["soft_angle_deg"], r["style"]["stud_scale_cv"] or 0))
wj = r["joints"]["joints"][0]; print("  worst joint at 40 deg: %s (max edge length change %.3f, stretch %.2f, squash %.2f) - info, lower is better" % (wj["bone"], wj["max_change"], wj["stretch"], wj["squash"]))
for k, ok in gates.items():
    if not ok: print("  FAIL gate:", k)
if a.compare:
    o = r["original"]; print("  original: tris %d  height %.3f  seam %.4f  lowest %.3f  facet %.3f soft %.2f studCV %.3f" % (
        o["tris"], o["height"], o["pose"]["max_seam_gap"], o["pose"]["lowest"], o["style"]["facet_jitter"] or 0, o["style"]["soft_angle_deg"], o["style"]["stud_scale_cv"] or 0))
    oj = o["joints"]["joints"][0]; print("  original worst joint: %s (max edge length change %.3f)" % (oj["bone"], oj["max_change"]))
if a.json: json.dump(r, open(a.json, "w"), indent=1)
sys.exit(0 if r["verdict"] == "PASS" else 1)
