"""Minimal GLB writer: meshes with POSITION/NORMAL/TEXCOORD_0 (+JOINTS_0/WEIGHTS_0), one atlas texture, materials,
optional skin + animations, optional extra (mesh, parent_joint) attachments."""
import json, struct, numpy as np
def write(path, prims, materials, png_bytes, bones=None, clips=None, attach=None, name="Character", samplers=None):
    bin_ = bytearray(); views, accs = [], []
    def view(b, target=None):
        views.append(dict(buffer=0, byteOffset=len(bin_), byteLength=len(b), **({"target": target} if target else {})))
        bin_.extend(b + b"\0"*(-len(b) % 4)); return len(views) - 1
    def acc(arr, typ, ctype=5126, target=34962, mm=False):
        a = dict(bufferView=view(arr.tobytes(), target), componentType=ctype, count=len(arr), type=typ)
        if mm: a["min"] = np.asarray(arr).min(0).reshape(-1).tolist(); a["max"] = np.asarray(arr).max(0).reshape(-1).tolist()
        accs.append(a); return len(accs) - 1
    images = []; textures = []
    for i, pb in enumerate(png_bytes):
        images.append(dict(bufferView=view(pb), mimeType="image/png")); textures.append(dict(source=i, sampler=0 if not samplers else samplers[i]))
    meshes = {}
    for p in prims:
        at = dict(POSITION=acc(p["V"].astype(np.float32), "VEC3", mm=True), NORMAL=acc(p["N"].astype(np.float32), "VEC3"))
        if p.get("UV") is not None: at["TEXCOORD_0"] = acc(p["UV"].astype(np.float32), "VEC2")
        if p.get("J") is not None:
            at["JOINTS_0"] = acc(p["J"].astype(np.uint16), "VEC4", ctype=5123); at["WEIGHTS_0"] = acc(p["W"].astype(np.float32), "VEC4")
        pr = dict(attributes=at, indices=acc(p["F"].astype(np.uint32).reshape(-1), "SCALAR", ctype=5125, target=34963), material=p["mat"])
        meshes.setdefault(p["mesh"], []).append(pr)
    mesh_list = [dict(name=k, primitives=v) for k, v in meshes.items()]
    nodes = [dict(name=name, children=[])]
    skinned = bones is not None
    for mi, m in enumerate(mesh_list):
        nodes.append(dict(name=m["name"], mesh=mi, **({"skin": 0} if skinned and m["name"] not in (attach or {}) else {}))); nodes[0]["children"].append(len(nodes) - 1)
    g = dict(asset=dict(version="2.0", generator="LuFellasVault make_anime_character"), scene=0, scenes=[dict(nodes=[0])], nodes=nodes,
             meshes=mesh_list, materials=materials, images=images, textures=textures,
             samplers=[dict(magFilter=9728, minFilter=9728, wrapS=33071, wrapT=33071), dict(magFilter=9729, minFilter=9729, wrapS=33071, wrapT=33071)])
    if skinned:
        base = len(nodes); W = np.array([b[2] for b in bones], float); kids = {i: [] for i in range(len(bones))}
        for i, (nm, par, pos) in enumerate(bones):
            loc = W[i] - (W[par] if par >= 0 else 0); nodes.append(dict(name=nm, translation=[float(x) for x in loc]))
            if par >= 0: kids[par].append(base + i)
        for i, k in kids.items():
            if k: nodes[base + i]["children"] = k
        roots = [base + i for i, b in enumerate(bones) if b[1] < 0]; nodes[0]["children"] += roots
        ibm = np.array([[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -w[0], -w[1], -w[2], 1] for w in W], np.float32)
        g["skins"] = [dict(joints=list(range(base, base + len(bones))), inverseBindMatrices=acc(ibm, "MAT4", target=None), skeleton=roots[0])]
        for mname, joint in (attach or {}).items():          # rigid attachment: mesh node re-parented under a joint (bind = rest pose)
            ni = [i for i, n in enumerate(nodes) if n.get("name") == mname][0]; nodes[0]["children"].remove(ni)
            jn = base + joint; nodes[jn].setdefault("children", []).append(ni); nodes[ni]["translation"] = [float(-x) for x in W[joint]]
        if clips:
            g["animations"] = []
            for cname, c in clips.items():
                t = (np.arange(c["n"])/c["fps"]).astype(np.float32); ti = acc(t, "SCALAR", target=None, mm=True); sm, ch = [], []
                for bi, tpath, vals in c["tracks"]:
                    v = np.asarray(vals, np.float32); sm.append(dict(input=ti, output=acc(v, "VEC4" if tpath == "rotation" else "VEC3", target=None), interpolation="LINEAR"))
                    ch.append(dict(sampler=len(sm) - 1, target=dict(node=base + bi, path=tpath)))
                g["animations"].append(dict(name=cname, samplers=sm, channels=ch))
    g["accessors"] = accs; g["bufferViews"] = views; g["buffers"] = [dict(byteLength=len(bin_))]
    js = json.dumps(g, separators=(",", ":")).encode(); js += b" "*(-len(js) % 4)
    print("glbw: json", len(js), "bin", len(bin_), "->", path)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js); f.write(struct.pack("<II", len(bin_), 0x004E4942)); f.write(bin_)
    import os; print("glbw: wrote", os.path.getsize(path))
