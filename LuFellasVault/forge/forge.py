#!/usr/bin/env python3
"""forge.py - low-tri mesh + painted atlas toolkit (numpy, xatlas, scipy, Pillow; bpy's BVH for baked occlusion).
Geometry carries the silhouette, the painted texture carries everything smaller than a facet.
Build HALF a creature (x >= 0): mirrored parts share UVs, so each side gets twice the texture sharpness."""
import json, struct, io
import numpy as np
A = lambda *a: np.array(a, float)
def unit(v): v = np.asarray(v, float); return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)])/255.
def smooth(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def mix(a, b, t): t = np.asarray(t, float); t = t[..., None] if t.ndim == 1 else t; return a*(1-t)+b*t
def ramp(stops, x):
    ks = np.array([s[0] for s in stops], float); cs = np.array([s[1] for s in stops], float)
    return np.stack([np.interp(x, ks, cs[:, i]) for i in range(3)], -1)

# ---------------------------------------------------------------- 2D signed distances (negative = inside)
def spline(pts, n=8):
    p = np.asarray(pts, float); a, b, c, d = np.roll(p, 1, 0), p, np.roll(p, -1, 0), np.roll(p, -2, 0); o = []
    for t in np.arange(n)/n: o.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    return np.stack(o, 1).reshape(-1, 2)
def seg_d(q, a, b):
    ab = b-a; t = np.clip(((q-a)@ab)/max(ab@ab, 1e-12), 0, 1); return np.linalg.norm(q-(a+t[:, None]*ab), axis=1)
def poly_sd(q, pts):
    pts = np.asarray(pts, float); d = np.full(len(q), 1e9); ins = np.zeros(len(q), bool)
    for a, b in zip(pts, np.roll(pts, -1, 0)):
        d = np.minimum(d, seg_d(q, a, b)); c = (a[1] > q[:, 1]) != (b[1] > q[:, 1])
        ins ^= c & (q[:, 0] < (b[0]-a[0])*(q[:, 1]-a[1])/((b[1]-a[1]) or 1e-12)+a[0])
    return np.where(ins, -d, d)
def line_sd(q, pts, w): return np.min([seg_d(q, A(*a), A(*b)) for a, b in zip(pts[:-1], pts[1:])], 0)-w
def star4(c, rx, ry, pinch=.3, rot=0):
    """4-point star / concave diamond outline; pinch .5 = straight diamond, lower = thinner arms"""
    p = [(0, ry), (rx*pinch, ry*pinch), (rx, 0), (rx*pinch, -ry*pinch), (0, -ry), (-rx*pinch, -ry*pinch), (-rx, 0), (-rx*pinch, ry*pinch)]
    cs, s = np.cos(rot), np.sin(rot); return [(c[0]+x*cs-y*s, c[1]+x*s+y*cs) for x, y in p]
def zigzag(s, teeth, amp): """sawtooth boundary offset; s in 0..1 around a limb"""; return (np.abs(((s*teeth) % 1)-.5)*4-1)*amp

# ---------------------------------------------------------------- geometry
def loft(rings, tip=None, root=None, closed=True):
    """rings: list of (n,3). Quads are split along the shorter diagonal. tip/root: optional closing points."""
    n = len(rings[0]); V = [p for r in rings for p in r]; F = []; m = n if closed else n-1
    for k in range(len(rings)-1):
        for i in range(m):
            a, b = k*n+i, k*n+(i+1) % n; c, d = a+n, b+n
            if np.linalg.norm(V[a]-V[d]) <= np.linalg.norm(V[b]-V[c]): F += [(a, b, d), (a, d, c)]
            else: F += [(a, b, c), (b, d, c)]
    if root is not None: V.append(A(*root)); j = len(V)-1; F += [(i, j, (i+1) % n) for i in range(m)]
    if tip is not None: V.append(A(*tip)); j = len(V)-1; o = (len(rings)-1)*n; F += [(o+i, o+(i+1) % n, j) for i in range(m)]
    return np.array(V, float), np.array(F, int)
def outward(V, F, ref=None):
    """whole-part flip so a loft faces out (ref: a point inside)"""
    T = V[F]; c = V.mean(0) if ref is None else A(*ref); return F if (np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0])*(T.mean(1)-c)).sum() > 0 else F[:, ::-1]
def face_to(V, F, up):
    T = V[F]; n = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); s = (n@A(*up)) < 0; F = F.copy(); F[s] = F[s][:, ::-1]; return F
