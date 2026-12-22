#!/usr/bin/env python3
"""reference row on top, model row below, same height: python3 forge/compare.py sheet.png pet.glb out.png "x0,y0,x1,y1@yaw" "x0,y0,x1,y1@yaw" ...   (yaw 0 front, 90 = its +X side, 180 back)"""
import sys, os, json, subprocess, tempfile
from PIL import Image
sheet, glb, out, *v = sys.argv[1:]; H = 700; t = os.path.join(tempfile.mkdtemp(), 'm.png'); v = [a.split('@') for a in v]
subprocess.run(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shot.js'), glb, t, json.dumps(dict(size=H, bg='#ffffff', hemi=2.1, key=1.3, shots=[dict(yaw=float(y)) for _, y in v]))], check=True)
W = Image.new('RGB', (H*len(v), H*2), 'white'); R = Image.open(sheet).convert('RGB')
for i, (b, _) in enumerate(v): c = R.crop([int(q) for q in b.split(',')]); k = min(H/c.width, H/c.height); c = c.resize((int(c.width*k), int(c.height*k)), 3); W.paste(c, (i*H+(H-c.width)//2, H-c.height))
W.paste(Image.open(t).convert('RGB'), (0, H)); W.save(out)
