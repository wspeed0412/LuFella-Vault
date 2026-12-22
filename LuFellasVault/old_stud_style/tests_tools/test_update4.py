#!/usr/bin/env python3
"""test_update4.py - Update 4 checks (needs: pip install manifold3d).
python3 tests_tools/test_update4.py
1 visibility_audit on the christmas template finds >10 % hidden triangles and its --cull output passes qa_all;
2 rebuild both examples: qa_all PASS, weights normalized, worst joint better than the approved templates (Neck < 0.22 / Chest < 0.155)."""
import sys, os, subprocess, tempfile, re
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.join(R, "studio_tools"))
import joint_stress
PY = sys.executable; T = tempfile.mkdtemp(); TPL = "MODELTEMPLATES-DONOTCOPYUNLESSTOLD/"
def run(*a):
    p = subprocess.run(list(a), capture_output=True, text=True, cwd=R)
    if p.returncode: print(p.stdout[-2000:], p.stderr[-2000:]); raise SystemExit("FAILED: " + " ".join(map(str, a)))
    return p.stdout
cull = os.path.join(T, "culled.glb")
out = run(PY, "studio_tools/visibility_audit.py", ".", TPL + "christmas_kaiju_v2.glb", "--res", "320", "--cull", cull)
pct = [float(x) for x in re.findall(r"TOTAL.*?\(([\d.]+)%\)", out)]; assert pct and max(pct) > 10, out[-600:]
print("audit:", [l for l in out.splitlines() if l.startswith("TOTAL")][0])
q = run(PY, "studio_tools/qa_all.py", ".", cull); assert q.startswith("PASS"), q[:400]; print("culled qa:", q.splitlines()[0][:80])
for ex, name, bone, lim in (("make_christmas_kaiju_v2.py", "christmas_kaiju_v9.glb", "Neck", .22), ("make_gingerbread_kaiju.py", "gingerbread_kaiju_v9.glb", "Chest", .155)):
    run(PY, "examples/" + ex, T, "v9"); g = os.path.join(T, name)
    q = run(PY, "studio_tools/qa_all.py", ".", g); assert q.startswith("PASS"), q[:400]
    r = joint_stress.check(R, g); assert r["weights"]["ok"], r["weights"]
    w = r["joints"][0]; print(name, "PASS, worst joint", w["bone"], round(w["max_change"], 3)); assert w["max_change"] < lim, w
print("update4 tests ok")