def shard(root, tip, w, up, thick=.35, belly=.4, full=True, sink=.06):
    """crystal fur leaf, closed: 6 tris (4 over a raised ridge + 2 under). The root is pushed `sink` into the body so it never floats.
    full=False: 3 tris, only for leaves whose widest line is itself buried."""
    root, tip = A(*root), A(*tip); d = tip-root; up = unit(A(*up)-unit(d)*(A(*up)@unit(d))); root = root-unit(d)*sink-up*sink*.5; d = tip-root; s = unit(np.cross(d, up))*w/2
    b = root+d*belly; r = b+up*w*thick; V = np.array([b-s, b+s, r, tip]+([root] if full else []))
    if full: F = np.vstack([face_to(V, np.array([(0, 2, 3), (2, 1, 3), (4, 2, 0), (4, 1, 2)]), up), face_to(V, np.array([(4, 0, 3), (4, 3, 1)]), -up)])
    else: F = np.vstack([face_to(V, np.array([(0, 2, 3), (2, 1, 3)]), up), face_to(V, np.array([(0, 1, 3)]), -up)])
    return V, F, np.c_[[belly, belly, belly, 1.]+([0.] if full else []), [0, 1, .5, .5]+([.5] if full else [])]
def outline(*chains, n=6):
    """closed outline from curved chains that meet in SHARP corners (eyelids, leaves)"""
    o = []
    for c in chains:
        c = np.asarray(c, float); p = np.vstack([2*c[0]-c[1], c, 2*c[-1]-c[-2]])
        for a, b, d, e in zip(p, p[1:], p[2:], p[3:]):
            for t in np.arange(n)/n: o.append(.5*((2*b)+(-a+d)*t+(2*a-5*b+4*d-e)*t*t+(-a+3*b-3*d+e)*t**3))
    return np.array(o)

