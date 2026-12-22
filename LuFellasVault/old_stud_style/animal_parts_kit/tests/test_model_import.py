#!/usr/bin/env python3
"""Generates awkward models and checks model_import handles them. Run: python tests/test_model_import.py"""
import sys, os, json, struct, base64, io, tempfile, math, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import model_import as mi
from PIL import Image
T = tempfile.mkdtemp(); fails = []
def check(name, cond, info=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{info}]" if not cond and info is not None and np.size(info) else "")); (None if cond else fails.append(name))

CUBE_P = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], "<f4")
CUBE_I = np.array([0,1,3, 0,3,2, 4,6,7, 4,7,5, 0,4,5, 0,5,1, 2,3,7, 2,7,6, 0,2,6, 0,6,4, 1,5,7, 1,7,3], "<u2")  # sample tris (outward-ish; fine for tests)
def png(color=(200, 50, 50)):
    b = io.BytesIO(); Image.new("RGB", (4, 4), color).save(b, "PNG"); return b.getvalue()

class B:
    def __init__(s): s.d = bytearray(); s.bv = []; s.ac = []
    def view(s, data, stride=None):
        while len(s.d) % 4: s.d.append(0)
        v = {"buffer": 0, "byteOffset": len(s.d), "byteLength": len(data)}
        if stride: v["byteStride"] = stride
        s.bv.append(v); s.d += data; return len(s.bv) - 1
    def acc(s, arr, typ, ct, stride=None, norm=False, mm=False, **kw):
        a = {"bufferView": s.view(arr.tobytes(), stride), "componentType": ct, "count": len(arr) if arr.ndim > 1 else len(arr), "type": typ}
        if norm: a["normalized"] = True
        if mm: a["min"] = arr.min(0).tolist(); a["max"] = arr.max(0).tolist()
        a.update(kw); s.ac.append(a); return len(s.ac) - 1
def write(path, js, b, glb=True, embed=False):
    js["buffers"] = [{"byteLength": len(b.d)}]; js["bufferViews"] = b.bv; js["accessors"] = b.ac; js.setdefault("asset", {"version": "2.0"})
    if glb:
        j = json.dumps(js).encode(); j += b" " * (-len(j) % 4); d = bytes(b.d) + b"\0" * (-len(b.d) % 4)
        open(path, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(d)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(d), 0x004E4942) + d)
    else:
        if embed: js["buffers"][0]["uri"] = "data:application/octet-stream;base64," + base64.b64encode(bytes(b.d)).decode()
        else: open(path + ".bin", "wb").write(bytes(b.d)); js["buffers"][0]["uri"] = os.path.basename(path) + ".bin"
        json.dump(js, open(path, "w"))

