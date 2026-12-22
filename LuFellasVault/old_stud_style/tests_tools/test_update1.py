import sys, os, json, numpy as np
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, os.path.join(R, "studio_tools"))
import polish as P, glbio, validate_glb
s = P.uv_sphere((1, 1, 1), (0, 1, 0), 10, 14); n = P.tris(s)
a = P.facet_shade(P.paint(s, "#aabbcc")); assert P.tris(a) == n and P.is_flat(a)
b = P.stud_uv(a, 0.1); assert P.tris(b) == n
c = P.soften_facets(b, .6); assert P.tris(c) == n
d = P.shards(c, 500, .2, .05, budget=n + 30); assert P.tris(d) == n + 30
e = P.eye(.1, pupil="slit"); assert P.tris(e) == 7 * 10 + 6
w = P.jag(np.linspace(0, 1, 100)); assert w.min() >= 0 and w.max() <= 1
assert sum(P.plan_budget(3000, wings=True).values()) == 3000
out = "/tmp/t.glb"; glbio.write_glb(out, [(d, "studs"), (e, "eye")], os.path.join(R, "textures", "studs.png"))
r = validate_glb.check(out, 3000); assert r["studs_texture"] and r["tris"] == P.tris(d) + P.tris(e)
print("update1 tests ok")
