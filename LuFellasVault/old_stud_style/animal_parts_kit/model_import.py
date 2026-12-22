#!/usr/bin/env python3
"""Robust model importer for the pet vault (numpy only; Pillow optional for texture checks).

load_model(path) -> Model   reads .glb / .gltf (embedded, data-URI or external .bin) and .obj (+.mtl)
Model.parts: list of Part(name, pos, nrm, uv, idx, mat, joints, weights)  -- all node transforms baked in,
             every primitive kept, triangles only, float arrays, indices (n,3).
Model.materials: list of dict(name, color(rgba), image(bytes|None), double_sided)
Model.report: list of warnings/fixes applied (never silent).
normalize(model, height=None, ground=True, center=True, up="Y", forward="Z") -> fixes scale/orientation.
validate(model) -> list of problems.   merge(model) -> one mesh dict like animal_parts_kit.join().
Fallbacks: missing normals -> smooth normals, missing UVs -> box projection, bad/degenerate tris dropped,
unsupported primitive modes (points/lines) skipped with a warning, broken texture -> flat colour.
"""
import numpy as np, json, struct, os, base64, re, math
from dataclasses import dataclass, field

CT = {5120: "i1", 5121: "u1", 5122: "i2", 5123: "u2", 5125: "u4", 5126: "f4"}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}

@dataclass
class Part:
    name: str; pos: np.ndarray; idx: np.ndarray; nrm: np.ndarray = None; uv: np.ndarray = None
    mat: int = 0; joints: np.ndarray = None; weights: np.ndarray = None

@dataclass
class Model:
    parts: list; materials: list; report: list = field(default_factory=list)
    skinned: bool = False; animations: list = field(default_factory=list); source: str = ""

# ------------------------------------------------------------------ glTF
def _split_glb(b):
    if len(b) < 20 or b[:4] != b"glTF": raise ValueError("not a GLB (bad magic)")
    ln = min(struct.unpack("<I", b[8:12])[0], len(b)); o = 12; js = bn = None
    while o + 8 <= ln:
        cl, ct = struct.unpack("<II", b[o:o+8]); d = b[o+8:o+8+cl]
        if ct == 0x4E4F534A: js = json.loads(d.decode("utf-8").rstrip("\x00 "))
        elif ct == 0x004E4942 and bn is None: bn = d
        o += 8 + ((cl + 3) & ~3)
    if js is None: raise ValueError("GLB has no JSON chunk")
    return js, bn

def _uri(u, base):
    if u.startswith("data:"): return base64.b64decode(u.split(",", 1)[1])
    from urllib.parse import unquote
    with open(os.path.join(base, unquote(u)), "rb") as f: return f.read()

class _G:
    def __init__(s, js, glb_bin, base, rep):
        s.js, s.rep, s.base = js, rep, base; s.bufs = []
        for i, b in enumerate(js.get("buffers", [])):
            try:
                s.bufs.append(_uri(b["uri"], base) if "uri" in b else glb_bin)
            except Exception as e:
                s.bufs.append(None); rep.append(f"buffer {i} unreadable ({e}); geometry using it is skipped")
    def bview(s, i):
        v = s.js["bufferViews"][i]; b = s.bufs[v["buffer"]]
        if b is None: raise ValueError("buffer missing")
        o = v.get("byteOffset", 0); return b[o:o+v["byteLength"]], v.get("byteStride")
    def acc(s, i):
        a = s.js["accessors"][i]; dt = np.dtype("<" + CT[a["componentType"]]); n = NC[a["type"]]; cnt = a["count"]
        if "bufferView" in a:
            raw, stride = s.bview(a["bufferView"]); off = a.get("byteOffset", 0); es = dt.itemsize * n
            stride = stride or es
            if a["type"] in ("MAT2", "MAT3") or (n > 1 and dt.itemsize < 4 and es % 4):  # column padding
                pass
            need = off + stride * (cnt - 1) + es
            if need > len(raw): raise ValueError("accessor overruns buffer")
            if stride == es: out = np.frombuffer(raw, dt, cnt * n, off).reshape(cnt, n)
            else:
                out = np.ndarray((cnt, n), dt, raw, off, (stride, dt.itemsize))
            out = out.copy()
        else: out = np.zeros((cnt, n), dt)
        sp = a.get("sparse")
        if sp:
            ic = sp["indices"]; ib, _ = s.bview(ic["bufferView"]); idt = np.dtype("<" + CT[ic["componentType"]])
            ix = np.frombuffer(ib, idt, sp["count"], ic.get("byteOffset", 0))
            vb, _ = s.bview(sp["values"]["bufferView"])
            vv = np.frombuffer(vb, dt, sp["count"] * n, sp["values"].get("byteOffset", 0)).reshape(-1, n)
            out[ix.astype(int)] = vv
        if a.get("normalized") and dt.kind in "iu":
            m = {"i1": 127., "u1": 255., "i2": 32767., "u2": 65535.}[dt.str[1:]]
            out = np.maximum(out.astype(np.float64) / m, -1.0)
        return out