# 1 -- no normals, no UVs, no indices (triangle soup), Z-up, huge scale (CAD style, 5000 units)
b = B(); soup = CUBE_P[CUBE_I.astype(int)] * [2500, 2500, 5000]
p = b.acc(soup.astype("<f4"), "VEC3", 5126, mm=True)
write(f"{T}/soup.glb", {"scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}], "meshes": [{"primitives": [{"attributes": {"POSITION": p}}]}]}, b)
m = mi.load_model(f"{T}/soup.glb"); mi.normalize(m, up="auto", height=2.0)
lo, hi = mi.bounds(m)
check("soup: loads w/o normals/UVs/indices", mi.tri_count(m) == 12 and not mi.validate(m), mi.validate(m))
check("soup: Z-up auto-fixed, scaled to height 2, grounded", abs((hi - lo)[1] - 2.0) < 1e-6 and abs(lo[1]) < 1e-6, (lo, hi))

# 2 -- hierarchy: parent rotate 90deg Z + scale 2, child translate, mirrored (negative scale) sibling, multi-primitive, 2 materials
b = B(); P = b.acc(CUBE_P, "VEC3", 5126, mm=True); I = b.acc(CUBE_I, "SCALAR", 5123)
s2 = math.sqrt(.5)
js = {"scene": 0, "scenes": [{"nodes": [0]}],
      "nodes": [{"name": "par", "rotation": [0, 0, s2, s2], "scale": [2, 2, 2], "children": [1, 2]},
                {"name": "kid", "translation": [1, 0, 0], "mesh": 0}, {"name": "mir", "scale": [-1, 1, 1], "translation": [0, 5, 0], "mesh": 0}],
      "meshes": [{"primitives": [{"attributes": {"POSITION": P}, "indices": I, "material": 0}, {"attributes": {"POSITION": P}, "indices": I, "material": 1}]}],
      "materials": [{"name": "a", "pbrMetallicRoughness": {"baseColorFactor": [1, 0, 0, 1]}}, {"name": "b"}]}
write(f"{T}/hier.glb", js, b); m = mi.load_model(f"{T}/hier.glb")
kid = m.parts[0]; c = (kid.pos.min(0) + kid.pos.max(0)) / 2
check("hier: all primitives kept (2 meshes x 2 prims)", len(m.parts) == 4, len(m.parts))
check("hier: rotation+scale+translation baked (kid centre -> (0,4,0)... rot90Z of (1,0,0)*2)", np.allclose(c, [0, 2, 0], atol=1e-5), c)
def orient(p): return np.sign((np.cross(p.pos[p.idx[:,1]]-p.pos[p.idx[:,0]], p.pos[p.idx[:,2]]-p.pos[p.idx[:,0]]) * (p.pos[p.idx].mean(1) - p.pos.mean(0))).sum())
check("hier: mirrored (negative-scale) node keeps same winding orientation as unmirrored", orient(m.parts[0]) == orient(m.parts[2]) != 0)
check("hier: 2 materials resolved", m.parts[0].mat != m.parts[1].mat)

# 3 -- interleaved stride, normalized uint16 UVs, uint8 indices, sparse accessor, triangle strip + fan
b = B(); n = 4
inter = np.zeros(n, dtype=[("p", "<f4", 3), ("n", "<f4", 3)]); inter["p"] = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0]]; inter["n"] = [0, 0, 1]
v = b.view(inter.tobytes(), stride=24)
b.ac.append({"bufferView": v, "byteOffset": 0, "componentType": 5126, "count": n, "type": "VEC3", "min": [0, 0, 0], "max": [1, 1, 0]}); pa = 0
b.ac.append({"bufferView": v, "byteOffset": 12, "componentType": 5126, "count": n, "type": "VEC3"}); na = 1
uv = b.acc((np.array([[0, 0], [1, 0], [0, 1], [1, 1]]) * 65535).astype("<u2"), "VEC2", 5123, norm=True)
strip = b.acc(np.array([0, 1, 2, 3], "<u1"), "SCALAR", 5121)
fan = b.acc(np.array([0, 1, 3, 2], "<u1"), "SCALAR", 5121)
# sparse: base zeros, 1 value overrides vertex 3's z to 5
base_view = b.view(np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0]], "<f4").tobytes()); si = b.view(np.array([3], "<u1").tobytes()); sv = b.view(np.array([[1, 1, 5]], "<f4").tobytes())
b.ac.append({"bufferView": base_view, "componentType": 5126, "count": 4, "type": "VEC3", "sparse": {"count": 1, "indices": {"bufferView": si, "componentType": 5121}, "values": {"bufferView": sv}}}); sp = len(b.ac) - 1
js = {"scene": 0, "scenes": [{"nodes": [0, 1, 2]}], "nodes": [{"mesh": 0}, {"mesh": 1}, {"mesh": 2}],
      "meshes": [{"primitives": [{"attributes": {"POSITION": pa, "NORMAL": na, "TEXCOORD_0": uv}, "indices": strip, "mode": 5}]},
                 {"primitives": [{"attributes": {"POSITION": pa}, "indices": fan, "mode": 6}]},
                 {"primitives": [{"attributes": {"POSITION": sp}, "indices": strip, "mode": 5}]}]}
write(f"{T}/exotic.gltf", js, b, glb=False)
m = mi.load_model(f"{T}/exotic.gltf")
check("exotic: .gltf + external .bin, strided, strip->2 tris, fan->2 tris", [len(p.idx) for p in m.parts] == [2, 2, 2], [len(p.idx) for p in m.parts])
check("exotic: normalized u16 UV -> 0..1", np.allclose(m.parts[0].uv.max(), 1.0) and m.parts[0].uv.min() == 0)
check("exotic: strided normals read correctly", np.allclose(m.parts[0].nrm, [0, 0, 1]))
check("exotic: sparse accessor applied", np.allclose(m.parts[2].pos[3], [1, 1, 5]), m.parts[2].pos[3])
check("exotic: strip winding consistent (both tris face +Z)", (np.cross(m.parts[0].pos[m.parts[0].idx[:,1]]-m.parts[0].pos[m.parts[0].idx[:,0]], m.parts[0].pos[m.parts[0].idx[:,2]]-m.parts[0].pos[m.parts[0].idx[:,0]])[:, 2] > 0).all())
write(f"{T}/exotic_emb.gltf", js, b, glb=False, embed=True); m2 = mi.load_model(f"{T}/exotic_emb.gltf")
check("gltf with data-URI buffer", mi.tri_count(m2) == 6)

# 4 -- corrupt texture + out-of-range indices + NaN vertex + missing bin file
b = B(); pos = CUBE_P.copy(); pos[0] = np.nan; P = b.acc(pos, "VEC3", 5126); bad = CUBE_I.copy(); bad[-1] = 999; I = b.acc(bad, "SCALAR", 5123)
b.bv.append({"buffer": 0, "byteOffset": 0, "byteLength": 10}); js = {"scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
 "meshes": [{"primitives": [{"attributes": {"POSITION": P}, "indices": I, "material": 0}]}], "materials": [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}],
 "textures": [{"source": 0}], "images": [{"bufferView": len(b.bv) - 1, "mimeType": "image/png"}]}
