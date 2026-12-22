#!/usr/bin/env python3
"""kit.py - ready materials, body parts and motion for forge.py models. Every part takes the Model first; colours are ramps
(list of (0..1, rgb), dark -> light), so a new creature is mostly new ramps + new traced numbers."""
from forge import *
from scipy.spatial import cKDTree
KEY = unit(A(.12, .8, .62))                                  # painted key light: up and front, so mirrored halves match
def shades(*hexes): return [(i/(len(hexes)-1), hexc(h)) for i, h in enumerate(hexes)]
DARK = [(0, hexc('#1c0e52')), (.5, hexc('#3d2391')), (1, hexc('#6544cf'))]
GOLD = [(0, hexc('#6b3f12')), (.35, hexc('#8d5a1e')), (.65, hexc('#e0a63a')), (1, hexc('#ffdf86'))]
ICE = shades('#2c6fe0', '#4ea6f7', '#8fdcff', '#d8f7ff'); AMETHYST = [(0, hexc('#4a1fc4')), (.45, hexc('#7d43f2')), (1, hexc('#dcb8ff'))]
# ---------------------------------------------------------------- materials (paint functions)
def hsh(a): return np.modf(np.abs(np.sin(np.asarray(a)@np.array([12.9898, 78.233, 37.719])[:np.shape(a)[-1]])*43758.5453))[0]
_rng = np.random.default_rng(11); CELL = _rng.uniform([-1.4, 0, -2.2], [1.4, 3.4, 1.8], (2600, 3))
_ct = cKDTree(CELL)
def chips(x, amt=.09):
    """painted micro facets: 3D cells, each its own flat value, so one triangle reads as several cut planes"""
    _, i = _ct.query(x['P']*[1, .8, 1]); return (hsh(CELL[i])-.5)*amt
def light(x, bias=0., ao=.95, tri=.07, chip=.07):
    v = .5+.36*(x['N']@KEY)+.10*(x['N'][:, 1])+bias; v = v+(hsh(x['cen'])-.5)*tri+chips(x, chip); return np.clip(v-(1-x['ao'])*ao*.62, 0, 1)
def bevel(c, x, k=.5, to=None): return mix(c, np.ones(3) if to is None else to, x['edge']*k*np.clip(x['ao']*1.4-.4, 0, 1))
def put(c, col, sd, px): return mix(c, col, smooth(px*.8, -px*.8, sd))
def skin(rmp, b=0., tri=.07, edge=.45, to=None): return lambda x: bevel(ramp(rmp, light(x, b, tri=tri)), x, edge, to)
def leaf(rmp, b=0., grad=.42): return lambda x: bevel(ramp(rmp, np.clip(light(x, b)+(x['t']-.60)*grad, 0, 1)), x, .55)     # dark buried root -> light tip
def gold(x): return bevel(ramp(GOLD, light(x, .05, tri=.16)), x, .75, hexc('#fff0b8'))
def jewel(rmp, table):
    """gem facets as hard steps; table = colour of the flat front face"""
    def f(x): q = (x['N'][:, 0]*-.45+x['N'][:, 1]*.6)*.55+.5; c = ramp(rmp, np.clip(q+(hsh(x['cen']+.37)-.5)*.22, 0, 1)); return bevel(np.where((x['tri'] >= 8)[:, None], hexc(table), c), x, .8)
    return f
ice, amethyst = jewel(ICE, '#f2fdff'), jewel(AMETHYST, '#c79bff')
# ------------------------------------------------------------------ skin weights
def blend(axis, stops):
    """stops: [(coordinate, bone), ...] ascending along axis; linear blend between neighbours"""
    def f(V):
        o = []
        for v in V:
            c = v[axis]; w = {}
            if c <= stops[0][0]: w = {stops[0][1]: 1.}
            elif c >= stops[-1][0]: w = {stops[-1][1]: 1.}
            else:
                for (a, p), (b, q) in zip(stops, stops[1:]):
                    if a <= c <= b: t = (c-a)/(b-a); w[p] = w.get(p, 0)+1-t; w[q] = w.get(q, 0)+t; break
            o.append(w)
        return o
    return f