def _tri_indices(mode, idx):
    if mode == 4: n = len(idx) // 3 * 3; return idx[:n].reshape(-1, 3)
    if mode == 5:
        if len(idx) < 3: return np.zeros((0, 3), int)
        i = np.arange(len(idx) - 2); t = np.stack([idx[i], idx[i+1], idx[i+2]], 1)
        t[1::2] = t[1::2][:, [0, 2, 1]]; return t
    if mode == 6:
        if len(idx) < 3: return np.zeros((0, 3), int)
        i = np.arange(1, len(idx) - 1); return np.stack([np.full_like(i, idx[0]), idx[i], idx[i+1]], 1)
    return None

def _quat_mat(q):
    x, y, z, w = q; n = math.sqrt(x*x + y*y + z*z + w*w) or 1; x, y, z, w = x/n, y/n, z/n, w/n
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w), 0], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w), 0],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y), 0], [0, 0, 0, 1]])

def _local(nd):
    if "matrix" in nd: return np.array(nd["matrix"], float).reshape(4, 4).T
    T = np.eye(4); T[:3, 3] = nd.get("translation", [0, 0, 0])
    S = np.diag(list(nd.get("scale", [1, 1, 1])) + [1.0])
    return T @ _quat_mat(nd.get("rotation", [0, 0, 0, 1])) @ S

