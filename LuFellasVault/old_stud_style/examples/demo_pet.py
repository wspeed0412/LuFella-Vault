#!/usr/bin/env python3
"""Smoke-test pet that runs EVERY Update 1 workflow in the right order (~1 s). Copy the order, not the shapes.
    python examples/demo_pet.py out_dir
Order: build -> paint -> countershade/hem -> facet_shade -> shards -> eyes/wings/stars -> stud_uv -> soften -> write -> render -> check."""
import sys, os, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "studio_tools"))
import polish as P, glbio, quick_render, validate_glb

out = sys.argv[1] if len(sys.argv) > 1 else "demo_out"; os.makedirs(out, exist_ok=True)
prof = json.load(open(os.path.join(ROOT, "style", "style_profile.json"))); BUDGET = 3000
plan = P.plan_budget(BUDGET, wings=True)                                      # 10 budget planner
H = 2.0                                                                        # figure height
body = P.uv_sphere((0.75, 0.7, 0.9), (0, 0.95, 0), 12, 18); head = P.uv_sphere((0.5, 0.48, 0.5), (0, 1.55, 0.55), 12, 16)
legs = [P.cone((x, 0.5, z), (x, 0.0, z + 0.05), 0.13, 6) for x in (-0.3, 0.3) for z in (-0.25, 0.3)]
beak = P.cone((0, 1.5, 0.95), (0, 1.45, 1.35), 0.14, 6)
m = P.join([body, head, beak] + legs)
m = P.paint(m, "#f4f1ee")                                                      # 1 base colour from the reference palette
m = P.blend(m, "#e8a23a", P.jag(P.sphere_weight(m, (0, 1.45, 1.2), 0.3), 0.3, 10, 1))   # 4 ragged colour edge on the beak
m = P.blend(m, "#c9b8e8", P.jag(P.ramp(m, 1, 0.9, 0.2), 0.2, 8, 2) * 0.7)       # 2 countershade (darker low parts) + sawtooth
m = P.facet_shade(m, prof["facet_jitter_default"], seed=3)                      # 3 per-facet gem jitter
m = P.shards(m, 140, 0.16 * H / 2, 0.05, where=lambda c: ((c[:, 2] > 0.2) & (c[:, 1] < 1.3)).astype(float), lean=(0, -1, 0.3), seed=4, budget=BUDGET - 200)  # 5 chest ruff
m = P.stud_uv(m, prof["stud_spacing"] * H)                                    # 6 world-space even studs
m = P.soften_facets(m, 0.6)                                                   # 7 soft facets
eyes = [P.eye(0.13, "#f2a900", "round", 10, center=(s * 0.28, 1.68, 0.98), forward=(s * 0.3, 0, 1)) for s in (-1, 1)]   # 8 glossy eyes
def finger(j):
    d = np.array([0.7, 0.55 - 0.4 * j, -0.25 - 0.4 * j]); d /= np.linalg.norm(d)
    return np.array([[0.62, 1.3, -0.1] + d * 0.9 * k / 3 for k in range(4)])
wing = P.membrane([finger(j) for j in range(3)], 0.15, 3, "#8fe3f0")   # 9 translucent wing
sp = [P.star(0.07, (0.9, 1.9, 0.4), (0, 0, 1))]                               # 9b sparkle
tex = os.path.join(ROOT, "textures", "studs.png")
r = glbio.write_glb(os.path.join(out, "demo.glb"), [(m, "studs"), (P.join(eyes), "eye"), (wing, "wing"), (P.join(sp), "glow")], tex)
print(r, plan); quick_render.render(glbio.read_meshes(r["path"]), 260).save(os.path.join(out, "demo_sheet.png"))
print(P.style_check(m, BUDGET, prof)); print(validate_glb.check(r["path"], BUDGET)["problems"])
