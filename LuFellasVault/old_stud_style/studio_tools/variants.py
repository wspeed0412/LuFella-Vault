#!/usr/bin/env python3
"""variants.py - rarity recolours of a finished stud-style pet GLB in one command (rig, clips, UVs, studs untouched).
python3 variants.py VAULT_DIR pet.glb OUT_DIR [golden,shadow,rainbow,frost,toxic]
Writes OUT_DIR/<stem>_<variant>.glb. Works on the baked vertex colours (COLOR_0, linear float VEC4): the per-vertex
brightness pattern (facet shade, baked light, colour zones) is kept and remapped onto the variant palette, so the cut-gem
look survives. The "flat" primitive (eyes, glow, bulbs) gets the variant's glow colour; textured "studs" get variant PBR.
"""
import sys, os, numpy as np
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "studio_tools"))
import glbio

def lin(h):
    c = np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)]); return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
def to_srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c*12.92, 1.055*c**(1/2.4)-.055)
def to_lin(c): c = np.clip(c, 0, 1); return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
def ramp(t, stops):
    """t (N,) in 0..1 -> linear colours from hex stops spread evenly."""
    S = np.array([lin(h) for h in stops]); x = np.clip(t, 0, 1)*(len(S)-1); i = np.minimum(x.astype(int), len(S)-2); f = (x-i)[:, None]
    return S[i]*(1-f) + S[i+1]*f
def hsv2rgb(h, s, v):
    i = np.floor(h*6).astype(int) % 6; f = h*6-np.floor(h*6); p, q, t = v*(1-s), v*(1-f*s), v*(1-(1-f)*s)
    return np.select([i[:, None] == k for k in range(6)],
                     [np.c_[v, t, p], np.c_[q, v, p], np.c_[p, v, t], np.c_[p, q, v], np.c_[t, p, v], np.c_[v, p, q]])

VARIANTS = {   # body ramp dark -> light, glow ramp for flat parts, studs material (metal, rough)
    "golden":  dict(body=["#5e3c06", "#c08a12", "#ffd23f", "#fff8d6"], glow=["#ff7a00", "#fff6c8"], pbr=(.2, .3), lift=.55),
    "shadow":  dict(body=["#07040c", "#24123d", "#5b2f99", "#c9a8ff"], glow=["#ff00cc", "#ffd6f7"], pbr=(0, .6)),
    "frost":   dict(body=["#0a1a38", "#2a63b0", "#7cc8f2", "#f2fcff"], glow=["#00b7ff", "#e8fdff"], pbr=(.1, .35)),
    "toxic":   dict(body=["#071406", "#1f4d12", "#62c22a", "#e8ffb8"], glow=["#a6ff00", "#f7ffd6"], pbr=(0, .5)),
    "rainbow": dict(body=None, glow=["#ffffff", "#ffffff"], pbr=(0, .45)),
}

def make(src, out, name):
    g, b = glbio.read_glb(src); b = bytearray(b); spec = VARIANTS[name]
    prims = g["meshes"][0]["primitives"]; allpos = np.vstack([glbio.accessor(g, bytes(b), p["attributes"]["POSITION"]) for p in prims])
    lo, hi = allpos.min(0), allpos.max(0)
    for p in prims:
        ai = p["attributes"].get("COLOR_0")
        if ai is None: continue
        a = g["accessors"][ai]; v = g["bufferViews"][a["bufferView"]]; off = v.get("byteOffset", 0)+a.get("byteOffset", 0)
        assert a["componentType"] == 5126 and a["type"] == "VEC4" and v.get("byteStride", 16) == 16, "expects float VEC4 colours"
        col = np.frombuffer(bytes(b), np.float32, a["count"]*4, off).reshape(-1, 4).astype(float)
        srgb = to_srgb(col[:, :3]); L = srgb @ np.array([.299, .587, .114])
        lo_, hi_ = np.percentile(L, 2), np.percentile(L, 98); t = np.clip((L-lo_)/max(hi_-lo_, 1e-6), 0, 1) ** spec.get("lift", 1.0)
        flat = g["materials"][p["material"]]["name"] != "studs"
        if flat: new = ramp(t, spec["glow"])
        elif spec["body"] is None:      # rainbow: hue sweeps nose->tail and up the body, value from the original brightness
            pos = glbio.accessor(g, bytes(b), p["attributes"]["POSITION"]); u = (pos-lo)/np.maximum(hi-lo, 1e-6)
            h = (1-u[:, 2])*1.15 + u[:, 1]*.45; new = to_lin(hsv2rgb(h % 1, np.full(len(h), .8), .35+.65*t))
        else: new = ramp(t, spec["body"])
        col[:, :3] = new; raw = col.astype(np.float32).tobytes(); assert len(raw) == a["count"]*16; b[off:off+len(raw)] = raw
    for m in g["materials"]:
        if m["name"] == "studs": m["pbrMetallicRoughness"]["metallicFactor"], m["pbrMetallicRoughness"]["roughnessFactor"] = spec["pbr"]
    g["nodes"][0]["name"] = g["nodes"][0].get("name", "Pet") + "_" + name
    glbio.save_glb(out, g, bytes(b)); return out

if __name__ == "__main__":
    src, od = sys.argv[2], sys.argv[3]; os.makedirs(od, exist_ok=True)
    names = sys.argv[4].split(",") if len(sys.argv) > 4 else list(VARIANTS)
    stem = os.path.splitext(os.path.basename(src))[0]
    for n in names: print("wrote", make(src, os.path.join(od, "%s_%s.glb" % (stem, n)), n))