def _load_gltf(js, glb_bin, base, rep, path):
    g = _G(js, glb_bin, base, rep)
    ext = set(js.get("extensionsRequired", []))
    for e in ext & {"KHR_draco_mesh_compression", "EXT_meshopt_compression", "KHR_mesh_quantization"}:
        if e != "KHR_mesh_quantization":
            rep.append(f"required extension {e} is not supported - re-export without compression (affected meshes skipped)")
    mats = []
    for m in js.get("materials", []) or []:
        pbr = m.get("pbrMetallicRoughness", {}); img = None
        tex = pbr.get("baseColorTexture"); col = list(pbr.get("baseColorFactor", [1, 1, 1, 1]))
        sg = m.get("extensions", {}).get("KHR_materials_pbrSpecularGlossiness")
        if sg and not tex: tex = sg.get("diffuseTexture"); col = list(sg.get("diffuseFactor", col))
        if tex is not None:
            try:
                im = js["images"][js["textures"][tex["index"]]["source"]]
                img = g.bview(im["bufferView"])[0] if "bufferView" in im else _uri(im["uri"], base)
            except Exception as e:
                rep.append(f"material '{m.get('name','?')}': texture unreadable ({type(e).__name__}); using flat colour")
        mats.append(dict(name=m.get("name", "mat"), color=col, image=img, double_sided=m.get("doubleSided", False),
                         uvset=(tex or {}).get("texCoord", 0), uvxf=(tex or {}).get("extensions", {}).get("KHR_texture_transform")))
    mats.append(dict(name="default", color=[.8, .8, .8, 1], image=None, double_sided=False, uvset=0, uvxf=None))
    default_mat = len(mats) - 1

    # skins -> joint node ids (for remap check only; we keep JOINTS_0 raw)
    parts = []; skinned = False
    nodes = js.get("nodes", [])
    scenes = js.get("scenes", [])
    roots = scenes[js.get("scene", 0)]["nodes"] if scenes else None
    if roots is None:
        child = {c for n in nodes for c in n.get("children", [])}; roots = [i for i in range(len(nodes)) if i not in child]
    if not nodes and js.get("meshes"):
        nodes = [{"mesh": i} for i in range(len(js["meshes"]))]; roots = list(range(len(nodes)))
        rep.append("file has meshes but no nodes; instantiated every mesh at origin")
    seen = set()
    def walk(i, parent, depth=0):
        if i in seen or depth > 256 or i >= len(nodes): rep.append(f"node {i}: cycle/invalid reference skipped"); return
        seen.add(i); nd = nodes[i]; M = parent @ _local(nd)
        if "mesh" in nd: emit(nd, M)
        for c in nd.get("children", []): walk(c, M, depth + 1)
        seen.discard(i)
    def emit(nd, M):
        nonlocal skinned
        mesh = js["meshes"][nd["mesh"]]; sk = "skin" in nd
        for pi, p in enumerate(mesh.get("primitives", [])):
            nm = f"{nd.get('name', mesh.get('name', 'mesh'))}" + (f"_{pi}" if len(mesh["primitives"]) > 1 else "")
            try:
                at = p["attributes"]
                if "extensions" in p and "KHR_draco_mesh_compression" in p["extensions"]: raise ValueError("Draco-compressed")
                if "POSITION" not in at: raise ValueError("no POSITION")
                pos = g.acc(at["POSITION"]).astype(float)
                mode = p.get("mode", 4)
                idx = g.acc(p["indices"]).reshape(-1).astype(np.int64) if "indices" in p else np.arange(len(pos))
                tri = _tri_indices(mode, idx)
                if tri is None: rep.append(f"{nm}: primitive mode {mode} (points/lines) skipped"); continue
                if len(tri) and (tri.max() >= len(pos) or tri.min() < 0):
                    ok = (tri < len(pos)).all(1) & (tri >= 0).all(1); rep.append(f"{nm}: dropped {int((~ok).sum())} tris with out-of-range indices"); tri = tri[ok]
                nrm = g.acc(at["NORMAL"]).astype(float) if "NORMAL" in at else None
                m = mats[p["material"]] if "material" in p and p["material"] < len(mats) - 1 else mats[default_mat]
                uvk = f"TEXCOORD_{m.get('uvset', 0)}"
                uvk = uvk if uvk in at else ("TEXCOORD_0" if "TEXCOORD_0" in at else None)
                uv = g.acc(at[uvk]).astype(float) if uvk else None
                if uv is not None and m.get("uvxf"):
                    x = m["uvxf"]; o = np.array(x.get("offset", [0, 0])); sc = np.array(x.get("scale", [1, 1])); r = x.get("rotation", 0)
                    c, s_ = math.cos(r), math.sin(r); uv = (uv * sc) @ np.array([[c, -s_], [s_, c]]).T + o if r else uv * sc + o
                jn = wt = None
                if "JOINTS_0" in at and "WEIGHTS_0" in at and sk:
                    jn = g.acc(at["JOINTS_0"]).astype(np.int64); wt = g.acc(at["WEIGHTS_0"]).astype(float)
                    s = wt.sum(1, keepdims=True); bad = (s < 1e-6).reshape(-1)
                    if bad.any(): wt[bad] = [1, 0, 0, 0]; s = wt.sum(1, keepdims=True)
                    wt = wt / s; skinned = True
                # bake transform (rigid for skinned meshes would double-apply; skinned meshes ignore node transform per spec)
                if not sk:
                    A = M[:3, :3]; pos = pos @ A.T + M[:3, 3]
                    if nrm is not None:
                        nrm = nrm @ np.linalg.inv(A)   # inverse-transpose
                        l = np.linalg.norm(nrm, axis=1, keepdims=True); l[l < 1e-12] = 1; nrm = nrm / l
                    if np.linalg.det(A) < 0: tri = tri[:, [0, 2, 1]]   # mirrored node: keep winding outward
                parts.append(Part(nm, pos, tri, nrm, uv, p.get("material", default_mat) if "material" in p else default_mat, jn, wt))
            except Exception as e:
                rep.append(f"{nm}: skipped ({type(e).__name__}: {e})")
    for r in roots: walk(r, np.eye(4))
    anims = [a.get("name", f"anim{i}") for i, a in enumerate(js.get("animations", []))]
    return Model(parts, mats, rep, skinned, anims, path)

