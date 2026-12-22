#!/usr/bin/env python3
"""visibility_audit.py - find triangles that are NEVER visible (buried inside other parts), from 26 directions, in the rest
pose AND in posed clip frames, and optionally cull them to free triangle budget ("spend triangles on the silhouette").
python3 studio_tools/visibility_audit.py VAULT_DIR pet.glb [--res 320] [--cull out.glb] [--poses Move@.25,Move@.75,Roar@.55,Idle@.3]
Prints total / visible / hidden triangles per primitive. --cull writes a copy whose index buffers drop the hidden triangles
(vertices, skin, clips and materials untouched). Always run qa_all.py and a clean render on the culled file afterwards.
Hidden = no pixel in any of 26 views x (rest + poses) at --res; thin/tiny visible triangles can be missed at low res, so the
default 320 is conservative only together with the qa + render check."""
import sys, os, math, argparse, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("vault"); ap.add_argument("glb"); ap.add_argument("--res", type=int, default=320)
ap.add_argument("--cull"); ap.add_argument("--poses", default="Move@.25,Move@.75,Roar@.55,Idle@.3"); a = ap.parse_args()
sys.path.insert(0, os.path.join(os.path.abspath(a.vault), "studio_tools")); import glbio

g, b = glbio.read_glb(a.glb); acc = lambda i: np.asarray(glbio.accessor(g, b, i), float)
prims = g["meshes"][0]["primitives"]
P0 = [acc(p["attributes"]["POSITION"]) for p in prims]; IDX = [acc(p["indices"]).astype(int).reshape(-1, 3) for p in prims]
J = [acc(p["attributes"]["JOINTS_0"]).astype(int) for p in prims]; WT = [acc(p["attributes"]["WEIGHTS_0"]) for p in prims]

# ---- CPU skinning (same maths as skin_check.py)
skin = g["skins"][0]; joints = skin["joints"]; IBM = acc(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
par = {c: i for i, n in enumerate(g["nodes"]) for c in n.get("children", [])}
def qm(q):
    x, y, z, w = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
anims = {an["name"]: an for an in g.get("animations", [])}
def posed(name, f):
    an = anims[name]; T = {j: dict(t=np.array(g["nodes"][j].get("translation", [0, 0, 0]), float), r=[0, 0, 0, 1], s=1.0) for j in joints}
    for ch in an["channels"]:
        s = an["samplers"][ch["sampler"]]; out = acc(s["output"]); k = min(int(f*(len(out)-1)), len(out)-1); n = ch["target"]["node"]; pth = ch["target"]["path"]
        if pth == "translation": T[n]["t"] = out[k]
        elif pth == "rotation": T[n]["r"] = out[k]
        else: T[n]["s"] = out[k][0]
    Wm = {}
    def world(j):
        if j in Wm: return Wm[j]
        L = np.eye(4); L[:3, :3] = qm(T[j]["r"])*T[j]["s"]; L[:3, 3] = T[j]["t"]
        Wm[j] = (world(par[j]) @ L) if par.get(j) in T else L; return Wm[j]
    Mx = np.array([world(j) @ IBM[i] for i, j in enumerate(joints)]); out = []
    for p, j, w in zip(P0, J, WT):
        S = np.einsum("nk,nkab->nab", w, Mx[j]); out.append(np.einsum("nab,nb->na", S[:, :3, :3], p) + S[:, :3, 3])
    return out

# ---- 26 view directions (cube faces, edges, corners)
DIRS = [np.array(d, float)/np.linalg.norm(d) for d in
        [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)]]

def id_buffer(pos_list, d, res):
    """Orthographic ID raster looking along -d. Returns the set of (prim, tri) ids that own at least one pixel."""
    up = np.array([0, 1, 0.]) if abs(d[1]) < .9 else np.array([1, 0, 0.]); xa = np.cross(up, d); xa /= np.linalg.norm(xa); ya = np.cross(d, xa)
    allp = np.vstack(pos_list); c = (allp.min(0)+allp.max(0))/2; ext = np.linalg.norm(allp.max(0)-allp.min(0))*.52
    zb = np.full((res, res), -1e9); ib = np.full((res, res), -1, np.int64); base = 0; offs = []
    for p, idx in zip(pos_list, IDX):
        q = p - c; sx = (q @ xa / ext * .5 + .5) * res; sy = (.5 - q @ ya / ext * .5) * res; z = q @ d
        for t_i, t in enumerate(idx):
            x, y = sx[t], sy[t]; x0, x1 = int(max(math.floor(x.min()), 0)), int(min(math.ceil(x.max()), res-1)); y0, y1 = int(max(math.floor(y.min()), 0)), int(min(math.ceil(y.max()), res-1))
            if x1 < x0 or y1 < y0: continue
            den = (y[1]-y[2])*(x[0]-x[2]) + (x[2]-x[1])*(y[0]-y[2])
            if abs(den) < 1e-12: continue
            gx, gy = np.meshgrid(np.arange(x0, x1+1)+.5, np.arange(y0, y1+1)+.5)
            w0 = ((y[1]-y[2])*(gx-x[2]) + (x[2]-x[1])*(gy-y[2]))/den; w1 = ((y[2]-y[0])*(gx-x[2]) + (x[0]-x[2])*(gy-y[2]))/den; w2 = 1-w0-w1
            m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not m.any(): continue
            zz = w0*z[t[0]] + w1*z[t[1]] + w2*z[t[2]]; sub = zb[y0:y1+1, x0:x1+1]; win = m & (zz > sub)
            sub[win] = zz[win]; ib[y0:y1+1, x0:x1+1][win] = base + t_i
        offs.append(base); base += len(idx)
    return set(np.unique(ib[ib >= 0]).tolist())

poses = [("rest", P0)]
for spec in [s for s in a.poses.split(",") if s]:
    n, f = spec.split("@")
    if n in anims: poses.append((spec, posed(n, float(f))))
vis = set()
for name, pl in poses:
    for d in DIRS: vis |= id_buffer(pl, d, a.res)
starts = np.cumsum([0] + [len(i) for i in IDX]); total = int(starts[-1]); hidden_total = 0; keep = []
for k, p in enumerate(prims):
    ids = np.arange(starts[k], starts[k+1]); kv = np.array([i in vis for i in ids]); keep.append(kv)
    mat = g["materials"][p["material"]]["name"]; hid = int((~kv).sum()); hidden_total += hid
    print("prim %d (%s): %d tris, visible %d, hidden %d (%.1f%%)" % (k, mat, len(ids), kv.sum(), hid, 100*hid/max(len(ids), 1)))
print("TOTAL %d tris, hidden %d (%.1f%%) over %d views x %d poses at %dpx" % (total, hidden_total, 100*hidden_total/total, len(DIRS), len(poses), a.res))
if a.cull:
    bb = bytearray(b)
    for k, p in enumerate(prims):
        new = IDX[k][keep[k]].astype(np.uint32).reshape(-1); raw = new.tobytes(); pad = (-len(bb)) % 4; bb.extend(b"\0"*pad)
        g["bufferViews"].append(dict(buffer=0, byteOffset=len(bb), byteLength=len(raw), target=34963)); bb.extend(raw)
        g["accessors"].append(dict(bufferView=len(g["bufferViews"])-1, componentType=5125, count=int(len(new)), type="SCALAR")); p["indices"] = len(g["accessors"])-1
    glbio.save_glb(a.cull, g, bytes(bb)); print("wrote", a.cull, "tris", total-hidden_total)
