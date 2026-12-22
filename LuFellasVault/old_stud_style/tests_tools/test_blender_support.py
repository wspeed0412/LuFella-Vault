"""Tests for blender_support WITHOUT Blender: syntax, launcher logic with a fake blender executable, pure helpers,
the exported-GLB checker on the kraken template. Real-Blender behaviour is NOT covered here (see references/blender.md)."""
import sys, os, stat, json, tempfile, subprocess, py_compile, types
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
B = os.path.join(R, "blender_support"); sys.path.insert(0, B)

for f in ("blender_bridge.py", "blender_run.py", "check_export.py"):
    py_compile.compile(os.path.join(B, f), doraise=True)

# --- bridge imports outside Blender and its pure helpers work
import blender_bridge as bb
assert bb.bpy is None
parts = bb.list_parts(); assert len(parts) >= 27 and any(p["part"] == "horn_swoop" for p in parts)
a = ["x.glb", "--budget", "5000", "--no-join"]
assert bb._opt(a, "--budget", None, int) == 5000 and bb._flag(a, "--no-join") and a == ["x.glb"]
sys.argv = ["blender", "-b", "--", "info", "m.glb"]; assert bb.script_args() == ["info", "m.glb"]

# --- bridge against a stub bpy: module-level code runs, coordinate conversion is right
class V(tuple):
    def __new__(c, v): return tuple.__new__(c, v)
mt = types.ModuleType("mathutils"); mt.Vector = V
sys.modules["mathutils"] = mt; sys.modules["bpy"] = types.ModuleType("bpy")
import importlib; importlib.reload(bb)
assert tuple(bb.to_blender((1, 2, 3))) == (1, -3, 2)          # (x, y_up, z_fwd) -> (x, -z_fwd, y_up)
for m in ("bpy", "mathutils"): sys.modules.pop(m)

# --- launcher with a fake blender
import blender_run as br
d = tempfile.mkdtemp(); fake = os.path.join(d, "blender")
open(fake, "w").write("#!/bin/sh\nif [ \"$1\" = \"--version\" ]; then echo 'Blender 4.2.1'; exit 0; fi\n"
                      "echo 'noise'; echo 'LUFELLAS_JSON:{\"ok\": true, \"tris\": 12}'; exit 0\n")
os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
os.environ["BLENDER"] = fake
cmd, src, tried = br.find_blender(); assert cmd == [fake] and src == "env BLENDER"
assert br.version(cmd)[0] == (4, 2, 1)
assert br.main(["info", "x.glb"]) == 0
out = subprocess.run([sys.executable, os.path.join(B, "blender_run.py"), "info", "x.glb"], capture_output=True, text=True, env=dict(os.environ))
assert out.returncode == 0 and '"tris": 12' in out.stdout, out
os.environ["BLENDER"] = "/nonexistent/blender"; os.environ["PATH"] = d.replace(d, "/nonexistent")
assert br.main(["find"]) == 3          # nothing on PATH / in install folders in the sandbox

# --- checker on the real template
import check_export
r = check_export.check(os.path.join(R, "MODELTEMPLATES-DONOTCOPYUNLESSTOLD", "base_kraken.glb"), 8000, ["Idle", "Move", "Grow"])
assert r["ok"] and r["tris"] == 8000, r["problems"]
assert len(r["blender_checks"]["mesh_nodes"]) == 1
print("blender_support tests ok (no Blender was run)")