# ---------------------------------------------------------------- model
class Model:
    def __init__(s): s.parts = []
    def add(s, name, V, F, paint, bone, st=None, mirror=True, res=1., occlude=True, smooth_n=False):
        """bone: 'Name' or function(V)->[{bone: weight}, ...]; res: texel density multiplier"""
        V = np.asarray(V, float); st = np.zeros((len(V), 2)) if st is None else np.asarray(st, float)
        W = [{bone: 1.} for _ in V] if isinstance(bone, str) else bone(V)
        s.parts.append(dict(name=name, V=V, F=np.asarray(F, int), paint=paint, W=W, st=st, mirror=mirror, res=res, occ=occlude, sm=smooth_n))
    def tris(s): return sum(len(p['F'])*(2 if p['mirror'] else 1) for p in s.parts)
    def count(s):
        r = {}
        for p in s.parts: k = p['name'].split('.')[0]; r[k] = r.get(k, 0)+len(p['F'])*(2 if p['mirror'] else 1)
        return r

    def unwrap(s, size=1024, pad=3):
        import xatlas
        at = xatlas.Atlas()
        for p in s.parts: at.add_mesh((p['V']*p['res']).astype(np.float32), p['F'].astype(np.uint32))
        co = xatlas.ChartOptions(); co.max_cost = 6.; co.normal_deviation_weight = .8; co.straightness_weight = 2.; co.max_iterations = 4
        po = xatlas.PackOptions(); po.resolution = size; po.padding = pad; po.bilinear = True
        lo, hi = 20., 2000.                                   # largest texel density that still fits one page
        area = sum(np.linalg.norm(np.cross(*(lambda T: (T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]))(p['V'][p['F']]*p['res'])), axis=1).sum()/2 for p in s.parts)
        tpu = np.sqrt(size*size*.74/area)
        for _ in range(12):
            po.texels_per_unit = float(tpu); at.generate(co, po)
            if at.atlas_count == 1 and max(at.width, at.height) <= size: break
            tpu *= .96
        s.size = size; s.tpu = tpu
        for i, p in enumerate(s.parts):
            vm, ix, uv = at[i]; uv = uv*[at.width, at.height]/size; p['uv'] = uv[ix]      # (ntri,3,2)
            p['F'] = vm[ix].astype(int)
        return dict(texels_per_unit=round(tpu), used=round(float(at.utilization), 3) if np.isscalar(at.utilization) else at.utilization)

    def bake(s, ss=2, rays=40, ao_dist=.55, seed=3):
        """rasterise every UV triangle, run its paint function per texel, add occlusion + bright convex edges, dilate"""
        from scipy import ndimage
        N = s.size*ss; img = np.zeros((N, N, 3)); mask = np.zeros((N, N), bool); bvh = s._bvh(); rng = np.random.default_rng(seed)
        k = np.arange(rays)+.5; ph = np.arccos(1-k/rays); th = np.pi*(1+5**.5)*k; hemi = np.c_[np.cos(th)*np.sin(ph), np.sin(th)*np.sin(ph), np.cos(ph)]
        for p in s.parts:
            V, F = p['V'], p['F']; T = V[F]; fn = unit(np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0])); edge = s._convex(T, fn); acc = []
            for i in range(len(F)):
                uv = p['uv'][i]*N; lo = np.floor(uv.min(0)-1).astype(int).clip(0, N-1); hi = np.ceil(uv.max(0)+1).astype(int).clip(0, N-1)
                X, Y = np.meshgrid(np.arange(lo[0], hi[0]+1), np.arange(lo[1], hi[1]+1)); q = np.c_[X.ravel()+.5, Y.ravel()+.5]
                M = np.array([uv[1]-uv[0], uv[2]-uv[0]]).T
                if abs(np.linalg.det(M)) < 1e-9: continue
                bc = (q-uv[0])@np.linalg.inv(M).T; B = np.c_[1-bc.sum(1), bc]; e = 1.2/np.sqrt(abs(np.linalg.det(M))); ok = (B > -e).all(1)
                B = B[ok]; B = np.clip(B, 0, None); B /= B.sum(1, keepdims=True)
                acc.append((Y.ravel()[ok], X.ravel()[ok], B@T[i], np.repeat(fn[i][None], len(B), 0), B@p['st'][F[i]], np.full(len(B), i), s._edge_d(B, T[i], edge[i]), (q[ok]-uv[0])@np.linalg.inv(M).T))
            if not acc: continue
            Yc, Xc, P, Nr, st, tid, ed, raw = [np.concatenate(z) for z in zip(*acc)]
            inside = (raw > 0).all(1) & (raw.sum(1) < 1); o = np.argsort(inside, kind='stable')     # true interior wins over bleed
            Yc, Xc, P, Nr, st, tid, ed = [z[o] for z in (Yc, Xc, P, Nr, st, tid, ed)]
            ao = s._ao(bvh[0] if p['occ'] else bvh[1], P, Nr, hemi, ao_dist, T, tid)
            cen = T.mean(1); c = p['paint'](dict(P=P, N=Nr, s=st[:, 1], t=st[:, 0], tri=tid, cen=cen[tid], ao=ao, edge=ed, texel=1/(s.tpu*p['res']), rng=rng, V=V))
            img[Yc, Xc] = np.clip(c, 0, 1); mask[Yc, Xc] = True
        ii = ndimage.distance_transform_edt(~mask, return_distances=False, return_indices=True); img = img[ii[0], ii[1]]
        from PIL import Image
        s.tex = Image.fromarray((img*255).round().astype(np.uint8)).resize((s.size, s.size), Image.LANCZOS); return s.tex

    def _bvh(s):
        import bpy; from mathutils.bvhtree import BVHTree
        def mk(f):
            V, F = [], []
            for p in s.parts:
                if not f(p): continue
                for m in ([0, 1] if p['mirror'] else [0]):
                    o = len(V); v = p['V']*([-1, 1, 1] if m else 1); V += v.tolist(); F += (p['F']+o).tolist()
            return BVHTree.FromPolygons(V, F)
        return mk(lambda p: True and p['occ']), mk(lambda p: True)
    def _ao(s, bvh, P, N, hemi, dist, T, tid, cell=.03):
        """occlusion on a coarse grid of points per triangle, then nearest-smoothed: fast and noise free"""
        from mathutils import Vector
        from scipy.spatial import cKDTree
        key = np.c_[np.round(P/cell), tid]; _, first = np.unique(key, axis=0, return_index=True); Q, M, tq = P[first], N[first], tid[first]; out = np.zeros(len(Q))
        for i in range(len(Q)):
            n = M[i]; a = unit(np.cross(n, [0, 1, 0] if abs(n[1]) < .9 else [1, 0, 0])); b = np.cross(n, a); c = T[tq[i]].mean(0)
            o = Vector(Q[i]*.94+c*.06+n*.006); D = hemi[:, :1]*a+hemi[:, 1:2]*b+hemi[:, 2:]*n; h = 0.
            for d, w in zip(D, hemi[:, 2]):
                r = bvh.ray_cast(o, Vector(d), dist)
                if r[0] is not None: h += w*(1-r[3]/dist)
            out[i] = 1-h/hemi[:, 2].sum()
        L = 50.; tr = cKDTree(np.c_[Q, tq*L]); d, j = tr.query(np.c_[P, tid*L], k=min(6, len(Q))); d, j = (d, j) if d.ndim == 2 else (d[:, None], j[:, None])
        w = np.where(d < 1, 1/(d+.008)**2, 0); return (out[j]*w).sum(1)/w.sum(1)
    def _convex(s, T, fn):
        E = {}
        for i, t in enumerate(np.round(T, 5)):
            for e in range(3): E.setdefault(frozenset((tuple(t[(e+1) % 3]), tuple(t[(e+2) % 3]))), []).append((i, e))
        o = np.zeros((len(T), 3))
        for l in E.values():
            if len(l) == 2:
                (i, e), (j, f) = l; cx = fn[i]@(T[j][f]-T[i][(e+1) % 3])
                if cx < 0: v = smooth(.12, .7, 1-fn[i]@fn[j]); o[i, e] = o[j, f] = v
        return o
    def _edge_d(s, B, T, w):
        """0..1 highlight strength near convex edges (painted bevel)"""
        ar = np.linalg.norm(np.cross(T[1]-T[0], T[2]-T[0])); o = np.zeros(len(B))
        for e in range(3):
            if w[e] > 0: h = ar/max(np.linalg.norm(T[(e+2) % 3]-T[(e+1) % 3]), 1e-9); o = np.maximum(o, w[e]*(1-smooth(.003, .014, B[:, e]*h)))
        return o

    # ------------------------------------------------------------ export: one mesh, one material, one texture, one skin
    def export(s, path, bones, clips, name='Pet', rough=.62):
        idx = {b[0]: i for i, b in enumerate(bones)}; swap = lambda b: b[:-2]+'_R' if b.endswith('_L') else b
        P, N, U, J, Wt = [], [], [], [], []
        for p in s.parts:
            for m in ([0, 1] if p['mirror'] else [0]):
                V = p['V']*([-1, 1, 1] if m else [1, 1, 1]); F = p['F'][:, ::-1] if m else p['F']; uv = p['uv'][:, ::-1] if m else p['uv']
                T = V[F]; n = np.repeat(unit(np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]))[:, None], 3, 1)
                if p['sm']: vn = unit(V-V.mean(0)); n = vn[F]
                for f in F.reshape(-1):
                    w = sorted(((swap(b) if m else b, x) for b, x in p['W'][f].items() if x > 1e-4), key=lambda z: -z[1])[:4]; t = sum(x for _, x in w)
                    J.append([idx[b] for b, _ in w]+[0]*(4-len(w))); Wt.append([x/t for _, x in w]+[0]*(4-len(w)))
                P.append(T.reshape(-1, 3)); N.append(n.reshape(-1, 3)); U.append(uv.reshape(-1, 2))
        full = np.hstack([np.vstack(P), np.vstack(N), np.vstack(U), np.array(J), np.array(Wt)]).astype(np.float32)
        key = np.round(full, 5); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); full = full[first]; ix = inv.reshape(-1).astype(np.uint32)
        G = Glb(); buf = io.BytesIO(); s.tex.save(buf, 'PNG', optimize=True)
        at = dict(POSITION=G.acc(full[:, :3], 'VEC3', mm=True), NORMAL=G.acc(full[:, 3:6], 'VEC3'), TEXCOORD_0=G.acc(full[:, 6:8], 'VEC2'),
                  JOINTS_0=G.acc(full[:, 8:12].astype(np.uint8), 'VEC4', 5121), WEIGHTS_0=G.acc(full[:, 12:16], 'VEC4'))
        ii = G.acc(ix, 'SCALAR', 5125); iv = G.view(buf.getvalue()); W = np.array([b[2] for b in bones], float)
        nodes = [dict(name=name, mesh=0, skin=0)]
        for i, (bn, par, pos) in enumerate(bones):
            pi = idx[par] if par else -1; nodes.append(dict(name=bn, translation=(W[i]-(W[pi] if pi >= 0 else 0)).tolist()))
            if pi >= 0: nodes[pi+1].setdefault('children', []).append(i+1)
        ibm = np.array([[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -w[0], -w[1], -w[2], 1] for w in W], np.float32); an = []
        for cn, (dur, fps, fn) in clips.items():
            n = int(round(dur*fps))+1; ts = (np.arange(n)/fps).astype(np.float32); ti = G.acc(ts, 'SCALAR', mm=True); fr = [fn(k/(n-1)) for k in range(n)]; sm, ch = [], []
            for b in {b for f in fr for b in f}:
                rest = W[idx[b]]-(W[idx[bones[idx[b]][1]]] if bones[idx[b]][1] else 0)
                for ch_ in ('rotation', 'translation', 'scale'):
                    if not any(ch_ in f.get(b, {}) for f in fr): continue
                    d = {'rotation': (0, 0, 0), 'translation': (0, 0, 0), 'scale': (1, 1, 1)}[ch_]; v = np.array([f.get(b, {}).get(ch_, d) for f in fr], float)
                    v = euler(v) if ch_ == 'rotation' else v+rest if ch_ == 'translation' else v
                    sm.append(dict(input=ti, output=G.acc(v.astype(np.float32), 'VEC4' if ch_ == 'rotation' else 'VEC3'), interpolation='LINEAR')); ch.append(dict(sampler=len(sm)-1, target=dict(node=idx[b]+1, path=ch_)))
            an.append(dict(name=cn, samplers=sm, channels=ch))
        G.save(path, dict(asset=dict(version='2.0', generator='forge'), scene=0, scenes=[dict(nodes=[0, 1])], nodes=nodes,
            meshes=[dict(name=name, primitives=[dict(attributes=at, indices=ii, material=0)])], skins=[dict(joints=list(range(1, len(bones)+1)), inverseBindMatrices=G.acc(ibm, 'MAT4'), skeleton=1)],
            materials=[dict(name='painted', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=rough))],
            textures=[dict(source=0, sampler=0)], samplers=[dict(magFilter=9729, minFilter=9987)], images=[dict(bufferView=iv, mimeType='image/png')], animations=an))
        return dict(tris=len(ix)//3, verts=len(full), bones=len(bones), clips=list(clips))

def euler(v):
    """degrees xyz -> quaternions (applied x, then y, then z)"""
    h = np.radians(v)/2; c, s = np.cos(h), np.sin(h); cx, cy, cz = c.T; sx, sy, sz = s.T
    return np.c_[sx*cy*cz-cx*sy*sz, cx*sy*cz+sx*cy*sz, cx*cy*sz-sx*sy*cz, cx*cy*cz+sx*sy*sz]

def ground_lock(bones, fn, soles, hip):
    """wrap a clip function: each frame, shift `hip` in y so the lowest sole corner sits exactly on the ground"""
    par = {b[0]: b[1] for b in bones}; pos = {b[0]: A(*b[2]) for b in bones}
    def rot(d):
        x, y, z = np.radians(d); cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
        return A((cz, -sz, 0), (sz, cz, 0), (0, 0, 1))@A((cy, 0, sy), (0, 1, 0), (-sy, 0, cy))@A((1, 0, 0), (0, cx, -sx), (0, sx, cx))
    def g(p):
        f = fn(p); low = 1e9
        for b, pts in soles.items():
            q = A(*pts)
            while b: k = f.get(b, {}); q = (q-pos[b])@rot(k.get('rotation', (0, 0, 0))).T+pos[b]+A(*k.get('translation', (0, 0, 0))); b = par[b]
            low = min(low, q[:, 1].min())
        t = f.setdefault(hip, {}).get('translation', (0, 0, 0)); f[hip]['translation'] = (t[0], t[1]-low, t[2]); return f
    return g

class Glb:
    def __init__(s): s.b = bytearray(); s.v = []; s.a = []
    def view(s, d): s.v.append(dict(buffer=0, byteOffset=len(s.b), byteLength=len(d))); s.b += d+b'\0'*(-len(d) % 4); return len(s.v)-1
    def acc(s, x, typ, ct=5126, mm=False):
        x = np.ascontiguousarray(x if ct != 5126 else np.asarray(x, np.float32)); a = dict(bufferView=s.view(x.tobytes()), componentType=ct, count=len(x), type=typ)
        if mm: y = x.reshape(len(x), -1); a.update(min=y.min(0).tolist(), max=y.max(0).tolist())
        s.a.append(a); return len(s.a)-1
    def save(s, path, g):
        g.update(bufferViews=s.v, accessors=s.a, buffers=[dict(byteLength=len(s.b))]); j = json.dumps(g, separators=(',', ':')).encode(); j += b' '*(-len(j) % 4)
        open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28+len(j)+len(s.b))+struct.pack('<II', len(j), 0x4E4F534A)+j+struct.pack('<II', len(s.b), 0x4E4942)+bytes(s.b))

def build(M, argv, bones, clips, name, size=1024):
    """standard main(): unwrap, bake, export. --fast = draft texture while shaping (about half the time)"""
    import time; t0 = time.time(); out = argv[1]; fast = '--fast' in argv; print(M.tris(), 'tris', M.count()); print(M.unwrap(size)); M.bake(1 if fast else 2, 16 if fast else 40)
    M.tex.save(out.replace('.glb', '_texture.png')); print(M.export(out, bones, clips, name), f'{time.time()-t0:.0f}s')
