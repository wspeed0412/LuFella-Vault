#!/usr/bin/env python3
"""YUKINE, an ORIGINAL ADULT anime swordswoman (early 20s; elegant, tall: ~7 heads; ice theme, holds Frostfang).
python make_anime.py out_dir      needs numpy, Pillow, scikit-image, fast-simplification, scipy
Research behind every choice: references/anime_modeling.md
 - body/clothes: SDF shapes (smooth unions) -> marching cubes -> quadric decimation: one smooth surface per material
 - TOON RAMP: every vertex gets u = ramp(N.L) on its material row; the ramp texture has HARD steps + nearest filtering,
   so cel-shadow edges are crisp and CURVED inside triangles (works in any engine, also unlit / Roblox)
 - FACE: flat-lit (Guilty Gear Xrd: faces kept bright, no muddy nose/cheek shadows); eyes, brows, mouth, blush painted
   into a hi-res face texture and front-projected (flat-sheet eyes, not spheres)
 - HAIR: big tapered clumps (not strands) over a hair cap, two-tone + highlight ring
 - OUTLINE: inverted hull (smooth-normal push, flipped winding, dark colour) as its own skinned mesh
Y up, faces +Z, feet at y = 0, height ~5.2 units (about 6 heads).
"""
import sys, os, io, math, json, numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdf import *
import glbw
out = sys.argv[1] if len(sys.argv) > 1 else "anime_out"; os.makedirs(out, exist_ok=True)
RNG = np.random.default_rng(7)

# ---------------------------------------------------------------- palette: toon ramp rows (shadow, base, highlight)
MATS = {   # name: (deep/shadow, base, highlight, shadow threshold, highlight threshold)
    "skin":   ("#eaa79c", "#ffe6da", "#ffe6da", -.05, 2),
    "hair":   ("#8ea4e0", "#e9f0ff", "#ffffff", .08, .86),
    "hairtip":("#4f78d8", "#8cc4ff", "#c8ecff", .08, .86),
    "white":  ("#a9b8e0", "#f5f8ff", "#ffffff", .05, .9),
    "navy":   ("#121a42", "#26346f", "#40549e", .05, .85),
    "black":  ("#0c0d1a", "#1f2138", "#3c4066", .05, .8),
    "ice":    ("#2a6ccc", "#58b2ff", "#b4e6ff", .05, .8),
    "silver": ("#6d7898", "#c6d0e8", "#ffffff", .05, .7),
    "ribbon": ("#1f4fb8", "#3d86f0", "#8cc8ff", .05, .8),
    "dark":   ("#2a1e3a", "#3c2c52", "#3c2c52", .05, 2),
}
ML = list(MATS); TS = 2048; ROWH = 16
KEY = nrm(A(-.38, .48, .79))                       # one fixed key light, upper left front (anime convention)
hexc = lambda h: tuple(int(h[i:i+2], 16) for i in (1, 3, 5))
atlas = Image.new("RGB", (TS, TS), (255, 255, 255)); dr = ImageDraw.Draw(atlas)
for mi, m in enumerate(ML):
    sh, ba, hi, t1, t2 = MATS[m]
    for x in range(1024):
        d = x/1023*2 - 1; c = sh if d < t1 else ba if d < t2 else hi
        dr.line((x, mi*ROWH, x, mi*ROWH + ROWH - 1), fill=hexc(c))
# HAIR GRADIENT block: 24 rows from the hair ramp to the hair-tip ramp (v follows the clump parameter -> stepped gradient)
GY = 256
for j in range(24):
    f = (j/23)**1.2
    for x in range(1024):
        d = x/1023*2 - 1; k = 0 if d < MATS["hair"][3] else 1 if d < MATS["hair"][4] else 2
        c0, c1 = hexc(MATS["hair"][k]), hexc(MATS["hairtip"][k])
        atlas.putpixel((x, GY + j*4), tuple(int(a + (b - a)*f) for a, b in zip(c0, c1)))
    for yy in range(1, 4): atlas.paste(atlas.crop((0, GY + j*4, 1024, GY + j*4 + 1)), (0, GY + j*4 + yy))
def hair_v(T, N):
    j = np.clip((T - .42)/.58, 0, 1)*23.99; return (GY + np.floor(j)*4 + 2)/TS
def ramp_uv(mat, N, shade_bias=0.0):
    d = np.clip(N @ KEY + shade_bias, -1, 1); mi = ML.index(mat)
    return np.stack([(d + 1)/2*1023/TS + .5/TS, np.full(len(d), (mi*ROWH + ROWH/2)/TS)], 1)

PRIMS = []                                       # (name, V, F, N, UV, bone-weights fn tag)
def add(name, V, F, mat, N=None, UV=None, part="body"):
    N = vnormals(V, F) if N is None else N
    PRIMS.append(dict(name=name, V=V, F=F, N=N, UV=ramp_uv(mat, N) if UV is None else UV, mat=mat, part=part))

# ---------------------------------------------------------------- HEAD (anime: round cranium, flat face, small pointed chin)
HC = A(0, 4.80, -.03)                                    # cranium centre
def head_sdf(P):
    d = ell(P, HC, A(.395, .415, .405))
    d = smin(d, rcone(P, (0, 4.66, .05), (0, 4.315, .165), .285, .042), .15)      # jaw cone to a slightly longer, adult chin
    d = smin(d, ell(P, A(0, 4.57, .10), A(.275, .18, .25)), .1)                     # cheeks (less round than a child)
    d = smin(d, ell(P, A(0, 4.535, .355), A(.022, .04, .03)), .03)                  # tiny nose
    for s in (1, -1): d = smin(d, ell(P, A(s*.375, 4.63, -.04), A(.045, .095, .065)), .03)   # ears (mostly under hair)
    d = np.maximum(d, -(P[..., 2] - (.40 + .0*P[..., 1])) * 0 - 1) if False else d
    return d