write(f"{T}/broken.glb", js, b); m = mi.load_model(f"{T}/broken.glb")
check("broken: loads, drops bad tris/NaN, corrupt texture -> flat colour, reports it", mi.tri_count(m) > 0 and not mi.validate(m) and m.materials[0]["image"] is None and len(m.report) >= 3, m.report)
try: open(f"{T}/nobin.gltf", "w").write(json.dumps({"asset": {"version": "2.0"}, "buffers": [{"uri": "missing.bin", "byteLength": 9}], "bufferViews": [{"buffer": 0, "byteLength": 9}], "accessors": [{"bufferView": 0, "componentType": 5126, "count": 1, "type": "VEC3"}], "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}], "nodes": [{"mesh": 0}]})); m = mi.load_model(f"{T}/nobin.gltf"); check("missing .bin: no crash, reported", not m.parts and any("unreadable" in r or "NO usable" in r for r in m.report))
except Exception as e: check("missing .bin: no crash", False, repr(e))
open(f"{T}/trunc.glb", "wb").write(open(f"{T}/soup.glb", "rb").read()[:60])
try: mi.load_model(f"{T}/trunc.glb"); check("truncated glb raises clear error", False)
except Exception as e: check("truncated glb raises clear error (not silent)", True)
try: mi.load_model(f"{T}/x.fbx"); check("unsupported format message", False)
except ValueError as e: check("unsupported format message", "unsupported" in str(e))
except Exception: check("unsupported format message", False)

# 5 -- OBJ: n-gon quad, negative indices, 2 materials w/ texture, no vt on 2nd group, no normals
Image.new("RGB", (4, 4), (10, 200, 10)).save(f"{T}/tex.png")
open(f"{T}/m.mtl", "w").write("newmtl red\nKd 1 0 0\nnewmtl green\nKd 0 1 0\nmap_Kd tex.png\n")
open(f"{T}/q.obj", "w").write("mtllib m.mtl\nv 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nv 0 0 1\nv 1 0 1\nvt 0 0\nvt 1 0\nvt 1 1\nvt 0 1\n"
  "usemtl green\nf 1/1 2/2 3/3 4/4\nusemtl red\nf -6 -5 -2\nf 1 2 6 5\n")
m = mi.load_model(f"{T}/q.obj")
check("obj: quad->2 tris, negative idx ok, 5 tris total", mi.tri_count(m) == 5, mi.tri_count(m))
check("obj: textured material loaded, other flat", sum(x["image"] is not None for x in m.materials) == 1)
m2 = mi.stud_uvs(mi.load_model(f"{T}/q.obj"), 0.245, 16)
check("obj: missing normals/UVs repaired & valid", not mi.validate(m), mi.validate(m))

# 6 -- real vault assets + kit round trip (existing functionality intact)
V = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
tot = 0
for f in sorted(os.listdir(f"{V}/parts")):
    if f.endswith(".glb"):
        m = mi.load_model(f"{V}/parts/{f}"); tot += 1
        if mi.validate(m) or not mi.tri_count(m): check("vault part " + f, False, mi.validate(m))
check(f"all {tot} vault parts load clean", True)
mf = json.load(open(f"{V}/parts/parts_manifest.json")); bad = [k for k, v in mf.items() if mi.tri_count(mi.load_model(f"{V}/parts/{k}.glb")) != v["triangles"]]
check("tri counts match parts_manifest.json", not bad, bad)
k = mi.load_model(f"{V}/../MODELTEMPLATES-DONOTCOPYUNLESSTOLD/base_kraken.glb")
check("kraken template: 8000 tris, skinned, 3 anims, weights valid", mi.tri_count(k) == 8000 and k.skinned and len(k.animations) == 3 and not mi.validate(k), mi.validate(k))
import animal_parts_kit as ak
js, bn, ms = ak.read_glb(f"{V}/parts/horn_ram.glb"); check("kit.read_glb still works (legacy API)", len(ms) == 2 and ms[0]["idx"].shape[1] == 3)
o = tempfile.mkdtemp(); mf2 = ak.build(o); a = open(f"{o}/horn_ram.glb", "rb").read(); b2 = open(f"{V}/parts/horn_ram.glb", "rb").read()
check("kit.build() still regenerates parts (same tri counts)", all(mf2[x]["triangles"] == mf[x]["triangles"] for x in mf), "")
# round-trip an imported foreign mesh through the kit writer and back
m = mi.load_model(f"{T}/hier.glb"); mi.normalize(m, height=1.0); ak.write_glb(f"{T}/rt.glb", "rt", [("rt", mi.merge(m), (0, 0, 0))], (.8, .5, .5), {})
r = mi.load_model(f"{T}/rt.glb"); check("imported model -> kit write_glb -> re-import round trip", mi.tri_count(r) == mi.tri_count(m) and not mi.validate(r))
print("\nFAILED: " + ", ".join(fails) if fails else "\nALL PASSED"); sys.exit(1 if fails else 0)
