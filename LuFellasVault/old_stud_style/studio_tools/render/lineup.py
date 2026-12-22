"""lineup.py - grid of transparent renders (e.g. rarity variants). python3 lineup.py out.png cols a.png b.png c.png ...
Each image is cropped to its alpha box, padded 1.08, scaled to a 600x600 tile; transparent background."""
import sys
from PIL import Image
out_p, cols, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; tiles = []
for f in files:
    im = Image.open(f).convert("RGBA"); im = im.crop(im.getchannel("A").getbbox()); s = int(max(im.size) * 1.08)
    t = Image.new("RGBA", (s, s), (0, 0, 0, 0)); t.paste(im, ((s - im.width) // 2, (s - im.height) // 2), im); tiles.append(t.resize((600, 600), Image.LANCZOS))
rows = (len(tiles) + cols - 1) // cols; out = Image.new("RGBA", (cols * 600, rows * 600), (0, 0, 0, 0))
for i, t in enumerate(tiles): out.paste(t, ((i % cols) * 600, (i // cols) * 600), t)
out.save(out_p); print("wrote", out_p)