Pg, o = grid((-.5, 4.2, -.5), (.5, 5.3, .5), .0085)
HV, HF = mesh_from(head_sdf(Pg), o, .0085, target=5200, smooth=1)
HN = vnormals(HV, HF)
# split: FACE triangles (front, between chin and hairline) get the projected face texture, the rest the skin ramp
FX0, FX1, FY0, FY1 = -.36, .36, 4.24, 4.96
cen = HV[HF].mean(1); fn = HN[HF].mean(1)
isface = (fn[:, 2] > .2) & (cen[:, 2] > .05) & (np.abs(cen[:, 0]) < .345) & (cen[:, 1] > 4.27) & (cen[:, 1] < 4.93)
def sub(V, F, N, sel):
    Fs = F[sel]; used = np.unique(Fs); remap = -np.ones(len(V), int); remap[used] = np.arange(len(used))
    return V[used], remap[Fs], N[used]
fV, fF, fN = sub(HV, HF, HN, isface)
fUV = np.stack([((fV[:, 0] - FX0)/(FX1 - FX0))*1024/TS, (1024 + (FY1 - fV[:, 1])/(FY1 - FY0)*1024)/TS], 1)
add("face", fV, fF, "skin", fN, fUV, part="head")
sV, sF, sN = sub(HV, HF, HN, ~isface); add("headskin", sV, sF, "skin", sN, part="head")

# ---------------------------------------------------------------- FACE TEXTURE (1024 x 1024 = face box FX/FY), drawn 3x then reduced
SS = 3; FW = 1024*SS
face = Image.new("RGB", (FW, FW), hexc(MATS["skin"][1])); fd = ImageDraw.Draw(face)
def fpx(x, y): return ((x - FX0)/(FX1 - FX0)*FW, (FY1 - y)/(FY1 - FY0)*FW)
def eye(cx, side):
    """side = +1 character's left (image right). Anime eye: tall iris, heavy upper lash with outer wing, lid shadow."""
    ex, ey = fpx(cx, 4.61); W_, H_ = .165/(FX1 - FX0)*FW, .125/(FY1 - FY0)*FW        # ADULT: longer, narrower (half-lidded)
    def P(u, v): return (ex + side*u*W_/2, ey - v*H_/2)          # u: -1 inner .. +1 outer, v: -1 bottom .. +1 top
    upper = [P(-1.0, -.05), P(-.7, .5), P(-.25, .78), P(.25, .82), P(.7, .7), P(1.05, .5), P(1.25, .45)]      # flatter lid, lifted outer corner
    lower = [P(1.05, .3), P(.75, -.55), P(.2, -.9), P(-.35, -.85), P(-.8, -.45), P(-1.0, -.05)]
    mask = Image.new("L", face.size); ImageDraw.Draw(mask).polygon(upper + lower, fill=255)
    lay = Image.new("RGB", face.size, (255, 255, 255)); ld = ImageDraw.Draw(lay)
    # iris: vertical gradient deep navy -> ice blue -> pale cyan, darker rim, pupil, sparkle strokes
    ix, iy = P(.02, .05); iw, ih = W_*.33, H_*.68          # iris taller than the opening: the lid cuts its top
    for k in range(60):
        f = k/59; col = tuple(int(a + (b - a)*f) for a, b in zip((22, 34, 104), (40, 120, 230))) if f < .55 else \
            tuple(int(a + (b - a)*(f - .55)/.45) for a, b in zip((40, 120, 230), (150, 230, 255)))
        y0 = iy - ih + 2*ih*f; ld.rectangle((ix - iw, y0, ix + iw, y0 + 2*ih/59 + 2), fill=col)
    im = Image.new("L", face.size); ImageDraw.Draw(im).ellipse((ix - iw, iy - ih, ix + iw, iy + ih), fill=255)
    lay2 = Image.new("RGB", face.size, (255, 255, 255)); lay2.paste(lay, (0, 0), im); lay = lay2; ld = ImageDraw.Draw(lay)
    ld.ellipse((ix - iw, iy - ih, ix + iw, iy + ih), outline=(16, 22, 70), width=int(9*SS/3*2))
    ld.ellipse((ix - iw*.42, iy - ih*.38, ix + iw*.42, iy + ih*.45), fill=(14, 20, 62))                   # pupil
    for a in (-.5, -.15, .2, .55):                                                                  # light strokes in the lower iris
        ld.line((ix + iw*.55*a, iy + ih*.25, ix + iw*.8*a, iy + ih*.8), fill=(170, 235, 255), width=int(6*SS/3*2))
    ld.polygon([P(-1, .05), P(-.75, .62), P(-.3, .92), P(.2, .95), P(.62, .78), P(.95, .42), P(.9, .2), P(.4, .5), P(-.2, .55), P(-.8, .2)],
               fill=None)
    # upper-lid shadow on the white + iris top (soft blue-grey band, anime staple)
    sh = Image.new("L", face.size); ImageDraw.Draw(sh).polygon([P(-1, .05), P(-.75, .62), P(-.3, .92), P(.2, .95), P(.62, .78), P(.95, .42),
                                                              P(.95, .2), P(.5, .45), P(0, .55), P(-.5, .42), P(-.9, .1)], fill=110)
    lay = Image.composite(Image.new("RGB", face.size, (70, 90, 170)), lay, sh)
    ld = ImageDraw.Draw(lay)
    hx, hy = P(-.22, .28); ld.ellipse((hx - W_*.075, hy - H_*.1, hx + W_*.075, hy + H_*.1), fill=(255, 255, 255))     # small elegant catch-light
    hx, hy = P(.28, -.45); ld.ellipse((hx - W_*.03, hy - H_*.04, hx + W_*.03, hy + H_*.04), fill=(230, 248, 255))
    face.paste(lay, (0, 0), mask)
    # heavy upper lash line with outer wing + inner tick, thin lower lash at the outer corner, lid crease
    LASH = (32, 22, 48); wdt = lambda f: int((10 + 22*f)*SS/3*2)
    pts = upper + [P(1.55, .62)]                                               # long cat-eye wing
    for i in range(len(pts) - 1): fd.line((pts[i], pts[i + 1]), fill=LASH, width=wdt(i/(len(pts) - 2)), joint="curve")
    fd.polygon([P(.8, .74), P(1.6, .66), P(1.1, .38)], fill=LASH)                                            # wing
    fd.line((P(1.0, .62), P(1.42, .86)), fill=LASH, width=int(6*SS/3*2))                                     # extra lash flick
    fd.line((P(-1.0, .05), P(-1.08, -.08)), fill=LASH, width=int(8*SS/3*2))                                 # inner corner tick
    fd.line((P(.95, -.05), P(.75, -.55), P(.45, -.75)), fill=(120, 80, 110), width=int(6*SS/3*2), joint="curve")   # lower lash (soft)
    fd.line((P(-.5, 1.12), P(0, 1.2), P(.6, 1.12), P(1.0, .92)), fill=(205, 140, 135), width=int(5*SS/3*2), joint="curve")   # crease
