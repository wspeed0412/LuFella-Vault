#!/usr/bin/env python3
"""check.py pet.glb --budget 2000 [--clips Idle,Move,Grow] : hard gates on the exported file (skins every clip frame itself). ~5 s."""
import sys, json, struct, io, argparse, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('glb'); ap.add_argument('--budget', type=int, default=2000); ap.add_argument('--clips', default='Idle,Move,Grow'); ap.add_argument('--once', default='Grow'); a = ap.parse_args()
d = open(a.glb, 'rb').read(); n = struct.unpack_from('<I', d, 12)[0]; g = json.loads(d[20:20+n]); B = d[28+n:]
def acc(i):
    q = g['accessors'][i]; v = g['bufferViews'][q['bufferView']]; dt = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[q['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[q['type']]
    return np.frombuffer(B, dt, q['count']*k, v['byteOffset']).reshape(-1, k)
prims = g['meshes'][0]['primitives']; at = prims[0]['attributes']; P, N, UV, J, W = [acc(at[k]) for k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0')]; F = acc(prims[0]['indices']).reshape(-1, 3)
R = []; gate = lambda nm, ok, info='': R.append((nm, bool(ok), info))
gate('budget', len(F) <= a.budget, f'{len(F)}/{a.budget} tris'); gate('one mesh, one material, one skin', len(g['meshes']) == len(prims) == len(g['materials']) == len(g['skins']) == 1)
gate('weights', abs(W.sum(1)-1).max() < 1e-3 and J.max() < len(g['skins'][0]['joints']), f"{len(g['skins'][0]['joints'])} bones, max {int((W > 0).sum(1).max())} influences")
gate('uvs in 0..1', UV.min() >= 0 and UV.max() <= 1); T = P[F]; fn = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); ar = np.linalg.norm(fn, axis=1)/2; gate('no zero-area tris', ar.min() > 1e-6, f'smallest {ar.min():.1e}')
gate('normals match winding', ((fn*N[F[:, 0]]).sum(1) > 0).all())
from PIL import Image; bv = g['bufferViews'][g['images'][0]['bufferView']]; im = Image.open(io.BytesIO(B[bv['byteOffset']:bv['byteOffset']+bv['byteLength']])); gate('texture <= 1024', max(im.size) <= 1024, str(im.size))
# floating: every welded island must touch another island, and all of them must chain to the biggest one
_, wv = np.unique(np.round(P, 4), axis=0, return_inverse=True); wv = wv.reshape(-1); par = np.arange(wv.max()+1)
def find(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
for t in wv[F]: par[find(t[0])] = find(t[1]); par[find(t[1])] = find(t[2])
isl = np.array([find(i) for i in wv[F[:, 0]]]); ids = np.unique(isl); import bpy; from mathutils.bvhtree import BVHTree
tr = [BVHTree.FromPolygons(T[isl == i].reshape(-1, 3).tolist(), np.arange((isl == i).sum()*3).reshape(-1, 3).tolist()) for i in ids]
lo = np.array([T[isl == i].min((0, 1)) for i in ids])-.012; hi = np.array([T[isl == i].max((0, 1)) for i in ids])+.012; S = [T[isl == i] for i in ids]
def touch(i, j):
    if (lo[i] > hi[j]).any() or (lo[j] > hi[i]).any(): return False
    return bool(tr[i].overlap(tr[j])) or any(tr[j].find_nearest(p, .012)[0] is not None for p in S[i].reshape(-1, 3)) or any(tr[i].find_nearest(p, .012)[0] is not None for p in S[j].reshape(-1, 3))
seen = {int(np.argmax([len(s) for s in S]))}; todo = list(seen)
while todo:
    i = todo.pop()
    for j in range(len(ids)):
        if j not in seen and touch(i, j): seen.add(j); todo.append(j)
lost = [S[j].mean((0, 1)).round(2).tolist() for j in range(len(ids)) if j not in seen]; gate('nothing floats', not lost, f'{len(ids)} pieces'+(f', loose at {lost}' if lost else ''))
# clips
nodes, js = g['nodes'], g['skins'][0]['joints']; ibm = acc(g['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1); pa = {c: i for i, x in enumerate(nodes) for c in x.get('children', [])}
def mat(t, q, s):
    x, y, z, w = q; M = np.eye(4); M[:3, :3] = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])*np.asarray(s); M[:3, 3] = t; return M
names = [c['name'] for c in g['animations']]; gate('clips', set(a.clips.split(',')) <= set(names), ', '.join(names)); E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); L0 = np.linalg.norm(P[E[:, 0]]-P[E[:, 1]], axis=1); H = np.c_[P, np.ones(len(P))]
for c in g['animations']:
    ch = {}; err = 0
    for x in c['channels']: s = c['samplers'][x['sampler']]; v = acc(s['output']); ch[(x['target']['node'], x['target']['path'])] = v; err = max(err, abs(v[0]-v[-1]).max()); K = len(v)
    low, st, tear = 9, 1, 0
    for k in range(0, K, max(1, K//30)):
        M = {}
        def world(j):
            if j not in M: x = mat(ch[(j, 'translation')][k] if (j, 'translation') in ch else nodes[j].get('translation', (0, 0, 0)), ch[(j, 'rotation')][k] if (j, 'rotation') in ch else (0, 0, 0, 1), ch[(j, 'scale')][k] if (j, 'scale') in ch else (1, 1, 1)); M[j] = world(pa[j])@x if j in pa else x
            return M[j]
        X = np.array([world(j)@ibm[i] for i, j in enumerate(js)]); Q = (np.einsum('nk,nkab->nab', W, X[J])@H[:, :, None])[:, :3, 0]; low = min(low, Q[:, 1].min()); ln = np.linalg.norm(Q[E[:, 0]]-Q[E[:, 1]], axis=1); ok = L0 > .05; st = max(st, np.percentile(ln[ok]/L0[ok], 99.9))
        m = np.zeros((wv.max()+1, 3)); np.add.at(m, wv, Q); m /= np.bincount(wv)[:, None]
    gate(f"clip {c['name']}", err < 1e-4 and low > -.04 and st < 1.6, f'{(K-1)/30:.2f}s loop err {err:.5f}, lowest {low:.3f}, stretch {st:.2f}')
for r in R: print('ok  ' if r[1] else 'FAIL', r[0], '-', r[2])
print('PASS' if all(r[1] for r in R) else 'FAIL', '(Roblox Studio import: not checked here)'); sys.exit(0 if all(r[1] for r in R) else 1)
