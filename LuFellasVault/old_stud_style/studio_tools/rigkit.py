#!/usr/bin/env python3
"""rigkit.py - add ONE skin + bone nodes + animation clips to a GLB written by glbio.write_glb (numpy only, no pygltflib).
Meshes must already carry m["joints"] (N,4) / m["weights"] (N,4) (see examples/make_deer.py for position+part weights).

  bones = [(name, parent_index_or_-1, (x,y,z) world rest position), ...]   # identity rest rotations
  clips = {"Idle": dict(fps=30, n=97, tracks=[(bone_index, "rotation"|"translation"|"scale", values(n,4|3)), ...])}
  add_rig("in.glb", "out.glb", bones, clips)
Translation tracks hold the full LOCAL translation (rest local + delta). Loop clips: make value[0] == value[-1].
"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbio import read_glb, save_glb, _pad

def add_rig(src, dst, bones, clips):
    g, b = read_glb(src); b = bytearray(b)
    def acc(arr, ctype, typ, minmax=False):
        data = _pad(arr.tobytes()); g["bufferViews"].append(dict(buffer=0, byteOffset=len(b), byteLength=arr.nbytes)); b.extend(data)
        a = dict(bufferView=len(g["bufferViews"]) - 1, componentType=ctype, count=int(len(arr)), type=typ)
        if minmax: a["min"] = [float(arr.min())]; a["max"] = [float(arr.max())]
        g["accessors"].append(a); return len(g["accessors"]) - 1
    base = len(g["nodes"]); W = np.array([bn[2] for bn in bones], float); kids = {i: [] for i in range(len(bones))}
    for i, (nm, par, pos) in enumerate(bones):
        loc = W[i] - (W[par] if par >= 0 else 0)
        g["nodes"].append(dict(name=nm, translation=[float(x) for x in loc]))
        if par >= 0: kids[par].append(base + i)
    for i, k in kids.items():
        if k: g["nodes"][base + i]["children"] = k
    ibm = np.zeros((len(bones), 16), np.float32)
    for i in range(len(bones)): ibm[i] = np.eye(4).T.reshape(-1) if False else np.array([1,0,0,0, 0,1,0,0, 0,0,1,0, -W[i][0],-W[i][1],-W[i][2],1])
    g["skins"] = [dict(joints=list(range(base, base + len(bones))), inverseBindMatrices=acc(ibm, 5126, "MAT4"), skeleton=base)]
    g["nodes"][0]["skin"] = 0; g["scenes"][0]["nodes"] = [0, base]
    g["animations"] = []
    for name, c in clips.items():
        t = (np.arange(c["n"]) / c["fps"]).astype(np.float32); ti = acc(t, 5126, "SCALAR", True); sm = []; ch = []
        for bi, path, vals in c["tracks"]:
            v = np.asarray(vals, np.float32); sm.append(dict(input=ti, output=acc(v, 5126, "VEC4" if path == "rotation" else "VEC3"), interpolation="LINEAR"))
            ch.append(dict(sampler=len(sm) - 1, target=dict(node=base + bi, path=path)))
        g["animations"].append(dict(name=name, samplers=sm, channels=ch))
    save_glb(dst, g, b); return dict(path=dst, bones=len(bones), clips=list(clips))