for s in (-1, 1): eye(s*.138, s)
for s in (-1, 1):   # brows: thin, high, slightly arched, soft outer taper
    b = [fpx(s*.055, 4.735), fpx(s*.13, 4.752), fpx(s*.2, 4.755), fpx(s*.255, 4.735)]      # adult brows: lower, straighter
    for i in range(3): fd.line((b[i], b[i + 1]), fill=(120, 110, 160), width=int((12 - 3*i)*SS/3*2))
# mouth: small soft smile with a hint of open mouth, nose: tiny shade
m0, m1, m2, m3 = fpx(-.05, 4.405), fpx(-.01, 4.397), fpx(.03, 4.399), fpx(.058, 4.41)        # calm, confident closed smile
fd.line((m0, m1, m2, m3), fill=(160, 80, 90), width=int(6*SS/3*2), joint="curve")
fd.line((fpx(-.02, 4.382), fpx(.02, 4.382)), fill=(240, 175, 170), width=int(6*SS/3*2))         # lower-lip hint
fd.line((fpx(.004, 4.525), fpx(-.008, 4.505)), fill=(225, 160, 150), width=int(6*SS/3*2))
# blush: soft pink ovals + 3 hatch strokes each
bl = Image.new("L", face.size); bd = ImageDraw.Draw(bl)
for s in (-1, 1):
    cx, cy = fpx(s*.18, 4.5); bd.ellipse((cx - 150, cy - 50, cx + 150, cy + 50), fill=55)      # faint blush only
bl = bl.filter(ImageFilter.GaussianBlur(40)); face = Image.composite(Image.new("RGB", face.size, (255, 160, 165)), face, bl); fd = ImageDraw.Draw(face)
atlas.paste(face.resize((1024, 1024), Image.LANCZOS), (0, 1024))

# ---------------------------------------------------------------- HAIR: cap + clumps (bangs, side locks, back, high ponytail, ahoge)
def cap_sdf(P):
    d = ell(P, HC + A(0, .02, -.01), A(.43, .445, .44))
    d = np.maximum(d, -ell(P, A(0, 4.48, .42), A(.33, .36, .3)))       # open the face
    d = np.maximum(d, -(P[..., 1] - 4.33))                              # no cap below the nape line
    return d
Pg, o = grid((-.52, 4.25, -.55), (.52, 5.32, .52), .011)
cV, cF = mesh_from(cap_sdf(Pg), o, .011, target=2200, smooth=1); add("haircap", cV, cF, "hair", part="head")
HAIR = []                                            # (ctrl, width, thickness, material)
for x, tip_y, w, bend in [(-.27, 4.75, .12, -.03), (-.18, 4.70, .12, -.02), (-.085, 4.665, .11, .0), (.0, 4.72, .10, .01),
                          (.09, 4.665, .11, .02), (.18, 4.70, .12, .03), (.27, 4.76, .12, .04), (-.05, 4.77, .09, .0), (.13, 4.75, .09, .0)]:
    root = A(x*.55, 5.13, .2); mid = A(x*1.02 + bend, 5.02, .45); tip = A(x*1.08 + bend*2, tip_y, .425 - abs(x)*.25)
    HAIR.append(([root, mid, tip], w*1.15, .05, "hair"))                       # bangs over the forehead (stop at the brows/eyes)
for s in (-1, 1):
    HAIR.append(([A(s*.25, 5.05, .15), A(s*.43, 4.75, .22), A(s*.39, 4.3, .2), A(s*.31, 3.72, .17)], .15, .055, "hair"))   # long side locks
    HAIR.append(([A(s*.3, 5.0, .05), A(s*.46, 4.7, .1), A(s*.43, 4.3, .06)], .16, .06, "hair"))
    for k in range(3):                                                                                                      # back/side volume
        a = math.radians(100 + k*28)*s
        HAIR.append(([A(math.sin(a)*.25, 5.12, math.cos(a)*.25 - .03), A(math.sin(a)*.47, 4.82, math.cos(a)*.47 - .03),
                      A(math.sin(a)*.44, 4.36 - k*.04, math.cos(a)*.44 - .03)], .22, .07, "hair"))
