"""finish_render.py - crop a transparent render to its alpha box, centre it with padding, resize to a square.
python3 finish_render.py raw.png out.png [size=2048] [pad=1.12]"""
import sys
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]; size = int(sys.argv[3]) if len(sys.argv) > 3 else 2048; pad = float(sys.argv[4]) if len(sys.argv) > 4 else 1.12
im = Image.open(src).convert("RGBA"); im = im.crop(im.getchannel("A").getbbox())
side = int(max(im.size) * pad); out = Image.new("RGBA", (side, side), (0, 0, 0, 0)); out.paste(im, ((side - im.width) // 2, (side - im.height) // 2), im)
out.resize((size, size), Image.LANCZOS).save(dst); print("wrote", dst)
