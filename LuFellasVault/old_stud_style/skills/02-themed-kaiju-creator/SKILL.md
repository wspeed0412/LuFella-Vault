---
name: themed-kaiju-creator
description: Design and build a brand-new themed kaiju (holiday, food, element, material) in the house stud style on the shared kaiju pipeline, reusing the rig and clips. Use when the user gives creative freedom or asks for a new kaiju or a companion for an existing one.
---
# Themed kaiju creator

## Concept rules
- Pair it with existing work when possible (a companion in the same set). Pick ONE theme and translate every kaiju part into it:
  hide material, brows, eyes, horns, mane/spines, shoulder armour, chest detail, headwear, tail feature.
  Example (Crumblejaw, gingerbread): gingerbread hide, white icing brows/cuffs/claws, mint gumdrop eyes, gumdrop-colour candy spines,
  peppermint shoulder discs, gumdrop buttons, icing cap with drips + cherry, mint candy-cane horns, peppermint tail wheel.
- Keep style/KAIJU.md: chunky lofts, huge angry head, V brows, fangs, horns, spine crystals, 3-claw paws, feature tail, glow only on eyes/lights.

## Build
1. Copy `examples/make_gingerbread_kaiju.py` to a work folder. Transform it with a small Python patch script of exact string replacements
   (assert each target occurs once; replace whole blocks between the `# ----------------` section comments with re.S).
2. Palette at the top; per-crystal colour cycling with candy()-style functions gives multicolour spines for free.
3. Hard-edged multicolour pieces (peppermints, stripes in one piece): build a manifold solid for the union check and pass the
   per-colour render mesh with `add(solid, None, render=(V, F, cols))` (see peppermint()).
4. A decoration sits on the OUTER face of what it decorates: centre = outer surface + ~0.015 along the normal (~1/3 thickness overlaps).
5. Judge the look with a clean render (skill 04, 1400 px hero), not the quick sheet: the sheet hides studs and small colour pieces.
6. Skill 06, then deliver like skill 01 with a NEW artifact (title "<Name>, the <Theme> Kaiju").
Reference result: gingerbread_kaiju = 4800 tris, h 2.883, seam 0, lowest -0.021, 2 builds.

Update 4: the examples now use capsule weighting (seg_dist) and follow-through clips (tail lag + amplitude ramp, head trails, Roar settle). Keep both when copying.