TIE = A(0, 5.0, -.42)
for k, (dx, ln, w) in enumerate([(0, 1.4, .24), (-.12, 1.25, .2), (.12, 1.28, .2), (-.06, 1.05, .19), (.07, 1.0, .19), (-.19, .85, .16), (.18, .9, .16), (0, .7, .2), (-.1, .55, .17), (.1, .6, .17)]):
    HAIR.append(([TIE + A(dx*.3, .02, .02), TIE + A(dx*.8, .15, -.25), TIE + A(dx*1.4, -ln*1.3*.45, -.5), TIE + A(dx*1.0 + .04, -ln*1.3, -.34)], w*.78, w*.56, "hair"))      # ROUND ponytail clumps (flat ribbons read paper-thin from the side)   # ponytail
for ci, (ctrl, w, th, mat) in enumerate(HAIR):
    V, F, T = clump(ctrl, w, th, HC if ctrl[0][2] > -.3 else TIE + A(0, .3, .2), n=12, sides=7)
    N = vnormals(V, F); uv = ramp_uv("hair", N)
    uv[:, 1] = hair_v(T, N)                                             # white -> ice-blue TIPS (stepped anime gradient)
    add("hair%d" % ci, V, F, mat, N, uv, part="pony" if ctrl[0][2] <= -.38 else "head")
# hair tie: ice crystal ring + bow (accent), crystal hairpin on the left bang
tieV, tieF = mesh_from(rcone(grid((-.2, 4.85, -.6), (.2, 5.15, -.25), .008)[0], (0, 5.0, -.36), (0, 5.0, -.5), .085, .085), A(-.2, 4.85, -.6), .008, target=600)
add("tie", tieV, tieF, "ribbon", part="head")

# ---------------------------------------------------------------- BODY (skin base): ~6 heads, slim teen proportions, A-pose arms
SH = A(.33, 3.96, -.02); dA = nrm(A(math.sin(math.radians(38)), -math.cos(math.radians(38)), 0.0))
EL = SH + dA*.76; WR = EL + nrm(dA + A(0, 0, .12))*.66; HAND = WR + dA*.16
HIP = A(.17, 2.92, 0); KNEE = A(.16, 1.56, .02); ANK = A(.16, .22, -.03)      # natural stance, feet slightly apart
def body_sdf(P, arms=True, legs=True, torso=True):
    d = np.full(P.shape[:-1], 9.0)
    if torso:
        d = rcone(P, (0, 4.42, -.03), (0, 3.98, -.02), .072, .085)                    # neck
        for c, r in [((0, 3.80, 0), (.29, .24, .2)), ((0, 3.56, 0), (.225, .22, .175)), ((0, 3.33, 0), (.18, .14, .15)),
                     ((0, 3.03, -.02), (.305, .22, .21)), ((0, 2.9, -.07), (.29, .17, .22))]:
            d = smin(d, ell(P, A(*c), A(*r)), .09)
        for s in (-1, 1):
            d = smin(d, ell(P, A(s*.1, 3.73, .11), A(.115, .1, .11)), .05)             # bust
            d = smin(d, ell(P, A(s*.3, 3.97, -.02), A(.15, .085, .11)), .07)             # shoulder caps
    for s in (-1, 1):
        m = A(s, 1, 1)
        if arms:
            d = smin(d, rcone(P, SH*m, EL*m, .102, .079), .05); d = smin(d, rcone(P, EL*m, WR*m, .081, .056), .03)
            ax = nrm(dA*m); side = nrm(np.cross(ax, A(0, 0, 1)))
            d = smin(d, oell(P, HAND*m, [ax, side, np.cross(ax, side)], (.12, .05, .085)), .03)
            d = smin(d, rcone(P, (WR + dA*.05 + A(0, 0, .07))*m, (WR + dA*.17 + A(0, 0, .1))*m, .025, .02), .02)   # thumb
        if legs:
            d = smin(d, rcone(P, HIP*m, KNEE*m, .205, .113), .08); d = smin(d, rcone(P, KNEE*m, ANK*m, .113, .066), .04)
            d = smin(d, ell(P, (KNEE + A(0, -.4, -.035))*m, A(.115, .27, .112)), .08)       # calf
            d = smin(d, rcone(P, (ANK + A(0, -.1, -.03))*m, (ANK + A(.01, -.16, .26))*m, .072, .056), .04)   # foot
    return d
Pg, o = grid((-1.4, -.02, -.4), (1.4, 4.45, .45), .016)
BS = body_sdf(Pg); bV, bF = mesh_from(BS, o, .016, target=12000, smooth=1); add("body", bV, bF, "skin")

# ---------------------------------------------------------------- OUTFIT: separate shells over the body (real clothing layers)
CH = .012
Pg, o = grid((-1.45, -.04, -.5), (1.45, 4.25, .5), CH)
def arm_d(P, s):
    m = A(s, 1, 1); d = smin(rcone(P, SH*m, EL*m, .102, .079), rcone(P, EL*m, WR*m, .081, .056), .03)
    return smin(d, rcone(P, (SH - A(.1, -.02, 0))*m, SH*m, .1, .084), .04)
def torso_d(P): return body_sdf(P, arms=False, legs=False)
def leg_d(P, s):
    m = A(s, 1, 1); d = smin(rcone(P, HIP*m, KNEE*m, .205, .113), rcone(P, KNEE*m, ANK*m, .113, .066), .04)
    return smin(d, ell(P, (KNEE + A(0, -.4, -.035))*m, A(.115, .27, .112)), .08)
