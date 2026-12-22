#!/usr/bin/env python3
"""test_update3.py - Update 3 checks (needs: pip install manifold3d).
python3 tests_tools/test_update3.py [--render WORK_RENDER_DIR]
1 rebuild examples/make_christmas_kaiju_v2.py and make_gingerbread_kaiju.py; 2 qa_all PASS on both (+ compare with the template);
3 variants.py -> 5 recolours, each same byte size and validate PASS; 4 qa_all PASS on a variant; 5 (optional) --render DIR that holds
studio_tools/render/* + node_modules/three with a server on :8765: renders a still and a 4-frame turntable."""
import sys, os, subprocess, tempfile, glob
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.join(R, "studio_tools")); import glbio
_R = R; PY = sys.executable; T = tempfile.mkdtemp()
def run(*a, ok=True):
    p = subprocess.run(list(a), capture_output=True, text=True, cwd=R)
    if ok and p.returncode: print(p.stdout[-2000:], p.stderr[-2000:]); raise SystemExit("FAILED: " + " ".join(map(str, a)))
    return p.stdout
for ex, name, tris in (("make_christmas_kaiju_v2.py", "christmas_kaiju_v1.glb", 4976), ("make_gingerbread_kaiju.py", "gingerbread_kaiju_v1.glb", 4800)):
    out = run(PY, "examples/" + ex, T, "v1"); assert out.strip().splitlines()[-1].startswith("True %d " % tris), out[-300:]
    print("built", name, out.strip().splitlines()[-1][:40])
g1, g2 = os.path.join(T, "christmas_kaiju_v1.glb"), os.path.join(T, "gingerbread_kaiju_v1.glb")
print(run(PY, "studio_tools/qa_all.py", ".", g1, "--compare", "MODELTEMPLATES-DONOTCOPYUNLESSTOLD/christmas_kaiju.glb").strip())
print(run(PY, "studio_tools/qa_all.py", ".", g2).strip())
vd = os.path.join(T, "variants"); run(PY, "studio_tools/variants.py", ".", g1, vd)
vs = sorted(glob.glob(os.path.join(vd, "*.glb"))); assert len(vs) == 5, vs
for v in vs:
    assert len(glbio.read_glb(v)[1]) == len(glbio.read_glb(g1)[1]), "variant binary size changed: " + v
    line = run(PY, "studio_tools/validate_glb.py", v, "--budget", "5000", "--clips", "Idle,Move,Roar,Grow").splitlines()[0]; assert line.startswith("PASS"), line
print("variants ok:", ", ".join(os.path.basename(v) for v in vs))
print(run(PY, "studio_tools/qa_all.py", ".", vs[1]).strip())
if "--render" in sys.argv:
    W = os.path.abspath(sys.argv[sys.argv.index("--render") + 1]); import shutil; shutil.copy(g2, os.path.join(W, "_t.glb"))
    p = subprocess.run(["node", "shot.js", "s=600&yaw=-50&pitch=12&m=_t.glb", "600", "_t.png"], cwd=W, capture_output=True, text=True); assert "done" in p.stdout, p.stdout + p.stderr
    p = subprocess.run(["node", "animshot.js", "_t.glb", "_tf", "turntable", "256", "4"], cwd=W, capture_output=True, text=True); assert "frames 4" in p.stdout, p.stdout + p.stderr
    print(run(PY, os.path.join(W, "frames2anim.py"), os.path.join(W, "_tf"), os.path.join(W, "_t_turn")).strip()); print("render ok")
else: print("render: skipped (pass --render DIR to test it)")
print("update3 tests ok")
