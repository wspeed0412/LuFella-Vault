---
name: kaiju-remake
description: Remake or upgrade an existing stud-style kaiju/pet (e.g. a template GLB) so it keeps its identity but is better built - one connected body, no floating pieces, readable face, level-footed animations - and stays in budget. Use when the user asks to remake, redo, improve or "make better" a pet.
---
# Kaiju remake

## Steps
1. Read WORKFLOW.md, SKILL.md, style/KAIJU.md, thisishowyouuseyourtris/README.md, references/kaiju_cookbook.md.
2. Measure the original: `quick_render.py orig.glb sheet.png --size 420` (look once) and `qa_all.py . orig.glb`. Also view any creator render
   of it. Write down its identity list (colours, hat/accessories, horns, eyes, tail feature, stance). Keep all of it.
   The user naming a template ("remake the christmas kaiju") is permission to read MODELTEMPLATES-DONOTCOPYUNLESSTOLD for that model.
3. Copy `examples/make_christmas_kaiju_v2.py` (the finished reference remake) to a work folder outside the vault; change palette and
   parts to the target. Keep the skeleton (22 bones, same names), the union + weld weighting, the style pipeline order and the clips.
4. Build `python make_x.py out v1`; every add-on goes through `add()` (overlap guard = nothing floats). Read the printed validate line.
5. Iterate 1-5 times, one image each (sheet or close-up), keeping every vN: eyes visible under hats/brows, height <= ~2.95,
   decorations on outer surfaces (not buried), triangles <= 5000.
6. Optional skill 07 (hidden-triangle audit / joint stress) when near budget or a joint bends badly.
   Run skill 06 (qa_all); seams must be 0 and lowest point >= -0.03 (paw counter-rotation + upward-only hip bob, already in the example).
7. Deliver: GLB, sheet, preview artifact (build_preview.py, fix the claude:search meta), short report with measured numbers vs the original,
   "not verified" items. Offer skill 04 renders and skill 05 variants.
Reference result: christmas_kaiju_v2 = 4976 tris, h 2.936, seam 0, lowest -0.021, style ok (original 4986, -0.029).

Update 4: the examples now use capsule weighting (seg_dist) and follow-through clips (tail lag + amplitude ramp, head trails, Roar settle). Keep both when copying.
