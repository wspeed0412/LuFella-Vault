#!/usr/bin/env python3
"""glbio.py - write a styled static GLB from polish.py meshes, and read any GLB back (numpy only).

write_glb(path, [(mesh, "studs"), (eye_mesh, "eye"), (wing_mesh, "wing")], tex="textures/studs.png")
One node, one glTF mesh, one primitive per material (<= 4 materials: studs, eye, wing, glow).
The rig step (pygltflib) then adds the skin + animations to this same single mesh.
Stud material = studs texture x COLOR_0 (linear) so base colours come from vertex colours and the studs keep
their light face / grey bevel tinted to that colour.
"""
import json, struct, os, sys
import numpy as np

MATERIALS = {
    "studs": dict(textured=True, rough=0.55, metal=0.0, double=False),
    "eye":   dict(rough=0.06, metal=0.0, emissive=(0.05, 0.04, 0.02), double=False),
    "wing":  dict(rough=0.3, metal=0.0, alpha=0.72, emissive=(0.12, 0.2, 0.22), double=True),
    "glow":  dict(rough=0.4, metal=0.0, emissive=(1.0, 0.95, 0.8), double=True),
    "flat":  dict(rough=0.6, metal=0.0, double=False),
}

def _pad(b, ch=b"\x00"): return b + ch * (-len(b) % 4)

def write_glb(path, parts, tex=None, name="Pet"):
    bin_ = bytearray(); views = []; acc = []; prims = []; mats = []; mat_ids = {}
    def add(arr, target=None):
        data = _pad(arr.tobytes()); views.append(dict(buffer=0, byteOffset=len(bin_), byteLength=arr.nbytes, **({"target": target} if target else {})))
        bin_.extend(data); return len(views) - 1
    def accessor(arr, ctype, typ, target=None, minmax=False):
        v = add(arr, target); a = dict(bufferView=v, componentType=ctype, count=int(len(arr)), type=typ)
        if minmax: a["min"] = arr.min(0).tolist(); a["max"] = arr.max(0).tolist()
        acc.append(a); return len(acc) - 1
    images = []; textures = []; samplers = []
    if tex and os.path.exists(tex):
        raw = open(tex, "rb").read(); v = add(np.frombuffer(raw, np.uint8))
        images.append(dict(bufferView=v, mimeType="image/png")); samplers.append(dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497))
        textures.append(dict(source=0, sampler=0))
    for m, mname in parts:
        spec = MATERIALS[mname]
        if mname not in mat_ids:
            mt = dict(name=mname, pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, spec.get("alpha", 1.0)],
                      metallicFactor=spec["metal"], roughnessFactor=spec["rough"]), doubleSided=spec["double"])
            if spec.get("textured") and textures: mt["pbrMetallicRoughness"]["baseColorTexture"] = dict(index=0)
            if "emissive" in spec: mt["emissiveFactor"] = list(spec["emissive"])
            if "alpha" in spec: mt["alphaMode"] = "BLEND"
            mat_ids[mname] = len(mats); mats.append(mt)
        pos = np.asarray(m["pos"], np.float32); nrm = np.asarray(m["nrm"], np.float32); uv = np.asarray(m["uv"], np.float32)
        idx = np.asarray(m["idx"], np.uint32).reshape(-1)
        attrs = dict(POSITION=accessor(pos, 5126, "VEC3", 34962, True), NORMAL=accessor(nrm, 5126, "VEC3", 34962),
                     TEXCOORD_0=accessor(uv, 5126, "VEC2", 34962))
        if "col" in m: attrs["COLOR_0"] = accessor(np.clip(np.asarray(m["col"], np.float32), 0, 1), 5126, "VEC4", 34962)
        if "joints" in m:
            attrs["JOINTS_0"] = accessor(np.asarray(m["joints"], np.uint16), 5123, "VEC4", 34962)
            attrs["WEIGHTS_0"] = accessor(np.asarray(m["weights"], np.float32), 5126, "VEC4", 34962)
        prims.append(dict(attributes=attrs, indices=accessor(idx, 5125, "SCALAR", 34963), material=mat_ids[mname], mode=4))
    g = dict(asset=dict(version="2.0", generator="LuFellasVault update 1"), scene=0, scenes=[dict(nodes=[0])],
             nodes=[dict(name=name, mesh=0)], meshes=[dict(name=name, primitives=prims)], materials=mats,
             accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(bin_))])
    if images: g.update(images=images, textures=textures, samplers=samplers)
    js = _pad(json.dumps(g, separators=(",", ":")).encode(), b" "); body = _pad(bytes(bin_))
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(body)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js); f.write(struct.pack("<II", len(body), 0x004E4942) + body)
    return dict(path=path, tris=int(sum(len(m["idx"]) for m, _ in parts)), bytes=os.path.getsize(path))

def save_glb(path, g, bin_):
    js = _pad(json.dumps(g, separators=(",", ":")).encode(), b" "); body = _pad(bytes(bin_)); g["buffers"][0]["byteLength"] = len(body)
    js = _pad(json.dumps(g, separators=(",", ":")).encode(), b" ")
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(body)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js); f.write(struct.pack("<II", len(body), 0x004E4942) + body)

_CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
_N = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}

def read_glb(path):
    """-> (json, bin bytes). Use `accessor(g, b, i)` for any accessor as a numpy array."""
    d = open(path, "rb").read(); assert d[:4] == b"glTF", "not a GLB"
    assert struct.unpack_from("<II", d, 4) == (2, len(d)), "bad GLB header (need version 2, then total length)"
    ln = struct.unpack_from("<I", d, 12)[0]; g = json.loads(d[20:20 + ln]); off = 20 + ln; b = b""
    while off < len(d):
        cl, ct = struct.unpack_from("<II", d, off)
        if ct == 0x004E4942: b = d[off + 8:off + 8 + cl]
        off += 8 + cl
    return g, b

def accessor(g, b, i):
    a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; dt = np.dtype(_CT[a["componentType"]]); n = _N[a["type"]]
    stride = v.get("byteStride", dt.itemsize * n); base = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    if stride == dt.itemsize * n:
        r = np.frombuffer(b, dt, a["count"] * n, base).reshape(a["count"], n)
    else:
        r = np.stack([np.frombuffer(b, dt, n, base + k * stride) for k in range(a["count"])])
    return r.copy() if n > 1 else r.reshape(-1).copy()

def read_meshes(path):
    """Static read for render/checks: list of dict(pos, nrm, idx, col, mat) per primitive (bind pose, no skinning)."""
    g, b = read_glb(path); out = []
    for me in g.get("meshes", []):
        for p in me["primitives"]:
            at = p["attributes"]; pos = accessor(g, b, at["POSITION"]).astype(float)
            idx = accessor(g, b, p["indices"]).reshape(-1, 3).astype(int) if "indices" in p else np.arange(len(pos)).reshape(-1, 3)
            nrm = accessor(g, b, at["NORMAL"]).astype(float) if "NORMAL" in at else np.zeros_like(pos)
            col = accessor(g, b, at["COLOR_0"]).astype(float) if "COLOR_0" in at else np.ones((len(pos), 4))
            if col.shape[1] == 3: col = np.c_[col, np.ones(len(col))]
            out.append(dict(pos=pos, nrm=nrm, idx=idx, col=col, mat=g["materials"][p["material"]]["name"] if "material" in p else ""))
    return out