# ------------------------------------------------------------------ OBJ
def _load_obj(path, rep):
    base = os.path.dirname(path); V = []; VT = []; VN = []; mats = {}; matlist = []
    groups = {}   # (name, mat) -> list of face corner tuples
    cur_g, cur_m = "obj", None
    def getmat(n):
        if n not in mats: mats[n] = len(matlist); matlist.append(dict(name=n, color=[.8, .8, .8, 1], image=None, double_sided=False, uvset=0, uvxf=None))
        return mats[n]
    def mtl(fn):
        p = os.path.join(base, fn)
        if not os.path.exists(p): rep.append(f"mtllib {fn} not found; default material"); return
        cm = None
        for ln in open(p, errors="replace"):
            t = ln.split()
            if not t: continue
            k = t[0].lower()
            if k == "newmtl": cm = getmat(" ".join(t[1:]))
            elif cm is not None and k == "kd" and len(t) >= 4: matlist[cm]["color"] = [float(t[1]), float(t[2]), float(t[3]), 1.]
            elif cm is not None and k == "map_kd":
                tp = os.path.join(base, t[-1].replace("\\", "/"))
                if os.path.exists(tp): matlist[cm]["image"] = open(tp, "rb").read()
                else: rep.append(f"texture {t[-1]} missing; flat colour")
    for ln in open(path, errors="replace"):
        t = ln.split()
        if not t or t[0].startswith("#"): continue
        k = t[0]
        try:
            if k == "v": V.append([float(x) for x in t[1:4]])
            elif k == "vt": VT.append([float(t[1]), float(t[2]) if len(t) > 2 else 0.])
            elif k == "vn": VN.append([float(x) for x in t[1:4]])
            elif k in ("g", "o"): cur_g = " ".join(t[1:]) or "obj"
            elif k == "mtllib": mtl(" ".join(t[1:]))
            elif k == "usemtl": cur_m = getmat(" ".join(t[1:]))
            elif k == "f":
                cs = []
                for c in t[1:]:
                    s = c.split("/"); vi = int(s[0]); ti = int(s[1]) if len(s) > 1 and s[1] else 0; ni = int(s[2]) if len(s) > 2 and s[2] else 0
                    cs.append((vi - 1 if vi > 0 else len(V) + vi, (ti - 1 if ti > 0 else len(VT) + ti) if ti else -1, (ni - 1 if ni > 0 else len(VN) + ni) if ni else -1))
                if len(cs) >= 3: groups.setdefault((cur_g, cur_m), []).append(cs)
        except (ValueError, IndexError): rep.append(f"bad OBJ line skipped: {ln.strip()[:40]}")
    if not matlist or any(m is None for _, m in groups): getmat("default")
    V = np.array(V, float).reshape(-1, 3); VT = np.array(VT, float).reshape(-1, 2); VN = np.array(VN, float).reshape(-1, 3)
    parts = []
    for (gn, mi), faces in groups.items():
        remap = {}; P = []; T = []; N = []; tri = []; hasT = hasN = True
        def vid(c):
            if c not in remap:
                remap[c] = len(P)
                if c[0] >= len(V): raise IndexError
                P.append(V[c[0]]); hasT_ = 0 <= c[1] < len(VT); hasN_ = 0 <= c[2] < len(VN)
                T.append(VT[c[1]] if hasT_ else (0, 0)); N.append(VN[c[2]] if hasN_ else (0, 0, 0))
            return remap[c]
        for f in faces:
            try: ids = [vid(c) for c in f]
            except IndexError: rep.append(f"{gn}: face with bad vertex index dropped"); continue
            for i in range(1, len(ids) - 1): tri.append([ids[0], ids[i], ids[i+1]])   # fan-triangulate n-gons
        if not tri: continue
        P = np.array(P); T = np.array(T); N = np.array(N)
        hasT = any(0 <= c[1] < len(VT) for f in faces for c in f); hasN = any(0 <= c[2] < len(VN) for f in faces for c in f)
        parts.append(Part(gn, P, np.array(tri), N if hasN else None, T if hasT else None, mats.get(matlist[mi]["name"], 0) if mi is not None else getmat("default")))
    return Model(parts, matlist, rep, False, [], path)

