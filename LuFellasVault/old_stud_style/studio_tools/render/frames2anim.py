"""python3 frames2anim.py FRAMEDIR OUT_BASENAME [bg_hex]  -> OUT.webp (transparent, animated) + OUT.gif (on bg colour)"""
import sys, os, json, glob
from PIL import Image
d, outb = sys.argv[1], sys.argv[2]; bg = sys.argv[3] if len(sys.argv) > 3 else "#1d1b2e"
meta = json.load(open(os.path.join(d, "meta.json"))); ms = int(1000/meta["fps"])
fr = [Image.open(f).convert("RGBA") for f in sorted(glob.glob(os.path.join(d, "f*.png")))]
fr[0].save(outb + ".webp", save_all=True, append_images=fr[1:], duration=ms, loop=0, lossless=False, quality=90, method=4)
bgc = tuple(int(bg[i:i+2], 16) for i in (1, 3, 5)); flat = []
for f in fr:
    base = Image.new("RGBA", f.size, bgc + (255,)); base.alpha_composite(f); flat.append(base.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE))
flat[0].save(outb + ".gif", save_all=True, append_images=flat[1:], duration=ms, loop=0, disposal=2, optimize=False)
print("wrote", outb + ".webp", os.path.getsize(outb + ".webp"), outb + ".gif", os.path.getsize(outb + ".gif"), "frames", len(fr))
