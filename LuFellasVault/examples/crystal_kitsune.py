#!/usr/bin/env python3
"""Crystal kitsune from the user's sheet. 1 unit = 100 sheet pixels, ground y=0, faces +Z, its flower is on +X. python3 examples/crystal_kitsune.py out.glb [--fast]"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'forge'))
from kit import *
M = Model()
# ------------------------------------------------------------------ palette (sampled from the sheet)
C = {k: hexc(v) for k, v in dict(white='#f3f0ff', light='#ddd5fb', mid='#b9a9f0', shade='#8f7cda', deep='#6a55bd', pur='#6b3fe0', purL='#8f63f5', purD='#4524a8', ink='#24125c',
     inkL='#3d2391', lav='#c3a4f7', sky='#5aa9f5', skyL='#8fd3fd', skyD='#3b7fe0', gold='#e0a63a', goldL='#ffdf86', goldD='#8d5a1e').items()}
FUR = [(0, C['deep']), (.22, C['shade']), (.45, C['mid']), (.7, C['light']), (1, C['white'])]
PUR = [(0, hexc('#2a1470')), (.35, C['purD']), (.65, C['pur']), (1, C['purL'])]
fur = lambda x, b=0.: skin(FUR, b+.03)(x)
furb = lambda b: skin(FUR, b+.03); fshard = lambda b=0.: leaf(FUR, b)
purple = lambda b=0.: skin(PUR, b, .12, .35, C['lav']); dark = lambda b=0.: skin(DARK, b, .12, .4, hexc('#8d6ef0'))
BANDS = [(0, 0, shades('#321a94', '#5a30cf', '#7d4cf0')), (.27, .06, shades('#4a28b8', '#7f4fee', '#a478fb')), (.46, .07, shades('#7f5be0', '#b48ff8', '#ddc4ff')), (.58, .05, shades('#5a78e8', '#7fa0f6', '#adcafd')), (.66, .06, shades('#3b7fe0', '#5aa9f5', '#8fd3fd')), (.86, .05, shades('#3f9bee', '#7cccfb', '#b5ecff'))]
# ------------------------------------------------------------------ HEAD: loops run from the nose outward, 7 points each (top .. chin)
L1 = [(0, 1.855, 1.590), (.065, 1.84, 1.575), (.115, 1.79, 1.550), (.15, 1.73, 1.520), (.145, 1.655, 1.490), (.085, 1.60, 1.470), (0, 1.575, 1.475)]
L2 = [(0, 1.965, 1.395), (.085, 1.935, 1.370), (.165, 1.86, 1.330), (.265, 1.79, 1.270), (.29, 1.68, 1.240), (.19, 1.57, 1.210), (0, 1.53, 1.230)]
L3 = [(0, 2.27, 1.40), (.25, 2.20, 1.315), (.52, 2.10, 1.08), (.53, 1.87, 1.07), (.48, 1.69, 1.02), (.30, 1.53, 1.0), (0, 1.47, 1.02)]
L4 = [(0, 2.52, 1.24), (.27, 2.47, 1.14), (.58, 2.27, .84), (.63, 1.97, .80), (.56, 1.68, .76), (.33, 1.47, .75), (0, 1.40, .78)]
L5 = [(0, 2.64, .86), (.28, 2.59, .80), (.56, 2.33, .5), (.63, 1.98, .42), (.54, 1.64, .42), (.33, 1.42, .45), (0, 1.36, .45)]
L6 = [(0, 2.54, .42), (.28, 2.44, .38), (.47, 2.22, .2), (.50, 1.95, .13), (.44, 1.62, .18), (.28, 1.40, .28), (0, 1.36, .28)]
V, F = loft([A(*r) for r in (L1, L2, L3, L4, L5, L6)], tip=(0, 2.0, .05), root=(0, 1.70, 1.57), closed=False); F = outward(V, F, (0, 2.0, .7))
U = 281.; hp = lambda pts: [((265-a)/U, 2.275-(b-305)/U) for a, b in pts]            # sheet head crop -> head units (x mirrored to +)
EYE = outline(hp([(101, 339), (132, 348), (160, 351), (186, 364), (206, 387), (228, 424)]), hp([(228, 424), (195, 422), (160, 421), (136, 408), (118, 377), (101, 339)]))
IRIS = outline(hp([(127, 366), (150, 371), (173, 379), (194, 394), (212, 418)]), hp([(212, 417), (188, 419), (162, 416), (143, 402), (127, 366)]))
SLIT = outline(hp([(174, 379), (184, 390), (183, 404), (178, 419)]), hp([(178, 419), (162, 418), (163, 400), (174, 379)]))
P1 = hp([(163, 252), (182, 283), (188, 297), (160, 298), (134, 274)]); P2 = hp([(171, 303), (196, 311), (212, 337), (213, 353), (188, 336)]); P3 = hp([(112, 300), (138, 306), (124, 330), (104, 326)])
MOUTH = [((265-a)/U, 2.275-(b-305)/U) for a, b in [(203, 463), (217, 471), (239, 481), (265, 469)]]
def face(x):
    P, px = x['P'], x['texel']; c = ramp(FUR, np.clip(light(x, .10, ao=.6, tri=.05)+.16*smooth(.1, -.7, x['N'][:, 1])+.03, 0, 1)); q = np.c_[np.abs(P[:, 0]), P[:, 1]]; fr = P[:, 2] > .62
    c = bevel(c, x, .4); far = lambda s: np.where(fr, s, 9.)
    c = mix(c, C['mid'], .45*smooth(1.56, 1.42, P[:, 1])*fr)                              # chin shadow
    tone = lambda k: np.clip(.45+k*(x['N']@KEY), 0, 1)
    for p in (P1, P2, P3): c = mix(c, ramp([(0, C['purL']), (1, C['lav'])], np.clip((q[:, 1]-2.1)*3, 0, 1)), .85*smooth(px, -px, far(poly_sd(q, p))))
    d = far(poly_sd(q, star4((0, 2.285), .158, .245, .42))); c = put(c, ramp(PUR, np.clip(.62+(q[:, 1]-2.285)*1.1+(q[:, 0] < .02)*.08, 0, 1)), d, px)
    c = put(c, C['white'], far(poly_sd(q, star4((0, 2.30), .052, .09, .36))), px)
    e = far(poly_sd(q, EYE)); c = mix(c, C['shade'], .5*smooth(.035, 0, e)); c = put(c, mix(hexc('#1d0d4d'), hexc('#38208a'), smooth(.42, .57, q[:, 0])), e, px)
    i = far(poly_sd(q, IRIS)); h = np.clip((q[:, 1]-1.865)/.21, 0, 1)
    c = put(c, ramp([(0, hexc('#e3a8ff')), (.32, hexc('#b06cff')), (.68, hexc('#7a35ee')), (1, hexc('#3f179f'))], h), i, px)
    c = mix(c, ramp([(0, hexc('#ffe3ff')), (.55, hexc('#e2b2ff')), (1, hexc('#8c52f0'))], h), .85*smooth(.006, -.006, far(poly_sd(q, SLIT)))*smooth(0, -.004, i))
    hx = hp([(187, 394)])[0]; c = put(c, np.ones(3), far(np.hypot((q[:, 0]-hx[0])/.8, q[:, 1]-hx[1])-.019), px)
    hx = hp([(152, 396)])[0]; c = mix(c, hexc('#e9ccff'), .8*smooth(px, -px, far(np.hypot(q[:, 0]-hx[0], (q[:, 1]-hx[1])*.7)-.011)))
    c = put(c, hexc('#3a2280'), np.where(P[:, 2] > 1.0, line_sd(q, MOUTH, .0075), 9.), px)
    return c
M.add('head', V, F, face, 'Head', res=1.75)
nose = A((0, 1.875, 1.50), (.10, 1.872, 1.485), (.055, 1.785, 1.525), (0, 1.755, 1.53), (0, 1.845, 1.585), (.055, 1.848, 1.565))
F = np.array([(0, 1, 5), (0, 5, 4), (1, 2, 5), (5, 2, 4), (2, 3, 4)]); nose[:, 2] += .07; M.add('head.nose', nose, outward(nose, F, (0, 1.82, 1.50)), dark(.12), 'Head')
for r, t, w, u in [((0, 2.46, 1.22), (0, 2.82, 1.06), .30, (0, .3, 1)), ((.13, 2.48, 1.10), (.17, 2.72, .92), .20, (.3, .4, 1))]:
    v, f, s = shard(r, t, w, u, .25, .45); M.add('head.crest', v, f, fshard(.12), 'Head', s, mirror=r[0] > 0)
v, f, s = shard((0, 2.5, .75), (0, 2.80, .52), .34, (0, 1, .5), .2, .4); M.add('head.crest', v, f, fshard(.1), 'Head', s, mirror=False)

# ------------------------------------------------------------------ EARS
eb = [(.09, 2.50, .84), (.33, 2.42, 1.03), (.55, 2.42, .54), (.735, 2.40, .64), (.40, 2.42, .38)]
em = [(.17, 2.80, .78), (.37, 2.74, .95), (.56, 2.80, .60), (.755, 2.74, .64), (.49, 2.82, .44)]
eu = [(.33, 3.08, .725), (.46, 3.03, .82), (.57, 3.05, .65), (.69, 3.03, .645), (.56, 3.07, .56)]
V, F = loft([A(*r) for r in (eb, em, eu)], tip=(.585, 3.33, .68)); F = outward(V, F, (.45, 2.55, .75))
def ear(x):
    P, N = x['P'], x['N']; k = x['tri']; b = light(x, 0, tri=.08); col = np.zeros((len(P), 3)); y = P[:, 1]
    V0 = x['V']; seg = SEG[k]                               # 0 front-inner, 1 rim->cavity, 2 cavity->outer, 3 outer back, 4 inner back
    white = ramp(FUR, np.clip(b+.10, 0, 1)); dk = ramp(DARK, np.clip(b+.02, 0, 1)); cav = ramp([(0, hexc('#180b48')), (1, C['inkL'])], np.clip(b*.9, 0, 1)); pu = ramp(PUR, np.clip(b, 0, 1))
    z = y+zigzag(np.clip(P[:, 0]*2.2+P[:, 2], -9, 9) % 1, 4, .07)
    col = np.where((seg == 0)[:, None], mix(white, C['lav'], .8*smooth(3.10, 3.14, z)), col)
    col = np.where((seg == 4)[:, None], mix(white, pu, smooth(2.83, 2.85, z)), col); col = np.where((seg == 3)[:, None], dk, col)
    rim = np.where(seg == 1, x['s'], 1-x['s']); r = np.where((seg == 1)[:, None], mix(pu, white, .0), ramp(DARK, np.clip(b+.28, 0, 1)))
    col = np.where(((seg == 1) | (seg == 2))[:, None], mix(r, cav, smooth(.30, .33, rim)), col); return bevel(col, x, .35, C['lav'])
SEG = ring_seg(V, F, 5, 3); s = np.array([[0, {0: 0, 1: 0, 2: 1, 3: 0, 4: 0}[i % 5] if i < 15 else .5] for i in range(16)], float)
M.add('ears', V, F, ear, 'Ear_L', s, res=1.1)
for r, t, w, u, b in [((.57, 2.40, .78), (.60, 2.77, .78), .22, (.6, 0, 1), .12), ((.59, 2.28, .74), (.83, 2.66, .72), .24, (.5, -.2, 1), .1), ((.64, 2.2, .72), (.90, 2.47, .60), .20, (.4, -.2, 1), -.02)]:
    v, f, st = shard(r, t, w, u, .3, .4); M.add('ears.tuft', v, f, dark(b+.12), 'Ear_L' if t[1] > 2.7 else 'Head', st)

# ------------------------------------------------------------------ RUFF: shingled crystal leaves, traced off the side + back head views
R = [ # root, tip, width, up, brightness, full
 # cheeks (front layer)
 ((.50, 2.18, .78), (.90, 2.30, .56), .24, (.3, .5, 1), .10, 0), ((.52, 2.02, .82), (.93, 2.03, .60), .27, (.3, .3, 1), .06, 0),
 ((.50, 1.86, .84), (.88, 1.80, .58), .25, (.4, .1, 1), 0, 0), ((.46, 1.74, .84), (.74, 1.56, .66), .24, (.5, 0, 1), -.02, 0),
 # side layer, sweeping back
 ((.54, 2.32, .56), (.80, 2.32, .08), .34, (1, .4, 0), .10, 0), ((.58, 2.08, .60), (.90, 2.10, .06), .38, (1, .25, 0), .05, 0),
 ((.56, 1.82, .60), (.84, 1.72, .10), .36, (1, 0, 0), -.02, 0), ((.50, 1.62, .60), (.70, 1.40, .28), .32, (1, -.1, .1), -.10, 0),
 # back crown -> nape
 ((.22, 2.52, .50), (.44, 2.40, -.10), .38, (.3, 1, -.2), .14, 0), ((.38, 2.28, .28), (.64, 2.14, -.24), .38, (.7, .6, -.5), .06, 0),
 ((.36, 1.98, .16), (.62, 1.80, -.24), .38, (.7, .3, -1), -.04, 0), ((.36, 1.74, .18), (.56, 1.52, -.18), .36, (.6, .1, -1), -.16, 0),
 ((.17, 2.34, .32), (.28, 2.08, -.20), .36, (.2, .7, -1), .12, 0), ((.18, 1.98, .10), (.26, 1.68, -.24), .34, (.2, .4, -1), -.02, 0),
 # neck skirt over the collar
 ((.16, 1.55, .98), (.19, 1.25, 1.10), .27, (.1, 0, 1), .08, 0), ((.35, 1.55, .86), (.46, 1.27, .98), .28, (.6, 0, 1), .05, 0),
 ((.44, 1.58, .66), (.68, 1.38, .72), .28, (1, 0, .4), .02, 0), ((.44, 1.62, .42), (.70, 1.44, .34), .30, (1, .1, 0), .0, 0), ((.34, 1.66, .20), (.52, 1.52, -.04), .30, (.6, .5, -1), -.06, 0),
]
for r, t, w, u, b, full in R:
    v, f, st = shard(r, A(*t)+(A(*t)-A(*r))*.10, w*1.22, u, .3, .42); M.add('ruff', v, f, fshard(b), 'Chest' if t[1] < 1.6 and r[1] < 1.7 and w < .31 and r[1] > 1.5 and b > -.15 and r[0] < .45 else 'Head', st)
for r, t, w, u, b in [((0, 1.54, 1.02), (0, 1.22, 1.14), .26, (0, 0, 1), .1), ((0, 2.50, .40), (0, 2.18, -.10), .40, (0, .8, -1), .16), ((0, 2.26, .27), (0, 1.90, -.20), .36, (0, .4, -1), .05), ((0, 1.94, .10), (0, 1.52, -.20), .36, (0, .2, -1), -.12)]:
    v, f, st = shard(r, t, w, u, .28, .4); M.add('ruff', v, f, fshard(b), 'Chest' if r[2] > .9 else 'Head', st, mirror=False)

# ------------------------------------------------------------------ BODY (half loft, 6 points top..belly)
def sec(z, top, bot, w, zt=0): h = top-bot; return A((0, top, z-zt), (w*.62, top-h*.10, z-zt*.7), (w, top-h*.38, z-zt*.2), (w*.94, top-h*.66, z+zt*.2), (w*.55, bot+h*.06, z+zt*.6), (0, bot, z+zt*.7))
S = [sec(.86, 1.50, .70, .30, .02), sec(.70, 1.60, .56, .47, .05), sec(.36, 1.70, .60, .50), sec(0, 1.66, .74, .43), sec(-.34, 1.69, .84, .40), sec(-.62, 1.72, .84, .42), sec(-.84, 1.58, .96, .30)]
V, F = loft(S, tip=(0, 1.32, -.95), root=(0, 1.12, .98), closed=False); F = outward(V, F, (0, 1.2, 0))
TW = blend(2, [(-.55, 'Hips'), (-.1, 'Spine'), (.35, 'Chest')])
def body(x): return mix(fur(x, .05), C['shade'], .35*smooth(1.05, .70, x['P'][:, 1]))
M.add('body', V, F, body, TW)
nk = lambda y, z, rx, rz: A(*[(max(0, rx*np.sin(a)), y+.0*np.cos(a), z+rz*np.cos(a)) for a in np.linspace(0, np.pi, 5)])
V, F = loft([nk(1.22, .52, .44, .50), nk(1.66, .56, .42, .48)], closed=False); M.add('body.neck', V, outward(V, F, (0, 1.4, .55)), furb(-.14), blend(1, [(1.3, 'Chest'), (1.62, 'Head')]))
for r, t, w, u, b, bn in [((.17, .96, .88), (.20, .66, .92), .24, (.1, 0, 1), .0, 'Chest'), ((.45, 1.12, .76), (.55, .86, .86), .24, (.6, 0, 1), .06, 'Chest'), 
                         ((.40, 1.38, .18), (.60, 1.12, -.04), .30, (1, .2, 0), .04, 'Chest'), ((.17, 1.68, -.42), (.20, 1.86, -.78), .26, (.2, 1, .1), .1, 'Hips'), ((.32, 1.58, -.55), (.40, 1.66, -.88), .26, (.6, 1, 0), .06, 'Hips')]:
    v, f, st = shard(r, t, w, u, .25, .4); M.add('body.tuft', v, f, fshard(b), bn, st)
v, f, st = shard((0, .92, .90), (0, .42, .80), .42, (0, 0, 1), .25, .35); M.add('body.tuft', v, f, fshard(-.05), 'Chest', st, mirror=False)
for r, t, w, u, b in [((.50, 1.40, .36), (.76, .90, .22), .30, (1, .2, .2), .0), ((.44, 1.52, .20), (.62, 1.10, -.12), .28, (1, .3, 0), -.08)]:     # purple shoulder leaves
    v, f, st = shard(r, t, w, u, .30, .42); M.add('body.cape', v, f, purple(b), 'Chest', st)
v, f, st = shard((0, 1.60, .16), (0, 1.66, -.26), .30, (0, 1, 0), .2, .5); M.add('body.cape', v, f, purple(-.1), 'Chest', st, mirror=False)

# ------------------------------------------------------------------ LEGS + PAWS
leg(M, 'legs', [((.36, 1.24, .46), .17, .27), ((.385, .92, .46), .225, .27), ((.375, .60, .47), .20, .205), ((.38, .36, .485), .195, .185), ((.38, .14, .485), .20, .19)], blend(1, [(.18, 'FLeg3_L'), (.32, 'FLeg2_L'), (.44, 'FLeg2_L'), (.62, 'FLeg1_L'), (1.05, 'FLeg1_L'), (1.24, 'Chest')]), FUR, DARK, [(-3, .47, 1), (47, .48, .95), (97, .47, .8)], PUR)
leg(M, 'legs', [((.30, 1.56, -.50), .15, .22), ((.38, 1.28, -.52), .205, .345), ((.385, .96, -.58), .20, .30), ((.375, .70, -.74), .155, .20), ((.375, .42, -.80), .15, .165), ((.375, .14, -.78), .185, .19)],
    blend(1, [(.18, 'BLeg3_L'), (.34, 'BLeg2_L'), (.64, 'BLeg2_L'), (.90, 'BLeg1_L'), (1.35, 'BLeg1_L'), (1.56, 'Hips')]), FUR, DARK, [(92, .48, .95), (35, .47, .85)], PUR, thigh=(1.14, -.53))
paw(M, 'paws', .38, .50, 'FLeg3_L', DARK); paw(M, 'paws', .375, -.76, 'BLeg3_L', DARK)
for r, t, w, u, b, bn in [((.42, .92, .32), (.45, .80, .04), .28, (1, .2, 0), .06, 'FLeg1_L'), ((.40, .46, .36), (.43, .56, .15), .22, (1, .3, 0), .0, 'FLeg2_L'), ((.40, .28, .37), (.44, .34, .17), .20, (1, .3, 0), .02, 'FLeg2_L'),
                         ((.40, .48, -.86), (.42, .60, -1.08), .22, (1, .3, 0), -.05, 'BLeg2_L'), ((.40, .30, -.86), (.43, .38, -1.09), .21, (1, .3, 0), .0, 'BLeg2_L')]:
    v, f, st = shard(r, t, w, u, .3, .4); M.add('legs.tuft', v, f, fshard(b), bn, st)

# ------------------------------------------------------------------ TAILS: staggered 6-gon crystals along a traced side path
TB = lambda k, s='': [f'Tail{k}{j}{s}' for j in 'abc']
T_top = [(0, 1.42, -.62, 0), (0, 1.74, -.62, .23), (0, 2.08, -.78, .37), (0, 2.35, -1.04, .42), (0, 2.52, -1.34, .355), (0, 2.63, -1.60, .20), (0, 2.80, -1.86, 0)]
T_mid = [(.05, 1.46, -.70, 0), (.20, 1.58, -.90, .22), (.42, 1.70, -1.12, .36), (.66, 1.72, -1.37, .41), (.88, 1.62, -1.60, .355), (1.02, 1.40, -1.76, .20), (1.06, 1.02, -1.86, 0)]
T_low = [(.05, 1.38, -.72, 0), (.14, 1.30, -.92, .20), (.28, 1.18, -1.14, .325), (.42, 1.02, -1.34, .375), (.53, .80, -1.50, .32), (.57, .55, -1.59, .18), (.52, .20, -1.62, 0)]
tail(M, 'tails', T_top, TB(1), False, [((-.26, 2.46, -1.20), (-1, .35, -.1), .21), ((.26, 2.46, -1.20), (1, .35, -.1), .21)], (1, 0, 0), BANDS, .78)
tail(M, 'tails', T_mid, TB(2, '_L'), True, [((.80, 1.92, -1.52), (.45, .8, -.45), .20)], (.75, .15, .65), BANDS)
tail(M, 'tails', T_low, TB(3, '_L'), True, [((.55, 1.10, -1.46), (.6, .45, -.75), .19)], (.9, 0, .45), BANDS)

# ------------------------------------------------------------------ COLLAR: tilted band + gold rim, clasps, brooch
def band(a, dr, dy): z = .54+(.50+dr)*np.cos(a); return ((.535+dr)*np.sin(a), 1.30-.27*np.cos(a)*1.0+dy+.05*np.sin(a), z)
an = np.linspace(0, np.pi, 7); an[0] = 0
V, F = loft([A(*[band(a, dr, dy) for a in an]) for dr, dy in [(.0, -.15), (.07, -.10), (.085, .055), (.065, .10), (-.05, .115)]], closed=False)
for v in V[::7]: v[0] = 0
for v in V[6::7]: v[0] = 0
col_seg = lambda x: x['P']
def collar(x):
    h = x['t']; c = np.where((h < 2.02)[:, None], ramp(PUR, light(x, .06, tri=.14)), ramp(GOLD, light(x, .12, tri=.16))); a = x['s']
    wedge = np.abs(a-.40) < .05+.05*h/2; c = np.where((wedge & (h < 2.05))[:, None], ramp(GOLD, light(x, .02, tri=.2)), c); c = put(c, hexc('#3a1f8c'), np.abs(h-1.95)-.05, .02); return bevel(c, x, .6, hexc('#ffeebb'))
M.add('collar', V, outward(V, F, (0, 1.3, .54)), collar, 'Chest', np.c_[np.repeat(np.arange(5), 7), np.tile(an/np.pi, 5)])
# clasp: zigzag gold plate from the brooch round to the side
cl = lambda a, dr, dy: band(a, dr, dy)
V = A(cl(.22, .09, -.10), cl(.22, .09, .05), cl(.52, .10, -.17), cl(.50, .10, .10), cl(.80, .09, -.02), cl(.82, .09, .14), cl(.36, .17, -.03), cl(.60, .165, .02)); F = np.array([(0, 1, 6), (0, 6, 2), (1, 3, 6), (6, 3, 7), (6, 7, 2), (2, 7, 4), (3, 5, 7), (7, 5, 4)])
M.add('collar.clasp', V, outward(V, F, (0, 1.3, .54)), gold, 'Chest')
gem(M, 'collar.brooch', (0, 1.05, 1.11), (0, .10, 1), .265, .365, .10, 'Chest', ice, deep=True)

# ------------------------------------------------------------------ FLOWER + EARRING (one side only)
fc = A(.62, 2.40, .93); fn = unit(A(.72, .12, .69)); fu = unit(A(0, 1, 0)-fn*fn[1]); fs = np.cross(fu, fn)
for k in range(5): petal(M, 'flower', fc, fn, k*2*np.pi/5+.12, .335, .112, False, PUR, .20, 'Head')
for k in range(5): petal(M, 'flower', fc, fn, (k+.5)*2*np.pi/5+.12, .325, .095, True, PUR, -.30, 'Head')
for k in range(4): a = k*np.pi/2+.1; pearl(M, 'flower.pearl', fc+fn*.075+(fu*np.cos(a)+fs*np.sin(a))*.05, fn, .046, 'Head')
ec = fc+fn*.015+A(0, -.31, 0)
V, F = loft([A(*[ec+A(0, y, 0)+(fs*np.sin(a)+fn*np.cos(a))*.016 for a in np.arange(3)*2.0944]) for y in (.12, -.02)]); M.add('earring', V, outward(V, F), gold, 'Earring', mirror=False, occlude=False)
link(M, 'earring', ec+A(0, -.055, 0), .055, .042, .017, fs, 'Earring')
for sg in (1, -1): gem(M, 'earring', ec+A(0, -.265, 0)+fn*0, fn*sg, .095, .165, .05, 'Earring', amethyst, frame=.68)

# ------------------------------------------------------------------ SKELETON
B = [('Root', None, (0, 0, 0)), ('Hips', 'Root', (0, 1.35, -.50)), ('Spine', 'Hips', (0, 1.38, -.10)), ('Chest', 'Spine', (0, 1.38, .32)), ('Head', 'Chest', (0, 1.58, .50))]
for s, m in (('_L', 1), ('_R', -1)):
    B += [('Ear'+s, 'Head', (.42*m, 2.45, .72)), ('FLeg1'+s, 'Chest', (.37*m, 1.10, .46)), ('FLeg2'+s, 'FLeg1'+s, (.375*m, .50, .47)), ('FLeg3'+s, 'FLeg2'+s, (.38*m, .22, .48)), ('BLeg1'+s, 'Hips', (.36*m, 1.36, -.50)), ('BLeg2'+s, 'BLeg1'+s, (.38*m, .78, -.68)), ('BLeg3'+s, 'BLeg2'+s, (.375*m, .24, -.80))]
    for k, T in ((2, T_mid), (3, T_low)):
        for j, q in enumerate('abc'): p = T[(0, 2, 4)[j]]; B.append((f'Tail{k}{q}{s}', 'Hips' if j == 0 else f'Tail{k}{"abc"[j-1]}{s}', (p[0]*m, p[1], p[2])))
for j, q in enumerate('abc'): B.append((f'Tail1{q}', 'Hips' if j == 0 else f'Tail1{"abc"[j-1]}', T_top[(0, 2, 4)[j]][:3]))
B.append(('Earring', 'Head', tuple(fc+fn*.015+A(0, -.20, 0))))
CH = [(TB(1), 0, 0)]+[(TB(k, s_), o, m) for k, o in ((2, .18), (3, .36)) for s_, m in (('_L', 1), ('_R', -1))]
tails = lambda f, p, amp, spd=1, lift=0.: sway(f, p, CH, amp, spd, lift)
def idle(p):
    b = sn(p); f = {'Hips': dict(translation=(0, .008*b, 0)), 'Spine': dict(rotation=(.6*b, 0, 0)), 'Chest': dict(rotation=(-1.0*b, 0, 0)), 'Head': dict(rotation=(1.6*sn(p, .12), 3.0*sn(p, .3), 1.8*sn(p, .2))), 'Earring': dict(rotation=(0, 0, 6*sn(p*2, .2)))}
    tw = max(0, np.sin(np.pi*np.clip((p-.55)/.09, 0, 1)))-.45*max(0, np.sin(np.pi*np.clip((p-.64)/.08, 0, 1)))
    f['Ear_L'] = dict(rotation=(1.5*b, 0, -11*tw)); f['Ear_R'] = dict(rotation=(1.5*b, 0, 5*max(0, np.sin(np.pi*np.clip((p-.62)/.1, 0, 1)))))
    for s in ('_L', '_R'): f['FLeg1'+s] = dict(rotation=(.4*b, 0, 0), translation=(0, 0, 0))
    tails(f, p, 6.5); return f
def move(p):
    """four-beat trot-walk, diagonal pairs; paws counter-rotate so the soles stay level"""
    f = {'Hips': dict(translation=(0, .028+.022*sn(2*p, .1), 0), rotation=(1.2*sn(2*p), 3.5*sn(p), 2*sn(p, .1))), 'Spine': dict(rotation=(-1*sn(2*p, .1), -2*sn(p), -1*sn(p))), 'Chest': dict(rotation=(-1.2*sn(2*p, .15), -3.5*sn(p), -2*sn(p, .1))), 'Head': dict(rotation=(2.2*sn(2*p, .3), 2.4*sn(p), 1.2*sn(p))), 'Earring': dict(rotation=(14*sn(p, .2), 0, 6*sn(2*p)))}
    for s, m, o in (('_L', 1, 0.), ('_R', -1, .5)):
        f['Ear'+s] = dict(rotation=(-4+4*sn(2*p, .35), 0, 0))
    trot(f, p); tails(f, p, 8, 1, -3); return f
def grow(p):
    k = np.interp(p, [0, .14, .32, .46, .60, .76, 1], [1, .90, 1.24, 1.08, 1.15, 1.10, 1.0]); q = np.interp(p, [0, .14, .32, .46, .60, 1], [1, 1.10, .92, 1.04, .99, 1.0]); e = np.sin(np.pi*np.clip((p-.12)/.75, 0, 1))
    f = {'Root': dict(scale=(k*q, k/q**.5, k*q)), 'Head': dict(rotation=(-13*e+9*np.sin(np.pi*np.clip(p/.2, 0, 1)), 0, 0)), 'Chest': dict(rotation=(-3*e, 0, 0)), 'Earring': dict(rotation=(18*np.sin(p*28)*e, 0, 0)), 'Ear_L': dict(rotation=(6*e, 0, -6*e)), 'Ear_R': dict(rotation=(6*e, 0, 6*e))}; g = {}; tails(g, p, 9*e, 2, 7*e); f.update(g); return f
SOLES = {b+s: [(m*.38+x, 0, z0+z) for x in (-.2, .2) for z in (-.18, .255)] for b, z0 in (('FLeg3', .50), ('BLeg3', -.76)) for s, m in (('_L', 1), ('_R', -1))}
move = ground_lock(B, move, SOLES, 'Hips')
CLIPS = {'Idle': (4.0, 30, idle), 'Move': (.9, 30, move), 'Grow': (1.6, 30, grow)}
if __name__ == '__main__': build(M, sys.argv, B, CLIPS, 'CrystalKitsune')