# ------------------------------------------------------------------ public API
def load_model(path):
    rep = []; ext = os.path.splitext(path)[1].lower()
    if ext == ".obj": m = _load_obj(path, rep)
    elif ext in (".glb", ".gltf"):
        b = open(path, "rb").read()
        if b[:4] == b"glTF": js, bn = _split_glb(b)
        else: js, bn = json.loads(b.decode("utf-8-sig")), None
        m = _load_gltf(js, bn, os.path.dirname(os.path.abspath(path)), rep, path)
    else: raise ValueError(f"unsupported format '{ext}' (use .glb, .gltf or .obj; convert FBX/Blend/STL first)")
    clean(m)
    if not m.parts: rep.append("NO usable geometry found")
    return m

def smooth_normals(pos, idx):
    fn = np.cross(pos[idx[:, 1]] - pos[idx[:, 0]], pos[idx[:, 2]] - pos[idx[:, 0]])
    keys = np.round(pos / 1e-5).astype(np.int64); _, inv = np.unique(keys, axis=0, return_inverse=True); inv = inv.reshape(-1)
    acc = np.zeros((inv.max() + 1, 3))
    for k in range(3): np.add.at(acc, inv[idx[:, k]], fn)
    n = acc[inv]; l = np.linalg.norm(n, axis=1, keepdims=True); l[l < 1e-12] = 1; return n / l

def box_uv(pos, nrm, tile=None):
    """Fallback UVs: per-vertex dominant-axis projection. Default tile = this part's size, so UVs stay ~0..1 at any model scale."""
    if tile is None: tile = max(float((pos.max(0) - pos.min(0)).max()), 1e-9)
    a = np.abs(nrm); ax = a.argmax(1); uv = np.zeros((len(pos), 2))
    for k, (u, v) in enumerate(((1, 2), (0, 2), (0, 1))):
        s = ax == k; uv[s] = pos[s][:, [u, v]] / tile
    return uv

def clean(m):
    for p in m.parts:
        a, b, c = (p.pos[p.idx[:, i]] for i in range(3))
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        keep = (area > 1e-14) & (p.idx[:, 0] != p.idx[:, 1]) & (p.idx[:, 1] != p.idx[:, 2]) & (p.idx[:, 0] != p.idx[:, 2])
        if not keep.all(): m.report.append(f"{p.name}: removed {int((~keep).sum())} degenerate triangles"); p.idx = p.idx[keep]
        finite = np.isfinite(p.pos).all(1)
        if not finite.all():
            m.report.append(f"{p.name}: {int((~finite).sum())} NaN/inf vertices zeroed, their triangles dropped")
            p.idx = p.idx[finite[p.idx].all(1)]; p.pos = np.nan_to_num(p.pos)
        if p.nrm is None or not np.isfinite(p.nrm).all() or (np.linalg.norm(p.nrm, axis=1) < .5).mean() > .05:
            if p.nrm is not None: m.report.append(f"{p.name}: bad normals replaced")
            else: m.report.append(f"{p.name}: no normals - generated smooth normals")
            p.nrm = smooth_normals(p.pos, p.idx)
        if p.uv is None or len(p.uv) != len(p.pos) or not np.isfinite(p.uv).all():
            m.report.append(f"{p.name}: no/invalid UVs - generated box-projection UVs"); p.uv = box_uv(p.pos, p.nrm)
    for mt in m.materials:
        if mt["image"] is not None:
            try:
                from PIL import Image; import io; Image.open(io.BytesIO(mt["image"])).verify()
            except ImportError: pass
            except Exception: m.report.append(f"material '{mt['name']}': texture corrupt; flat colour"); mt["image"] = None

def stud_uvs(m, stud=0.245, grid=16):
    """Re-project UVs by world size so one texture cell = `stud` units (matches animal_parts_kit). Call after normalize()."""
    for p in m.parts: p.uv = box_uv(p.pos, p.nrm, tile=stud * grid)
    m.report.append(f"stud UVs applied (stud={stud}, grid={grid})"); return m

def bounds(m):
    P = np.vstack([p.pos for p in m.parts]); return P.min(0), P.max(0)

