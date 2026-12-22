"""SDF + mesh helpers for the anime character (numpy, scikit-image marching cubes, fast-simplification)."""
import numpy as np
from skimage.measure import marching_cubes
import fast_simplification as fs
A = lambda *v: np.array(v, float)
def nrm(v): return v/np.linalg.norm(v)
def ell(P, c, r):
    q = (P - c)/r; k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q/r, axis=-1); return k0*(k0 - 1)/np.maximum(k1, 1e-9)
def rcone(P, a, b, ra, rb):
    a, b = A(*a), A(*b); ba = b - a; t = np.clip(((P - a) @ ba)/(ba @ ba), 0, 1); r = ra + (rb - ra)*t
    return np.linalg.norm(P - (a + t[..., None]*ba), axis=-1) - r
def oell(P, c, axes, r):
    """ellipsoid with its own orthonormal axes (rows of `axes`) and radii r"""
    q = (P - c) @ np.array(axes).T; z = np.zeros(3); return ell(q, z, np.array(r))
def smin(a, b, k):
    h = np.clip(.5 + .5*(b - a)/k, 0, 1); return b*(1 - h) + a*h - k*h*(1 - h)
def grid(lo, hi, h):
    xs = [np.arange(lo[i], hi[i] + h, h) for i in range(3)]
    return np.stack(np.meshgrid(*xs, indexing="ij"), -1), np.array(lo, float)
def mesh_from(field, origin, h, target=None, smooth=0):
    V, F, _, _ = marching_cubes(field, 0.0, spacing=(h, h, h)); V = V + origin
    if target and len(F) > target:
        V, F = fs.simplify(V.astype(np.float32), F.astype(np.int64), target_count=target); V = V.astype(float)
    F = orient(V, F)
    for _ in range(smooth): V = laplace(V, F)
    return V, F
def orient(V, F):
    vol = np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum()
    return F if vol > 0 else F[:, ::-1].copy()
def laplace(V, F, lam=.5):
    S = np.zeros_like(V); C = np.zeros(len(V))
    for i, j in ((0, 1), (1, 2), (2, 0)):
        np.add.at(S, F[:, i], V[F[:, j]]); np.add.at(S, F[:, j], V[F[:, i]]); np.add.at(C, F[:, i], 1); np.add.at(C, F[:, j], 1)
    return V + lam*(S/np.maximum(C, 1)[:, None] - V)
def vnormals(V, F):
    N = np.zeros_like(V); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for i in range(3): np.add.at(N, F[:, i], fn)
    return N/np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
def loft(rings, a0, a1):
    """closed loft (consistent winding) -> V, F"""
    n = len(rings[0]); V = [a0] + [p for r in rings for p in r] + [a1]; V = np.array(V); F = []
    R = lambda k, i: 1 + k*n + (i % n)
    for i in range(n):
        F.append((0, R(0, i), R(0, i + 1)))
        for k in range(len(rings) - 1): F += [(R(k, i), R(k + 1, i), R(k + 1, i + 1)), (R(k, i), R(k + 1, i + 1), R(k, i + 1))]
        F.append((len(V) - 1, R(len(rings) - 1, i + 1), R(len(rings) - 1, i)))
    return V, orient(V, np.array(F))
def bez(pts, t):
    pts = [A(*p) for p in pts]
    while len(pts) > 1: pts = [p*(1 - t) + q*t for p, q in zip(pts, pts[1:])]
    return pts[0]
def clump(ctrl, w0, th0, out_ref, n=12, prof=None, sides=8, twist=0.0):
    """anime hair clump: tapered lens-section ribbon along a Bezier; flat side faces away from out_ref (head centre)"""
    prof = prof or (lambda t: (1 - t)**.75*(.55 + .45*np.sin(np.pi*min(1, t*1.6 + .25))))
    rings = []; ts = np.linspace(0, 1, n + 1)[1:-1]
    for t in ts:
        c = bez(ctrl, t); T = nrm(bez(ctrl, min(1, t + .01)) - bez(ctrl, max(0, t - .01)))
        rad = c - A(*out_ref); rad = nrm(rad - T*(rad @ T)); S = nrm(np.cross(T, rad)); rad = np.cross(S, T)
        a = twist*t; S, rad = S*np.cos(a) + rad*np.sin(a), rad*np.cos(a) - S*np.sin(a)
        w, th = w0*prof(t), th0*prof(t)**.6
        ring = []
        for k in range(sides):
            ang = 2*np.pi*k/sides; ring.append(c + S*w*np.cos(ang) + rad*th*np.sin(ang)*(1.0 if np.sin(ang) > 0 else .55))
        rings.append(ring)
    V, F = loft(rings, bez(ctrl, 0) - (bez(ctrl, .05) - bez(ctrl, 0)), bez(ctrl, 1))
    return V, F, np.concatenate([[0.0], np.repeat(ts, sides), [1.0]])
def tube(prof):
    """closed TORUS-topology solid from a closed loop of rings (e.g. outer rings top->bottom then inner rings bottom->top)"""
    n = len(prof[0]); m = len(prof); V = np.array([p for r in prof for p in r]); F = []
    for k in range(m):
        k2 = (k + 1) % m
        for i in range(n):
            j = (i + 1) % n; F += [(k*n + i, k2*n + i, k2*n + j), (k*n + i, k2*n + j, k*n + j)]
    return V, orient(V, np.array(F))
def surf_z(fn, x, y, z0=.6, z1=-.2, steps=400):
    zs = np.linspace(z0, z1, steps); P = np.stack([np.full(steps, x), np.full(steps, y), zs], 1); d = fn(P)
    i = np.argmax(d < 0); return zs[i]
