---
name: rarity-variants
description: Generate Roblox-style rarity recolours (golden, shadow, frost, toxic, rainbow) of a finished stud-style pet GLB in one command without touching geometry, rig or animations. Use when the user asks for variants, rarities, shiny/golden/shadow/rainbow versions.
---
# Rarity variants
1. `python3 studio_tools/variants.py . pet.glb out_dir [golden,shadow,frost,toxic,rainbow]` (no list = all five).
2. Validate each: `for f in out_dir/*.glb; do python3 studio_tools/validate_glb.py $f --budget 5000 --clips Idle,Move,Roar,Grow | head -1; done`
   (tris and rig are unchanged; every variant must PASS).
3. Lineup with skill 04 (normal + 5 variants, 3x2) and look once. Golden must read gold (not brown), rainbow must span the spectrum.
4. Adding a palette: VARIANTS entry = body ramp dark->light (4 hex), glow ramp for flat parts (2 hex), studs PBR (metal, rough),
   optional lift (<1 brightens dark hides). Keep metal <= .2: without an environment map high metal renders muddy.
5. Deliver into <deliverable>/variants/ + lineup png; run qa_all on at least one variant.
How it works: only COLOR_0 bytes (float32 VEC4, written back as exactly count*16 bytes) and the studs material change; the
per-vertex brightness pattern is remapped onto the ramp, so facet shading and baked light survive.
