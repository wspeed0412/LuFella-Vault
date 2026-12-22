"""face_render.py - face close-up (front + 3/4) of a kaiju GLB: crops the head (y>1.55, z>.55, |x|<.7) and REINDEXES it so quick_render zooms in.
python3 studio_tools/face_render.py . pet.glb face.png"""
import sys, numpy as np; sys.path.insert(0, sys.argv[1] + '/studio_tools')
import glbio, quick_render
from PIL import Image
ms = glbio.read_meshes(sys.argv[2]); head = []
for m in ms:
    T = m['pos'][m['idx']]; keep = (T[:, :, 1].min(1) > 1.55) & (T[:, :, 2].min(1) > 0.55) & (np.abs(T[:, :, 0]).max(1) < .7)
    used, inv = np.unique(m['idx'][keep], return_inverse=True); mm = {k: m[k][used] for k in ('pos', 'nrm', 'col')}; mm['idx'] = inv.reshape(-1, 3); mm['mat'] = m['mat']; head.append(mm)
ims = [quick_render.render(head, 700, views={k: v}) for k, v in (('front', (0, 5)), ('3/4', (30, 8)))]
out = Image.new('RGB', (1400, 700)); out.paste(ims[0], (0, 0)); out.paste(ims[1], (700, 0)); out.save(sys.argv[3])