def foot_d(P, s): m = A(s, 1, 1); return rcone(P, (ANK + A(0, -.1, -.03))*m, (ANK + A(.01, -.16, .26))*m, .072, .056)
def wrist_cut(P, s, off): m = A(s, 1, 1); return (P - WR*m) @ (dA*m) - off           # >0 beyond the wrist
def jacket_d(P):
    t = torso_d(P) - .03
    t = np.maximum(t, np.maximum(3.28 - P[..., 1], P[..., 1] - 4.05))      # tucked into the high-waisted trousers
    for s in (-1, 1): t = smin(t, np.maximum(arm_d(P, s) - .026, wrist_cut(P, s, -.02)), .02)
    return t
JD = jacket_d(Pg)
def shell(name, field, mat, target, part="body", smooth=1):
    V, F = mesh_from(field, o, CH, target=target, smooth=smooth); add(name, V, F, mat, part=part); return V, F
shell("jacket", JD, "white", 5000)
shell("placket", np.maximum(JD - .008, np.abs(Pg[..., 0]) - .03 + (Pg[..., 1] > 4.05)*9), "navy", 900)
for s in (-1, 1):
    shell("cuff%d" % s, np.maximum(arm_d(Pg, s) - .05 - np.clip(wrist_cut(Pg, s, -.12), 0, 1)*.25, np.abs(wrist_cut(Pg, s, -.07)) - .055), "ice", 900)
    shell("glove%d" % s, np.minimum(body_sdf(Pg, torso=False, legs=False) - .01, 9)*1 + np.maximum(0, -wrist_cut(Pg, s, -.12))*9 + (Pg[..., 0]*s < 0)*9, "white", 900)
    shell("sleeveband%d" % s, np.maximum(arm_d(Pg, s) - .03, np.abs((Pg - EL*A(s, 1, 1)) @ (dA*A(s, 1, 1)) + .18) - .02), "navy", 500)
neck = lambda P: rcone(P, (0, 4.42, -.03), (0, 3.98, -.02), .072, .085)
shell("collar", np.maximum(neck(Pg) - .04 + np.maximum(0, -Pg[..., 2] - .05)*-.3, np.maximum(3.98 - Pg[..., 1], Pg[..., 1] - 4.17 + Pg[..., 2]*.25)), "white", 1500)
shell("collartrim", np.maximum(neck(Pg) - .046, np.abs(Pg[..., 1] - 4.15 + Pg[..., 2]*.25) - .016), "navy", 700)
# LONG COAT skirt: flared shell from the waist to below the knee, open at the front (elegant silhouette)
CY0, CY1 = 3.24, 1.95
def coat_d(P):
    f = np.clip((CY0 - P[..., 1])/(CY0 - CY1), 0, 1); rx = .265 + .2*f; rz = .2 + .17*f
    e = np.sqrt((P[..., 0]/rx)**2 + ((P[..., 2] + .02)/rz)**2); d = np.abs((e - 1)*np.minimum(rx, rz)) - .013
    d = np.maximum(d, np.maximum(CY1 - P[..., 1], P[..., 1] - CY0))
    ang = np.abs(np.arctan2(P[..., 0], P[..., 2] + .02)); return np.maximum(d, (.30 + .25*f - ang)*.25)   # front opening widens downward
CD = coat_d(Pg)

# high-waisted tailored trousers (straight legs) + heeled ankle boots
def trouser_d(P):
    d = np.maximum(torso_d(P) - .038, P[..., 1] - 3.38)
    for s in (-1, 1):
        m = A(s, 1, 1); d = smin(d, rcone(P, (HIP + A(.01, .05, 0))*m, (ANK + A(.035, .02, 0))*m, .21, .135), .02)       # two distinct legs, gap below the crotch
    return np.maximum(d, .16 - P[..., 1])
TD = trouser_d(Pg); shell("trousers", TD, "navy", 4500)
shell("trousercrease", np.maximum(TD - .004, np.minimum(np.abs(Pg[..., 0] - HIP[0] - .01), np.abs(Pg[..., 0] + HIP[0] + .01)) - .006 + (Pg[..., 2] < .02)*9 + (Pg[..., 1] > 3.3)*9), "black", 900)
shell("belt", np.maximum(torso_d(Pg) - .055, np.abs(Pg[..., 1] - 3.36) - .04), "navy", 900)
for s in (-1, 1):
    m = A(s, 1, 1)
    boot = np.maximum(smin(rcone(Pg, (ANK + A(0, .25, 0))*m, ANK*m, .075, .068), foot_d(Pg, s) - .035, .05), -Pg[..., 1]) + (Pg[..., 0]*s < 0)*9
    shell("boot%d" % s, np.maximum(boot, Pg[..., 1] - .5), "dark", 1200)
    shell("sole%d" % s, np.maximum(foot_d(Pg, s) - .045, Pg[..., 1] - .04) + (Pg[..., 0]*s < 0)*9, "black", 500)
    shell("heel%d" % s, np.maximum(rcone(Pg, (ANK + A(0, -.06, -.08))*m, (ANK + A(0, -.23, -.09))*m, .045, .03), -Pg[..., 1]), "black", 300)
SY0, SY1, SRX, SRZ = 3.27, 2.5, (lambda f: .19 + .25*f**.75), (lambda f: .155 + .2*f**.75)
# bow at the collar, buckle, crystal hairpin
bz = surf_z(jacket_d, 0, 3.97) + .03
def bow_d(P):
    d = ell(P, A(0, 3.97, bz), A(.035, .035, .03))
    for s in (-1, 1):
        d = np.minimum(d, oell(P, A(s*.085, 3.99, bz - .01), [nrm(A(1, .25*s, 0)), A(0, 1, 0), A(0, 0, 1)], (.08, .045, .025)))
        d = np.minimum(d, rcone(P, (s*.02, 3.95, bz), (s*.07, 3.75, bz + .01), .03, .018))
    return d
