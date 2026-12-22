#!/usr/bin/env python3
"""one-file 3D viewer page: python3 forge/preview.py pet.glb out.html "Title" """
import sys, os, base64, html
t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'preview_template.html'), encoding='utf-8').read(); g, o, n = sys.argv[1:4]
open(o, 'w', encoding='utf-8').write(t.replace('__TITLE__', html.escape(n)).replace('__GLB__', base64.b64encode(open(g, 'rb').read()).decode())); print('wrote', o, os.path.getsize(o)//1024, 'KB')
