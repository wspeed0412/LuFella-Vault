---
name: clean-render-studio
description: Produce presentation renders of a GLB pet with the real stud texture - transparent 2048x2048 hero/front stills, variant lineups, 360 turntables and clip animations as WebP/GIF - using three.js in headless Chromium. Use when the user asks for a clean render, a render, a turntable, a GIF or an animation preview.
---
# Clean render studio
Read studio_tools/render/README.md and follow it exactly (setup, commands, lighting and material rules are there).
- Default answer to "clean render": hero (yaw -50, pitch 12) + front (yaw -15, pitch 8), 2600 px raw -> finish_render.py 2048.
- Look at the hero once before sending. Say that matte studs / unlit glow are render-only and the GLB is unchanged.
- Animations: turntable + Roar (+ Grow); check a 4-frame strip once; send the GIF, keep the WebP (transparent) in the files.
- Deliver into <deliverable>/ (stills), <deliverable>/animations/, <deliverable>/variants/<name>_variants_lineup.png.