Pb, ob = grid((-.22, 3.65, bz - .12), (.22, 4.1, bz + .12), .006)
bv, bf = mesh_from(bow_d(Pb), ob, .006, target=1500, smooth=1); add("bow", bv, bf, "ribbon")
kz = surf_z(lambda P: torso_d(P) - .055, 0, 3.36) + .015
Pb, ob = grid((-.1, 3.27, kz - .06), (.1, 3.45, kz + .06), .005)
bv, bf = mesh_from(ell(Pb, A(0, 3.36, kz), A(.06, .05, .022)), ob, .005, target=300); add("buckle", bv, bf, "silver")
bv, bf = mesh_from(ell(Pb, A(0, 3.36, kz + .02), A(.025, .035, .02)), ob, .005, target=200); add("buckle_gem", bv, bf, "ice")
Pb, ob = grid((-.4, 4.85, .2), (-.12, 5.15, .5), .005)
pin = np.minimum(oell(Pb, A(-.27, 4.98, .40), [nrm(A(1, 1.3, 0)), nrm(A(-1.3, 1, 0)), A(0, 0, 1)], (.09, .028, .022)),
                 oell(Pb, A(-.27, 4.98, .41), [nrm(A(1, -1.3, 0)), nrm(A(1.3, 1, 0)), A(0, 0, 1)], (.07, .024, .02)))
bv, bf = mesh_from(pin, ob, .005, target=500); add("hairpin", bv, bf, "ice", part="head")
# hide body skin that is fully covered by clothing (saves triangles, no poke-through)
def covered(P):
    d = np.minimum(jacket_d(P), 9)
    for s in (-1, 1):
        d = np.minimum(d, np.maximum(arm_d(P, s) - .026, wrist_cut(P, s, -.02)))
        d = np.minimum(d, body_sdf(P, torso=False, legs=False) - .01 + np.maximum(0, -wrist_cut(P, s, -.12))*9 + (P[..., 0]*s < 0)*9)
    return np.minimum(d, trouser_d(P))
bp = [p for p in PRIMS if p["name"] == "body"][0]; cov = covered(bp["V"]) < -.004

cov |= bp["V"][:, 1] < 3.34                                        # legs are fully clothed (trousers + boots): no skin below the waist
keep = ~cov[bp["F"]].all(1); bp["F"] = bp["F"][keep]
# bigger anime head: scale head + hair 1.15 about the chin/neck point (about 5.5 heads tall)
PIV = A(0, 4.30, .03)
def WY(y):
    y = np.asarray(y, float); return np.where(y <= 2.92, y*1.33, np.where(y <= 4.3, 2.92*1.33 + (y - 2.92)*1.08, 2.92*1.33 + 1.38*1.08 + (y - 4.3)))
def WP(P): P = np.array(P, float); P[..., 1] = WY(P[..., 1]); return P
for p in PRIMS:
    p["V"] = WP(p["V"])
    if p["part"] == "body": p["N"] = vnormals(p["V"], p["F"]); p["UV"] = ramp_uv(p["mat"], p["N"])     # re-shade the stretched parts

# ---------------------------------------------------------------- RIG: 22 bones, distance-to-bone-segment skin weights with side masks
def S_(v): return A(*v)
TIEW = S_(TIE)
RS = A(-1, 1, 1)
BONES = [("Hips", -1, A(0, 2.95, 0)), ("Spine", 0, A(0, 3.3, 0)), ("Chest", 1, A(0, 3.7, 0)), ("Neck", 2, A(0, 4.05, -.02)), ("Head", 3, A(0, 4.32, 0)),
         ("LeftUpperArm", 2, SH), ("LeftLowerArm", 5, EL), ("LeftHand", 6, WR),
         ("RightUpperArm", 2, SH*RS), ("RightLowerArm", 8, EL*RS), ("RightHand", 9, WR*RS),
         ("LeftUpperLeg", 0, HIP), ("LeftLowerLeg", 11, KNEE), ("LeftFoot", 12, ANK),
         ("RightUpperLeg", 0, HIP*RS), ("RightLowerLeg", 14, KNEE*RS), ("RightFoot", 15, ANK*RS),
         ("Pony1", 4, TIEW), ("Pony2", 17, TIEW + A(0, -.35, -.42)), ("Pony3", 18, TIEW + A(0, -.85, -.5)), ("Pony4", 19, TIEW + A(0, -1.3, -.42)),
         ("Root", -1, A(0, 0, 0))]
BONES = [(n, par, WP(pos)) for n, par, pos in BONES]
BI = {b[0]: i for i, b in enumerate(BONES)}
END = {"Head": A(0, 5.3, 0), "LeftHand": WR + dA*.25, "RightHand": (WR + dA*.25)*RS, "LeftFoot": ANK + A(0, -.16, .26), "RightFoot": (ANK + A(0, -.16, .26))*RS,
       "Pony4": TIEW + A(0, -1.7, -.3), "Root": A(0, .01, 0)}
END = {k: WP(v) for k, v in END.items()}
kids = {}
for i, (n, par, pos) in enumerate(BONES): kids.setdefault(par, []).append(i)
SEG = []
for i, (n, par, pos) in enumerate(BONES):
    ch = [c for c in kids.get(i, []) if not BONES[c][0].startswith(("Left", "Right", "Pony"))] or kids.get(i, [])
    SEG.append((pos, END.get(n, BONES[ch[0]][2] if ch else pos + A(0, .1, 0))))
def segd(P, a, b):
    ab = b - a; t = np.clip(((P - a) @ ab)/max(ab @ ab, 1e-9), 0, 1); return np.linalg.norm(P - (a + t[:, None]*ab), axis=1)
