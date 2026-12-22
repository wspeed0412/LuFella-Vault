"""skin_check.py - CPU-skin a GLB (linear blend skinning) at clip frames and check the posed mesh.
python3 studio_tools/skin_check.py VAULT_DIR pet.glb poses.png
Checks Move at 12 phases, Roar at 10, Idle at .3. Prints {clip@phase: max separation of vertices that share a rest position}
(must be 0.0 = no torn seams) and "min y per pose" (lowest point; keep >= -0.03). Saves a 3/4 render strip of the poses.
qa_all.py runs this for you."""
import sys, os, json, numpy as np
V = sys.argv[1]; sys.path.insert(0, os.path.join(V, "studio_tools"))
import glbio, quick_render
path, outpng = sys.argv[2], sys.argv[3]
g, b = glbio.read_glb(path); acc = lambda i: np.asarray(glbio.accessor(g, b, i), float)
skin = g["skins"][0]; joints = skin["joints"]; IBM = acc(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
par = {}
for i, n in enumerate(g["nodes"]):
    for c in n.get("children", []): par[c] = i
def qm(q):
    x, y, z, w = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def pose(anim, f):
    T = {j: dict(t=np.array(g["nodes"][j].get("translation", [0, 0, 0]), float), r=[0, 0, 0, 1], s=1.0) for j in joints}
    for ch in anim["channels"]:
        s = anim["samplers"][ch["sampler"]]; out = acc(s["output"]); k = min(int(f*(len(out)-1)), len(out)-1); n = ch["target"]["node"]; p = ch["target"]["path"]
        if p == "translation": T[n]["t"] = out[k]
        elif p == "rotation": T[n]["r"] = out[k]
        else: T[n]["s"] = out[k][0]
    Wm = {}
    def world(j):
        if j in Wm: return Wm[j]
        L = np.eye(4); L[:3, :3] = qm(T[j]["r"])*T[j]["s"]; L[:3, 3] = T[j]["t"]
        Wm[j] = (world(par[j]) @ L) if par.get(j) in T else L; return Wm[j]
    return np.array([world(j) @ IBM[i] for i, j in enumerate(joints)])
prim_meshes = glbio.read_meshes(path)
prims = g["meshes"][0]["primitives"]
J = [acc(p["attributes"]["JOINTS_0"]).astype(int) for p in prims]; Wt = [acc(p["attributes"]["WEIGHTS_0"]) for p in prims]
anims = {a["name"]: a for a in g["animations"]}
views = {}; worst = {}
for name, f in [("Move", k/12) for k in range(12)] + [("Roar", k/10) for k in range(10)] + [("Idle", .3)]:
    Mx = pose(anims[name], f); ms = []
    for m, j, w in zip(prim_meshes, J, Wt):
        S = np.einsum("nk,nkab->nab", w, Mx[j]); p = np.einsum("nab,nb->na", S[:, :3, :3], m["pos"]) + S[:, :3, 3]
        n = np.einsum("nab,nb->na", S[:, :3, :3], m["nrm"]); mm = dict(m); mm["pos"] = p; mm["nrm"] = n/np.linalg.norm(n, axis=1, keepdims=True); ms.append(mm)
    # seam check: vertices sharing a rest position must stay together
    allr = np.vstack([m["pos"] for m in prim_meshes]); allp = np.vstack([m["pos"] for m in ms])
    _, inv = np.unique(np.round(allr, 4), axis=0, return_inverse=True); inv = inv.reshape(-1)
    c = np.zeros((inv.max()+1, 3)); np.add.at(c, inv, allp); cnt = np.bincount(inv); c /= cnt[:, None]
    worst["%s@%.2f" % (name, f)] = float(np.linalg.norm(allp - c[inv], axis=1).max()); views["%s %.2f" % (name, f)] = ms
print({k: round(v, 4) for k, v in worst.items()}, "min y per pose:", {k: round(float(np.vstack([m["pos"] for m in v])[:, 1].min()), 3) for k, v in views.items()})
from PIL import Image
ims = [quick_render.render(v, 380, views={"3/4": (35, 10)}) for v in views.values()]
W_ = sum(i.width for i in ims); out = Image.new("RGB", (W_, ims[0].height)); x = 0
for i in ims: out.paste(i, (x, 0)); x += i.width
out.save(outpng)
