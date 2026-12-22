#!/usr/bin/env python3
"""test_update5.py - Update 5: rebuild examples/make_storm_ram.py, qa_all PASS, weights normalized, 20 bones, 4 clips."""
import sys, os, subprocess, tempfile
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.join(R, "studio_tools"))
import joint_stress
PY = sys.executable; T = tempfile.mkdtemp()
def run(*a):
    p = subprocess.run(list(a), capture_output=True, text=True, cwd=R)
    if p.returncode: print(p.stdout[-2000:], p.stderr[-2000:]); raise SystemExit("FAILED: " + " ".join(map(str, a)))
    return p.stdout
last = run(PY, "examples/make_storm_ram.py", T, "v9").strip().splitlines()[-1]; assert last.startswith("True ") and " 20 []" in last, last
g = os.path.join(T, "storm_ram_v9.glb"); q = run(PY, "studio_tools/qa_all.py", ".", g); assert q.startswith("PASS"), q[:400]; print(q.splitlines()[0][:110])
r = joint_stress.check(R, g); assert r["weights"]["ok"]; print("worst joint", r["joints"][0]["bone"], r["joints"][0]["max_change"])
print("update5 tests ok")