# ------------------------------------------------------------------ parts
def ring_seg(V, F, n, rings):
    ang = np.array([i % n if i < n*rings else -1 for i in range(len(V))]); o = []
    for f in F: a = sorted({ang[i] for i in f if ang[i] >= 0}); o.append(a[0] if len(a) == 1 or a[1]-a[0] == 1 else a[-1])
    return np.array(o)
def ring(c, rx, rz, n=7, rot=0.): return A(*[(c[0]+rx*np.sin(a), c[1], c[2]+rz*np.cos(a)) for a in np.arange(n)/n*2*np.pi+rot])
def leg(M, nm, rs, bone, fur, sock, marks=(), mark=None, thigh=None, sock_y=.235):
    """rs: [(centre, rx, rz), ...] top->bottom, 7-gons staggered half a step. marks: [(angle deg, y, size)] painted diamonds. thigh: (y, z) emblem. sock: ramp below a zigzag at sock_y"""
    n = 7; V, F = loft([ring(c, rx, rz, n, (k % 2)*np.pi/n) for k, (c, rx, rz) in enumerate(rs)]); F = outward(V, F)
    cy, cc, rr = A(*[r[0][1] for r in rs])[::-1], A(*[r[0] for r in rs])[::-1], A(*[r[1:] for r in rs])[::-1]
    def paint(x):
        P, px = x['P'], x['texel']; y = P[:, 1]; cx = np.interp(y, cy, cc[:, 0]); z0 = np.interp(y, cy, cc[:, 2]); r = np.interp(y, cy, rr.mean(1)); a = np.arctan2(P[:, 0]-cx, P[:, 2]-z0)
        v = np.clip(light(x, .09)+.10*smooth(.75, .25, y), 0, 1); c = bevel(ramp(fur, v), x, .4); c = mix(c, fur[len(fur)//3][1], .3*(x['N'][:, 0] < -.5))
        for ang, sy, k in marks:
            q = np.c_[(a-np.radians(ang)+np.pi) % (2*np.pi)-np.pi, y]*[1, 1]; q[:, 0] *= r; d = poly_sd(q, star4((0, sy), .075*k, .145*k, .46)); c = put(c, ramp(mark, np.clip(.72+(q[:, 1]-sy)*1.2+(q[:, 0] > 0)*.13, 0, 1)), d, px)
        if thigh is not None:
            q = np.c_[P[:, 2]-thigh[1], P[:, 1]-thigh[0]]; on = np.where(x['N'][:, 0] > .15, 0, 9.); sk = q-np.c_[q[:, 1]*-.22, 0*q[:, 0]]
            c = put(c, ramp(mark, np.clip(.68+q[:, 1]*.9, 0, 1)), poly_sd(sk, star4((0, 0), .165, .27, .42))+on, px); c = put(c, np.ones(3)*.97, poly_sd(sk, star4((0, .01), .075, .125, .38))+on, px)
        edge = sock_y+zigzag((a/(2*np.pi)) % 1, 7, .045); return put(c, ramp(sock, light(x, .1)), y-edge, px)
    M.add(nm, V, F, paint, bone, res=1.15)
def paw(M, nm, cx, cz, bone, col):
    """block + three ridged toes, flat sole at y=0. col: ramp"""
    dark = lambda b: skin(col, b, .12, .4, col[-1][1]*.6+.4)
    b = [(-.165, 0, -.18), (-.215, 0, .06), (-.12, 0, .15), (.12, 0, .15), (.215, 0, .06), (.165, 0, -.18)]; t = [(-.14, .20, -.16), (-.18, .20, .05), (-.10, .235, .12), (.10, .235, .12), (.18, .20, .05), (.14, .20, -.16)]
    V, F = loft([A(*b)+[cx, 0, cz], A(*t)+[cx, 0, cz]]); M.add(nm, V, outward(V, F), dark(.1), bone)
    V = A(*b)+[cx, 0, cz]; M.add(nm, V, face_to(V, np.array([(0, 1, 5), (1, 4, 5), (1, 2, 4), (2, 3, 4)]), (0, -1, 0)), dark(-.1), bone, res=.3)
    for dx, z0, z1, w, h in [(-.14, .02, .20, .074, .17), (0, .06, .255, .076, .205), (.14, .02, .20, .074, .17)]:      # three toes with a ridge and a sloped nail face
        o = A(cx+dx, 0, cz); T = A((-w, 0, z0), (-w, h*.72, z0), (-w*.5, h, z0), (w*.5, h, z0), (w, h*.72, z0), (w, 0, z0)); f = A((-w*.85, 0, z1-.02), (-w*.85, h*.52, z1-.02), (-w*.42, h*.78, z1-.075), (w*.42, h*.78, z1-.075), (w*.85, h*.52, z1-.02), (w*.85, 0, z1-.02))
        V, F = loft([T+o, f+o], closed=False); F = np.vstack([F, [(6, 7, 11), (7, 10, 11), (7, 8, 10), (8, 9, 10)]]); M.add(nm+'.toes', V, outward(V, F, o+[0, h*.3, (z0+z1)/2]), dark(.17), bone)
def tail(M, nm, pts, bones, mirror, star, lat, bands, thick=.72, n=6):
    """pts: [(x, y, z, half height), ...] root..tip. lat: sideways axis of the section. bands: [(start 0..1, zigzag, ramp), ...] first start ignored. star: [(surface point, normal, size)]"""
    pts = [(A(*p[:3]), p[3]) for p in pts]; c = A(*[p for p, _ in pts]); d = unit(np.gradient(c, axis=0)); lat = unit(A(*lat)); rings = []
    for k in range(1, len(c)-1):
        up = unit(np.cross(lat, d[k])); s = unit(np.cross(d[k], up)); h = pts[k][1]; off = (k % 2)*np.pi/n
        rings.append(A(*[c[k]+up*h*np.cos(a)+s*h*thick*np.sin(a) for a in np.arange(n)/n*2*np.pi+off]))
    V, F = loft(rings, tip=c[-1], root=c[0], closed=True); F = outward(V, F); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; L /= L[-1]
    dn = cKDTree(np.vstack([c[i]+(c[i+1]-c[i])*q for i in range(len(c)-1) for q in np.linspace(0, 1, 200, endpoint=False)]+[c[-1]])); dl = np.r_[np.concatenate([L[i]+(L[i+1]-L[i])*np.linspace(0, 1, 200, endpoint=False) for i in range(len(L)-1)]), 1]
    def paint(x):
        P, px = x['P'], x['texel']; i = dn.query(P)[1]; t = dl[i]; ctr = dn.data[i]; k = np.array([np.interp(t, L, d[:, j]) for j in range(3)]).T; up = unit(np.cross(lat, unit(k))); sd = np.cross(unit(k), up)
        rel = unit(P-ctr); a = np.arctan2((rel*sd).sum(1), (rel*up).sum(1)); s = (a/(2*np.pi)) % 1; z = lambda th, am, ph=0: t-th-zigzag(s+ph, 6, am); v = light(x, .0, ao=.8, tri=.16, chip=.10); e = .012
        c_ = ramp(bands[0][2], v); top = .05*np.cos(a)
        for b_, (th, am, rm) in enumerate(bands[1:]): c_ = mix(c_, ramp(rm, v), smooth(-e, e, z(th, am, .08*(b_ % 2))+top))
        c_ = bevel(c_, x, .55, hexc('#e8e0ff'))
        for S0, nrm, r in star:
            S0 = A(*S0); nrm = unit(A(*nrm)); j = np.argmin(((ctr-S0)**2).sum(1)); ax = unit(k[j]-nrm*(k[j]@nrm)); ay = np.cross(nrm, ax); w = P-S0; sdv = poly_sd(np.c_[w@ax, w@ay], star4((0, 0), r*1.12, r*.9, .22, .5))+np.where(rel@nrm > .1, 0, 9.)
            c_ = mix(c_, np.ones(3), .22*smooth(.05, 0, sdv)); c_ = put(c_, np.ones(3), sdv, px)
        return c_
    def wt(V):
        i = dn.query(V)[1]; t = dl[i]*len(bones)-.5; o = []
        for q in t: a = int(np.clip(np.floor(q), 0, len(bones)-1)); b = min(a+1, len(bones)-1); f = float(np.clip(q-a, 0, 1)); w = {bones[a]: 1-f}; w[bones[b]] = w.get(bones[b], 0)+f; o.append(w)
        return o
    M.add(nm, V, F, paint, wt, mirror=mirror, res=.9)
def gem(M, nm, c, n, w, h, d, bone, col, back=False, mirror=False, frame=.70, lift=.35, deep=False):
    """diamond in a bevelled gold frame, facing n"""
    c = A(*c); n = unit(A(*n)); up = unit(A(0, 1, 0)-n*n[1]); s = np.cross(up, n); sg = [(0, 1), (1, 0), (0, -1), (-1, 0)]
    at = lambda k, z: A(*[c+s*w*k*a+up*h*k*b+n*z for a, b in sg])
    V, F = loft(([at(.80, -d*.9)] if deep else [])+[at(1.0, 0), at(.90, d*.55), at(frame, d*.50)]); M.add(nm, V, outward(V, F, c-n*d*2), gold, bone, mirror=mirror, occlude=False)
    V, F = loft([at(frame, d*.45), at(frame*.36, d*(1+lift))]); V = np.vstack([V]); F = np.vstack([outward(V, F, c-n*d), face_to(V, np.array([(4, 5, 6), (4, 6, 7)]), n)])
    M.add(nm+'.gem', V, F, col, bone, mirror=mirror, occlude=False, res=1.3)
def petal(M, nm, fc, fn, ang, r, w, back, col, b, bone):
    fn = unit(A(*fn)); fu = unit(A(0, 1, 0)-fn*fn[1]); fs = np.cross(fu, fn); hi = col[-1][1]*.5+.5
    d = fu*np.cos(ang)+fs*np.sin(ang); s = np.cross(d, fn); o = fc-fn*(.055 if back else 0)
    V = A(o+d*.02+fn*.01, o+d*r*.34-s*w*.90+fn*.02, o+d*r*.34+s*w*.90+fn*.02, o+d*r*.62-s*w*.84+fn*.03, o+d*r*.62+s*w*.84+fn*.03, o+d*r*.55+fn*.085, o+d*r+fn*.01)
    F = face_to(V, np.array([(0, 1, 5), (0, 5, 2), (1, 3, 5), (5, 4, 2), (3, 6, 5), (5, 6, 4)]), fn)
    def paint(x): t = x['t']; c = ramp(col, np.clip(light(x, b, tri=.10)+.16*(t-.5), 0, 1)); c = mix(c, col[0][1]*.6, .45*smooth(.25, .02, t)); c = mix(c, hi, .55*smooth(.05, .0, np.abs(x['s']-.5))*smooth(.2, .5, t)*(1-smooth(.7, 1, t))); return bevel(c, x, .5, hi)
    M.add(nm, V, F, paint, bone, A((0, .5), (.36, 0), (.36, 1), (.66, 0), (.66, 1), (.55, .5), (1, .5)), mirror=False, occlude=False, res=1.3)
    if not back: M.add(nm+'.back', V, np.array(face_to(V, np.array([(1, 6, 2)]), -fn)), skin(col, -.25), bone, mirror=False, occlude=False, res=.4)
def pearl(M, nm, c, fn, r, bone):
    fn = unit(A(*fn)); fu = unit(A(0, 1, 0)-fn*fn[1]); fs = np.cross(fu, fn)
    V = [c+fn*r*.95]+[c+fn*r*.35+(fu*np.cos(a)+fs*np.sin(a))*r*.92 for a in np.arange(5)/5*2*np.pi]; F = [(0, 1+i, 1+(i+1) % 5) for i in range(5)]
    V += [c-fn*r*.6+(fu*np.cos(a)+fs*np.sin(a))*r*.8 for a in np.arange(5)/5*2*np.pi]; F += [f for i in range(5) for f in ((1+i, 6+i, 1+(i+1) % 5), (6+i, 6+(i+1) % 5, 1+(i+1) % 5))]
    V = np.array(V); M.add(nm, V, outward(V, np.array(F), c), lambda x: ramp([(0, hexc('#a797ea')), (.5, hexc('#e6defe')), (1, np.ones(3))], light(x, .22, tri=.02, chip=0)), bone, mirror=False, occlude=False, smooth_n=True)
def link(M, nm, c, h, w, r, ax, bone):
    """flat chain link: 6-gon ring, 3-sided wire"""
    up = A(0, 1, 0); nrm = np.cross(ax, up); rg = []
    for a in np.arange(6)/6*2*np.pi: d = up*np.cos(a)*h+ax*np.sin(a)*w; o = unit(d); rg.append(A(*[c+d+o*r*np.cos(b)+nrm*r*np.sin(b) for b in (0, 2.094, 4.189)]))
    V = np.vstack(rg); F = np.array([f for i in range(6) for j in range(3) for f in ((i*3+j, ((i+1) % 6)*3+j, i*3+(j+1) % 3), (((i+1) % 6)*3+j, ((i+1) % 6)*3+(j+1) % 3, i*3+(j+1) % 3))])
    T = V[F]; n = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); cen = T.mean(1); tube = np.array([rg[(f[0]//3)].mean(0)*.5+rg[(f[1]//3)].mean(0)*.5 for f in F]); s = ((cen-tube)*n).sum(1) < 0; F[s] = F[s][:, ::-1]
    M.add(nm, V, F, gold, bone, mirror=False, occlude=False)
def shingle(M, nm, c, r, rows, col, bone, length=.42, w=.38, lift=.16, thick=.28):
    """even overlapping fur over an ellipsoid (centre c, radii r), combed from the face to the nape. Built on the +X half, mirrored.
    rows: [(polar angle from +Z in degrees, [clock angles in degrees, 90 = top, 0 = side], brightness), ...] front row first; stagger the clock angles row to row"""
    c, r = A(*c), A(*r)
    for pol, clock, b in rows:
        for a in np.radians(clock):
            q = np.radians(pol); at = lambda q: A(np.sin(q)*np.cos(a), np.sin(q)*np.sin(a), np.cos(q)); mid = abs(np.cos(a)) < .05
            u = at(q); n = unit(u/r); t = unit((at(q+.05)-u)*r); root = c+u*r*.97; v, f, st = shard(root, root+t*length+n*lift*length, w, n, thick, .42); M.add(nm, v, f, leaf(col, b), bone, st, mirror=not mid)
# ------------------------------------------------------------------ motion
sn = lambda p, o=0.: float(np.sin(2*np.pi*(p-o)))
def sway(f, p, chains, amp, spd=1, lift=0.):
    """fan with travel: each joint lags the one before it, each chain lags its neighbour. chains: [([bones root..tip], phase lag, side -1|0|1), ...]"""
    for bn, o, m in chains:
        for j, b in enumerate(bn):
            a = amp*(1+.3*j); f[b] = dict(rotation=(a*.55*sn(p*spd, .12*j)+lift, 0, a*.8*sn(p*spd, .12*j+.1)) if m == 0 else (a*.7*sn(p*spd, .12*j+o)+lift*.6, m*a*.6*sn(p*spd, .12*j+o+.08), m*a*.3*sn(p*spd, .12*j+o)))
def trot(f, p, step=1.):
    """quadruped legs FLeg1-3 / BLeg1-3 _L/_R, diagonal pairs; ankles counter-rotate so soles stay level in stance. Wrap the clip in forge.ground_lock."""
    for s, o in (('_L', 0.), ('_R', .5)):
        w = sn(p, o); up = max(0, sn(p, o-.25))
        l1, l2 = (-20*w-10*up)*step, 34*up+6*max(0, -w); f['FLeg1'+s] = dict(rotation=(l1, 0, 0)); f['FLeg2'+s] = dict(rotation=(l2, 0, 0)); f['FLeg3'+s] = dict(rotation=(-(l1+l2)*(1-.75*up), 0, 0))      # soles stay level in stance
        w = sn(p, o+.5); up = max(0, sn(p, o+.25)); l1, l2 = (-18*w-12*up)*step, 28*up+4*w; f['BLeg1'+s] = dict(rotation=(l1, 0, 0)); f['BLeg2'+s] = dict(rotation=(l2, 0, 0)); f['BLeg3'+s] = dict(rotation=(-(l1+l2)*(1-.75*up), 0, 0))