def normalize(m, height=None, ground=True, center=True, up="Y", forward="Z"):
    """Fix size / orientation. up/forward = the model's *current* up/forward axis ('+Y','-Z','Z',...). Output is +Y up, +Z forward.
    If up is 'auto' the tallest bbox extent after trying Y/Z is treated as up (Z-up CAD/Blender exports)."""
    if m.skinned and any(p.joints is not None for p in m.parts):
        m.report.append("skinned model: normalize() would desync the skeleton; apply the transform to the root node instead (skipped)"); return m
    def ax(s): s = s.upper(); sg = -1 if s.startswith("-") else 1; return "XYZ".index(s.strip("+-")), sg
    lo, hi = bounds(m); ext = hi - lo
    if up == "auto":
        up = "Z" if ext[2] > ext[1] * 1.5 and ext[2] > ext[0] * 1.2 else "Y"
        if up == "Z": m.report.append("auto-orientation: looks Z-up, rotated to Y-up")
    ui, us = ax(up); fi, fs = ax(forward)
    if ui == fi: fi = [i for i in range(3) if i != ui][-1]
    ri = 3 - ui - fi; R = np.zeros((3, 3))
    R[1, ui] = us; R[2, fi] = fs
    R[0, ri] = 1.0
    if np.linalg.det(R) < 0: R[0, ri] = -1.0   # keep a proper rotation (no mirroring)
    if not np.allclose(R, np.eye(3)):
        for p in m.parts:
            p.pos = p.pos @ R.T; p.nrm = p.nrm @ R.T
        m.report.append(f"re-oriented (up={up}, forward={forward}) -> +Y up, +Z forward")
    lo, hi = bounds(m); h = hi[1] - lo[1]
    if h < 1e-9: h = max(hi - lo)
    s = 1.0
    if height: s = height / h
    elif h > 1000 or h < 0.01: s = 2.0 / h; m.report.append(f"extreme scale (height {h:g}); rescaled to 2 units")
    shift = np.zeros(3)
    if center: shift[[0, 2]] = -(lo + hi)[[0, 2]] / 2 * s
    if ground: shift[1] = -lo[1] * s
    if s != 1.0 or shift.any():
        for p in m.parts: p.pos = p.pos * s + shift
        m.report.append(f"scaled x{s:.4g}, recentred, grounded" if ground else f"scaled x{s:.4g}")
    return m

def validate(m):
    out = []
    for p in m.parts:
        n = len(p.pos)
        if p.idx.size and p.idx.max() >= n: out.append(f"{p.name}: index out of range")
        if len(p.nrm) != n or len(p.uv) != n: out.append(f"{p.name}: attribute length mismatch")
        if p.uv.size and (p.uv.min() < -64 or p.uv.max() > 64): out.append(f"{p.name}: UVs far outside 0-1 ({p.uv.min():.1f}..{p.uv.max():.1f}) - check tiling")
        if p.weights is not None:
            if not np.allclose(p.weights.sum(1), 1, atol=1e-3): out.append(f"{p.name}: weights do not sum to 1")
            if (p.weights > 0).sum(1).max() > 4: out.append(f"{p.name}: >4 influences")
    if not m.parts: out.append("no geometry")
    return out

def tri_count(m): return int(sum(len(p.idx) for p in m.parts))

def merge(m):
    """One mesh dict (pos, uv, idx, nrm) compatible with animal_parts_kit.join()/write_glb()."""
    off = 0; o = {k: [] for k in ("pos", "uv", "idx", "nrm")}
    for p in m.parts:
        o["pos"].append(p.pos); o["uv"].append(p.uv); o["nrm"].append(p.nrm); o["idx"].append(p.idx + off); off += len(p.pos)
    return {k: np.vstack(v) for k, v in o.items()}

def summary(m):
    lo, hi = bounds(m) if m.parts else (np.zeros(3), np.zeros(3))
    return (f"{os.path.basename(m.source)}: {len(m.parts)} parts, {tri_count(m)} tris, {len(m.materials)-1} materials, "
            f"size {np.round(hi-lo,3).tolist()}, skinned={m.skinned}, anims={m.animations}")

if __name__ == "__main__":
    import sys
    for f in sys.argv[1:]:
        mm = load_model(f); print(summary(mm))
        for r in mm.report: print("  fix:", r)
        for v in validate(mm): print("  PROBLEM:", v)