BODYB = [BI[n] for n in ("Hips", "Spine", "Chest", "Neck", "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm", "RightHand",
                         "LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "RightUpperLeg", "RightLowerLeg", "RightFoot")]
def weights(V, part, name):
    n = len(V); J = np.zeros((n, 4), int); W = np.zeros((n, 4))
    if part == "head": J[:, 0] = BI["Head"]; W[:, 0] = 1; return J, W
    cand = [BI["Pony1"], BI["Pony2"], BI["Pony3"], BI["Pony4"]] if part == "pony" else BODYB
    if name.startswith(("coat", "belt")): cand = [BI["Hips"], BI["Spine"], BI["LeftUpperLeg"], BI["RightUpperLeg"]]
    D = np.stack([segd(V, *SEG[b]) for b in cand], 1)
    for k, b in enumerate(cand):                                   # side masks: a left vertex never follows a right limb
        nm = BONES[b][0]
        if nm.startswith("Left"): D[V[:, 0] < -.04, k] = 9
        if nm.startswith("Right"): D[V[:, 0] > .04, k] = 9
    Wf = (1/(D + .015))**5
    if name.startswith("coat"): Wf[:, 2:] *= .35                 # skirt follows the legs softly (no tearing between the legs)
    o_ = np.argsort(-Wf, 1)[:, :4]; J = np.array(cand)[o_]; W = np.take_along_axis(Wf, o_, 1); W /= W.sum(1, keepdims=True)
    return J, W
def qax(ax, deg):
    ax = nrm(A(*ax)); h = math.radians(deg)/2; return np.array([*(ax*math.sin(h)), math.cos(h)])
def qmul(a, b):
    x1, y1, z1, w1 = a; x2, y2, z2, w2 = b
    return np.array([w1*x2 + x1*w2 + y1*z2 - z1*y2, w1*y2 - x1*z2 + y1*w2 + z1*x2, w1*z2 + x1*y2 - y1*x2 + z1*w2, w1*w2 - x1*x2 - y1*y2 - z1*z2])
def qrot(q, v):
    u = q[:3]; s = q[3]; return 2*(u @ v)*u + (s*s - u @ u)*v + 2*s*np.cross(u, v)
# HOLD pose (sword in the right hand, ready stance) -- the base of every clip
POSE = {"RightUpperArm": qmul(qax((0, 0, 1), 30), qax((1, 0, 0), -18)), "RightLowerArm": qax((1, 0, 0), -62),
        "RightHand": qax((0, 1, 0), -10), "LeftUpperArm": qmul(qax((0, 0, 1), -30), qax((1, 0, 0), -6)), "LeftLowerArm": qax((1, 0, 0), -22),
        "LeftUpperLeg": qax((0, 0, 1), 3), "RightUpperLeg": qax((0, 0, 1), -3), "Head": qax((0, 0, 1), -4)}
def clip(name, n, fps, fn):
    tracks = []
    for bi, (bn, par, pos) in enumerate(BONES):
        vals = np.array([qmul(POSE.get(bn, np.array([0, 0, 0, 1.])), fn(bn, i/(n - 1))) for i in range(n)])
        tracks.append((bi, "rotation", vals))
    return dict(fps=fps, n=n, tracks=tracks)
I0 = np.array([0, 0, 0, 1.])
def idle(bn, f):
    s = math.sin(2*math.pi*f); c = math.cos(2*math.pi*f)
    return {"Chest": qax((1, 0, 0), -1.5*s), "Spine": qax((0, 0, 1), .8*c), "Head": qax((0, 0, 1), 2*c), "Neck": qax((1, 0, 0), 1.2*s),
            "Pony1": qax((0, 0, 1), 4*c), "Pony2": qmul(qax((0, 0, 1), 6*math.cos(2*math.pi*f - .6)), qax((1, 0, 0), 3*s)),
            "Pony3": qax((0, 0, 1), 8*math.cos(2*math.pi*f - 1.2)), "Pony4": qax((0, 0, 1), 9*math.cos(2*math.pi*f - 1.8)),
            "LeftUpperArm": qax((0, 0, 1), -1.5*s), "RightUpperArm": qax((1, 0, 0), 1.5*s)}.get(bn, I0)
def ease(x): return x*x*(3 - 2*x)
def slash(bn, f):
    # anticipation (0-.35): raise + twist back; strike (.35-.5): fast diagonal cut; follow-through + recover (.5-1)
    a = ease(min(1, f/.35)); b = ease(np.clip((f - .35)/.15, 0, 1)); r = ease(np.clip((f - .55)/.45, 0, 1))
    up = a*(1 - b); cut = b*(1 - r)
    return {"RightUpperArm": qmul(qax((0, 0, 1), 85*up - 30*cut), qax((1, 0, 0), -60*up - 50*cut)),
            "RightLowerArm": qax((1, 0, 0), 40*up - 10*cut), "RightHand": qax((0, 0, 1), -30*up + 40*cut),
            "Chest": qax((0, 1, 0), 20*up - 35*cut), "Spine": qax((0, 1, 0), 10*up - 15*cut), "Head": qax((0, 1, 0), -12*up + 15*cut),
            "LeftUpperArm": qax((0, 0, 1), -30*up + 25*cut), "Pony1": qax((0, 1, 0), -15*up + 25*cut), "Pony2": qax((0, 1, 0), -10*up + 30*cut),
            "Pony3": qax((0, 1, 0), -8*up + 35*cut), "Pony4": qax((0, 1, 0), 40*cut), "LeftUpperLeg": qax((1, 0, 0), -15*cut), "RightUpperLeg": qax((1, 0, 0), 10*cut),
            "LeftLowerLeg": qax((1, 0, 0), 20*cut)}.get(bn, I0)
CLIPS = {"Idle": clip("Idle", 49, 20, idle), "Slash": clip("Slash", 29, 24, slash), "Rest": clip("Rest", 2, 20, lambda b, f: I0)}
# ---------------------------------------------------------------- FROSTFANG in the right hand (rigid child of RightHand, placed in REST pose)
import struct as _st
def read_glb(path):
    b = open(path, "rb").read(); jl = _st.unpack("<I", b[12:16])[0]; js = json.loads(b[20:20 + jl]); bin_ = b[20 + jl + 8:]
    def acc(i):
        a = js["accessors"][i]; v = js["bufferViews"][a["bufferView"]]; nc = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
        dt = {5126: np.float32, 5125: np.uint32}[a["componentType"]]
        return np.frombuffer(bin_[v["byteOffset"]:v["byteOffset"] + v["byteLength"]], dt).reshape(-1, nc) if nc > 1 else np.frombuffer(bin_[v["byteOffset"]:v["byteOffset"] + v["byteLength"]], dt)
    pr = js["meshes"][0]["primitives"][0]; iv = js["bufferViews"][js["images"][0]["bufferView"]]
    return acc(pr["attributes"]["POSITION"]).astype(float), acc(pr["attributes"]["NORMAL"]).astype(float), acc(pr["attributes"]["TEXCOORD_0"]).astype(float), \
        acc(pr["indices"]).reshape(-1, 3).astype(int), bin_[iv["byteOffset"]:iv["byteOffset"] + iv["byteLength"]]
SWORD = os.environ.get("SWORD_GLB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "icesword", "out", "ice_sword.glb"))
sV, sN, sUV, sF, sPNG = read_glb(SWORD)
SC = .56; grip = A(0, 1.0, 0)                                    # grip centre of Frostfang (sword space)
hand = WP((WR + dA*.13)*RS); dA_ = dA; dA = nrm(WP((WR + dA*.2)*RS) - WP(WR*RS))*RS
ax_up = nrm(A(0, 0, 1) - (dA*RS)*((dA*RS) @ A(0, 0, 1)))          # blade direction in REST pose: perpendicular to the hand, forward
ax_x = nrm(np.cross(dA*RS, ax_up)); ax_z = np.cross(ax_x, ax_up)
Rm = np.stack([ax_x, ax_up, ax_z], 1)                             # sword x,y,z -> world
swV = hand + ((sV - grip)*SC) @ Rm.T; swN = sN @ Rm.T; dA = dA_

# ---------------------------------------------------------------- EXPORT: meshes grouped (each < 20k tris for Roblox) + inverted-hull outlines
LOWER = ("coat", "trouser", "belt", "buckle", "boot", "sole", "heel")
GROUPS = {"Head": lambda p: p["part"] in ("head", "pony"), "Body": lambda p: p["name"] == "body",
          "OutfitUpper": lambda p: p["part"] == "body" and p["name"] != "body" and not p["name"].startswith(LOWER),
          "OutfitLower": lambda p: p["part"] == "body" and p["name"].startswith(LOWER)}
png = io.BytesIO(); atlas.save(png, "PNG"); atlas.save(os.path.join(out, "anime_atlas.png"))
prims = []; report = {}
for gname, sel in GROUPS.items():
    ps = [p for p in PRIMS if sel(p)]; Vs, Fs, Ns, UVs, Js, Ws, OV = [], [], [], [], [], [], []; off = 0
    for p in ps:
        J, W = weights(p["V"], p["part"], p["name"])
        Vs.append(p["V"]); Fs.append(p["F"] + off); Ns.append(p["N"]); UVs.append(p["UV"]); Js.append(J); Ws.append(W); off += len(p["V"])
        OV.append(p["V"] + p["N"]*(.0075 if p["part"] in ("head", "pony") and not p["name"].startswith("hair") else .011))
    V, F, N, UV, J, W = map(np.concatenate, (Vs, Fs, Ns, UVs, Js, Ws))
    prims.append(dict(mesh=gname, V=V, F=F, N=N, UV=UV, J=J, W=W, mat=0))
    prims.append(dict(mesh="Outline" + gname, V=np.concatenate(OV), F=F[:, ::-1], N=-N, UV=None, J=J, W=W, mat=1))
    report[gname] = len(F)
prims.append(dict(mesh="Frostfang", V=swV, F=sF, N=swN, UV=sUV, mat=2)); report["Frostfang"] = len(sF)
mats = [dict(name="Toon", pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=1),
             emissiveTexture=dict(index=0), emissiveFactor=[.55, .55, .55]),
        dict(name="Outline", pbrMetallicRoughness=dict(baseColorFactor=[.10, .08, .16, 1], metallicFactor=0, roughnessFactor=1)),
        dict(name="SwordToon", pbrMetallicRoughness=dict(baseColorTexture=dict(index=1), metallicFactor=.1, roughnessFactor=.26),
             emissiveTexture=dict(index=1), emissiveFactor=[.3, .3, .3])]
print("writing", os.path.abspath(os.path.join(out, "anime.glb"))); glbw.write(os.path.join(out, "anime.glb"), prims, mats, [png.getvalue(), sPNG], bones=BONES, clips=CLIPS,
           attach={"Frostfang": BI["RightHand"]}, name="Yukine")
import time; print("after write", os.path.getsize(os.path.join(out, "anime.glb")), time.ctime(os.path.getmtime(os.path.join(out, "anime.glb")))); print("tris per mesh", report, "(+ same again as outline meshes, sword has none)")
if os.environ.get("DBG"):
    for p in PRIMS:
        V = p["V"]; s = (np.abs(V[:, 0]) > .08) & (np.abs(V[:, 0]) < .3) & (V[:, 1] > 2.6) & (V[:, 1] < 2.95) & (V[:, 2] > .1)
        if s.any(): print(p["name"], p["mat"], s.sum(), V[s].max(0).round(3), V[s].min(0).round(3))
