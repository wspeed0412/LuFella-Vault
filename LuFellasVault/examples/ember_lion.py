#!/usr/bin/env python3
"""Ember lion cub: second creature on the same kit (no reference sheet, numbers invented). python3 examples/ember_lion.py out.glb [--fast]"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'forge'))
from kit import *
M = Model()
FUR = shades('#a8552a', '#d98a45', '#f3b765', '#ffdb97', '#fff1cd'); MANE = shades('#5c1020', '#a3202a', '#dc4426', '#f97a2e', '#ffb450'); SOCK = shades('#2b0f1c', '#54202c', '#8a3a3c'); MARK = shades('#8c1c26', '#d23c28', '#ff7a35')
FIRE = [(0, 0, FUR[:4]), (.42, .05, shades('#a3202a', '#dc4426', '#f97a2e')), (.60, .07, shades('#e0552a', '#ff8f35', '#ffc05a')), (.80, .06, shades('#ffab3c', '#ffd766', '#fff3b0'))]
FIRE[0] = (0, 0, shades('#c47538', '#efae5e', '#ffdc9a'))
# head: broad and round, short blunt muzzle (loops nose -> back, 7 points top..chin)
L = [[(0, 1.80, 1.36), (.09, 1.79, 1.35), (.16, 1.74, 1.33), (.20, 1.66, 1.31), (.18, 1.57, 1.28), (.10, 1.51, 1.26), (0, 1.49, 1.27)],
     [(0, 1.93, 1.20), (.11, 1.91, 1.19), (.20, 1.83, 1.17), (.32, 1.72, 1.12), (.33, 1.58, 1.10), (.21, 1.46, 1.08), (0, 1.43, 1.10)],
     [(0, 2.24, 1.21), (.27, 2.20, 1.15), (.55, 2.08, .96), (.58, 1.82, .97), (.52, 1.60, .92), (.32, 1.43, .92), (0, 1.38, .92)],
     [(0, 2.50, 1.02), (.30, 2.46, .96), (.62, 2.24, .72), (.67, 1.90, .70), (.58, 1.58, .68), (.34, 1.38, .68), (0, 1.32, .70)],
     [(0, 2.56, .62), (.30, 2.50, .58), (.58, 2.24, .36), (.62, 1.90, .32), (.52, 1.58, .34), (.32, 1.36, .36), (0, 1.30, .36)]]
V, F = loft([A(*r) for r in L], tip=(0, 1.95, .02), root=(0, 1.64, 1.36), closed=False)
EYE = outline([(.60, 2.08), (.46, 2.10), (.30, 2.03), (.17, 1.87)], [(.17, 1.87), (.30, 1.83), (.45, 1.86), (.55, 1.95), (.60, 2.08)])
IRIS = outline([(.50, 2.03), (.40, 2.04), (.29, 1.98), (.215, 1.885)], [(.215, 1.885), (.31, 1.855), (.43, 1.88), (.50, 2.03)])
def face(x):
    P, px = x['P'], x['texel']; q = np.c_[np.abs(P[:, 0]), P[:, 1]]; far = lambda s: np.where(P[:, 2] > .55, s, 9.); c = bevel(ramp(FUR, np.clip(light(x, .06, ao=.6, tri=.05)+.12*smooth(.1, -.7, x['N'][:, 1]), 0, 1)), x, .4)
    c = mix(c, FUR[-1][1], .8*smooth(px, -px, far(poly_sd(q, [(0, 1.88), (.2, 1.80), (.36, 1.68), (.30, 1.5), (.1, 1.36), (0, 1.36)]))))
    for y, w in ((2.36, .16), (2.25, .11)): c = put(c, MARK[1][1], far(poly_sd(q, [(0, y-.05), (w, y+.05), (w*1.15, y+.09), (0, y+.02)])), px)
    c = put(c, MARK[2][1], far(poly_sd(q, [(.50, 1.80), (.62, 1.78), (.66, 1.72), (.54, 1.74)])), px); e = far(poly_sd(q, EYE)); c = mix(c, FUR[0][1], .5*smooth(.04, 0, e)); c = put(c, hexc('#2b0f1c'), e, px); i = far(poly_sd(q, IRIS)); h = np.clip((q[:, 1]-1.855)/.18, 0, 1)
    c = put(c, ramp(shades('#fff3a0', '#ffc22e', '#f07a1a', '#a02a1c'), h), i, px); c = put(c, hexc('#3a0f18'), np.maximum(far(np.hypot((q[:, 0]-.365)/.55, q[:, 1]-1.945)-.075), i), px); c = put(c, np.ones(3), far(np.hypot(q[:, 0]-.335, q[:, 1]-1.985)-.018), px)
    return put(c, hexc('#5a2028'), np.where(P[:, 2] > .95, line_sd(q, [(0, 1.70), (0, 1.60), (.10, 1.555), (.21, 1.60)], .008), 9.), px)
M.add('head', V, outward(V, F, (0, 1.95, .6)), face, 'Head', res=1.6)
n = A((0, 1.83, 1.33), (.11, 1.82, 1.31), (.05, 1.72, 1.36), (0, 1.69, 1.36), (0, 1.79, 1.42), (.06, 1.79, 1.40)); f = np.array([(0, 1, 5), (0, 5, 4), (1, 2, 5), (5, 2, 4), (2, 3, 4)]); M.add('head.nose', n, outward(n, f, (0, 1.77, 1.28)), skin(SOCK, .1), 'Head')
# round ears: rim + painted inside
er = lambda k, z: A(*[(.47+.20*k*np.cos(a), 2.44+.23*k*np.sin(a), z-.1*np.cos(a)) for a in np.linspace(-.35, np.pi+.1, 6)]); V, F = loft([er(.62, .76), er(1, .80), er(.9, .62)], closed=False); F = np.vstack([outward(V, F, (.47, 2.38, .72)), face_to(V, np.array([(0, i, i+1) for i in range(1, 5)]), (0, 0, 1)), face_to(V, np.array([(12, 12+i, 13+i) for i in range(1, 5)]), (0, 0, -1))])
M.add('ears', V, F, lambda x: np.where((x['tri'] >= 20)[:, None] & (x['N'][:, 2:] > 0), skin(SOCK, .1)(x), skin(FUR, .05)(x)), 'Ear_L')
# mane: two shingled fans of leaves on a clock face round the head
for row, (r0, r1, z0, z1, w, b) in enumerate([(.50, .90, .62, .42, .36, .10), (.44, .98, .36, .08, .42, -.08)]):
    for a in np.radians([82, 52, 22, -8, -38, -66] if row == 0 else [68, 36, 4, -26, -54]):
        d = A(np.cos(a), np.sin(a)); v, f, st = shard((d[0]*r0, 1.95+d[1]*r0*.95, z0), (d[0]*r1, 1.95+d[1]*r1*(.92 if a < 0 else .86), z1), w, (d[0]*.35, d[1]*.35, 1), .3, .42); M.add('mane', v, f, leaf(MANE, b), 'Head', st)
shingle(M, 'mane', (0, 1.92, .46), (.66, .64, .50), [(84, [70, 38, 6, -26], .08), (108, [90, 54, 22, -10, -42], .02), (134, [72, 30, -12, -54], -.05), (158, [90, 10, -90], -.12)], MANE, 'Head', .50, .44)
for rt, tp, w, up, b in [((0, 1.45, .95), (0, .92, .98), .36, (0, 0, 1), .10), ((0, 2.48, .75), (0, 2.90, .50), .34, (0, .2, 1), .14)]: v, f, st = shard(rt, tp, w, up, .3, .42); M.add('mane', v, f, leaf(MANE, b), 'Chest' if tp[1] < 1.2 else 'Head', st, mirror=False)
for rt, tp, w, up, b in [((.26, 1.42, .88), (.34, 1.02, .90), .32, (.4, 0, 1), .06), ((.46, 1.42, .62), (.64, 1.08, .58), .34, (1, 0, .3), .0)]: v, f, st = shard(rt, tp, w, up, .3, .42); M.add('mane', v, f, leaf(MANE, b), 'Chest' if rt[1] < 1.5 else 'Head', st)
# body, legs, tail
def sec(z, top, bot, w): h = top-bot; return A((0, top, z), (w*.62, top-h*.10, z), (w, top-h*.38, z), (w*.94, top-h*.66, z), (w*.55, bot+h*.06, z), (0, bot, z))
V, F = loft([sec(.76, 1.52, .66, .38), sec(.5, 1.62, .56, .50), sec(.1, 1.58, .62, .47), sec(-.34, 1.54, .70, .44), sec(-.68, 1.48, .78, .36)], tip=(0, 1.16, -.82), root=(0, 1.1, .90), closed=False)
M.add('body', V, outward(V, F, (0, 1.1, 0)), skin(FUR, .06), blend(2, [(-.5, 'Hips'), (-.05, 'Spine'), (.4, 'Chest')])); V, F = loft([ring((0, 1.25, .46), .40, .42, 8), ring((0, 1.62, .48), .38, .40, 8)]); M.add('body.neck', V, outward(V, F), skin(MANE, -.2), blend(1, [(1.28, 'Chest'), (1.6, 'Head')]), mirror=False)
leg(M, 'legs', [((.35, 1.20, .46), .17, .26), ((.39, .88, .46), .22, .25), ((.385, .52, .48), .20, .20), ((.39, .14, .49), .215, .20)], blend(1, [(.18, 'FLeg3_L'), (.32, 'FLeg2_L'), (.44, 'FLeg2_L'), (.62, 'FLeg1_L'), (1.0, 'FLeg1_L'), (1.2, 'Chest')]), FUR, SOCK, [(20, .50, .9), (80, .50, .9)], MARK)
leg(M, 'legs', [((.28, 1.42, -.46), .15, .22), ((.38, 1.14, -.48), .21, .32), ((.39, .82, -.54), .20, .27), ((.385, .48, -.70), .165, .18), ((.385, .14, -.68), .20, .20)], blend(1, [(.18, 'BLeg3_L'), (.32, 'BLeg2_L'), (.56, 'BLeg2_L'), (.80, 'BLeg1_L'), (1.2, 'BLeg1_L'), (1.42, 'Hips')]), FUR, SOCK, [(85, .46, .9)], MARK, thigh=(1.02, -.48))
paw(M, 'paws', .39, .52, 'FLeg3_L', SOCK); paw(M, 'paws', .385, -.66, 'BLeg3_L', SOCK)
T = [(0, 1.28, -.66, 0), (0, 1.32, -.92, .085), (0, 1.40, -1.16, .075), (0, 1.62, -1.36, .16), (0, 1.94, -1.46, .29), (0, 2.26, -1.42, .24), (0, 2.46, -1.30, .11), (0, 2.66, -1.30, 0)]
tail(M, 'tail', T, ['Tail1', 'Tail2', 'Tail3', 'Tail4'], False, [((-.2, 2.0, -1.46), (-1, .1, -.2), .13), ((.2, 2.0, -1.46), (1, .1, -.2), .13)], (1, 0, 0), FIRE, .8)
gem(M, 'brooch', (0, 1.22, 1.08), (0, .1, 1), .15, .20, .07, 'Chest', jewel(shades('#b0201c', '#ff5a26', '#ffb347', '#fff0b0'), '#fff6d0'), deep=True)
B = [('Root', None, (0, 0, 0)), ('Hips', 'Root', (0, 1.2, -.46)), ('Spine', 'Hips', (0, 1.25, -.05)), ('Chest', 'Spine', (0, 1.25, .34)), ('Head', 'Chest', (0, 1.5, .46))]
for s, m in (('_L', 1), ('_R', -1)): B += [('Ear'+s, 'Head', (.45*m, 2.36, .70)), ('FLeg1'+s, 'Chest', (.37*m, 1.06, .46)), ('FLeg2'+s, 'FLeg1'+s, (.385*m, .50, .48)), ('FLeg3'+s, 'FLeg2'+s, (.39*m, .22, .49)), ('BLeg1'+s, 'Hips', (.36*m, 1.2, -.46)), ('BLeg2'+s, 'BLeg1'+s, (.385*m, .66, -.62)), ('BLeg3'+s, 'BLeg2'+s, (.385*m, .24, -.70))]
B += [(f'Tail{k+1}', f'Tail{k}' if k else 'Hips', T[j][:3]) for k, j in enumerate((0, 2, 3, 5))]; CH = [(['Tail1', 'Tail2', 'Tail3', 'Tail4'], 0, 0)]
def idle(p): f = {'Hips': dict(translation=(0, .008*sn(p), 0)), 'Chest': dict(rotation=(-.8*sn(p), 0, 0)), 'Head': dict(rotation=(1.6*sn(p, .12), 3*sn(p, .3), 1.5*sn(p, .2))), 'Ear_L': dict(rotation=(0, 0, -5*max(0, sn(p, .3)))), 'Ear_R': dict(rotation=(0, 0, 5*max(0, sn(p, .5))))}; sway(f, p, CH, 9); return f
def move(p): f = {'Hips': dict(translation=(0, .02*sn(2*p, .1), 0), rotation=(1.2*sn(2*p), 3.5*sn(p), 0)), 'Chest': dict(rotation=(-1.2*sn(2*p, .15), -3.5*sn(p), 0)), 'Head': dict(rotation=(2.4*sn(2*p, .3), 2*sn(p), 0))}; trot(f, p); sway(f, p, CH, 11, 1, -3); return f
def grow(p): k = np.interp(p, [0, .14, .32, .46, .60, .76, 1], [1, .90, 1.24, 1.08, 1.15, 1.10, 1.]); e = np.sin(np.pi*np.clip((p-.12)/.75, 0, 1)); f = {'Root': dict(scale=(k, k, k)), 'Head': dict(rotation=(-14*e, 0, 0))}; sway(f, p, CH, 12*e, 2, 6*e); return f
SOLES = {b+s: [(m*.39+x, 0, z0+z) for x in (-.2, .2) for z in (-.18, .255)] for b, z0 in (('FLeg3', .52), ('BLeg3', -.66)) for s, m in (('_L', 1), ('_R', -1))}
if __name__ == '__main__': build(M, sys.argv, B, {'Idle': (4., 30, idle), 'Move': (.9, 30, ground_lock(B, move, SOLES, 'Hips')), 'Grow': (1.6, 30, grow)}, 'EmberLion')
