# Anime character modeling (Update 13): research + the pipeline that worked (Yukine)

## Research (sources at the bottom)
- Proportions: anime characters measure in head heights. Common: 6-7 heads for standard characters (guides disagree, 1:6 to 1:8).
  Child/chibi = big head, small body. ADULT = 7-8 heads, long legs. Pick the age first: it drives everything.
- Faces: keep them BRIGHT and FLAT. Guilty Gear Xrd (GDC 2015) lit faces with dedicated lights and hand-set shadows; Blender
  guides flatten face normals (transfer from a sphere) to kill muddy nose/cheek shadows. Faces expose every weakness first.
- Eyes: not spheres (they poke through the flat anime face): use flat sheets / painted texture, big, near the head's midline.
- Hair: a few BIG flat-shaded clumps, not strands (a full hairstyle is about 300-1,200 tris in game assets).
- Shading: 2-3 HARD tone bands (shadow / base / highlight), one fixed key light.
- Outline: inverted hull (pushed along SMOOTH normals, flipped winding, dark colour). GG Xrd has used it since Xrd.
  Hard-edged normals break the outline.

## Pipeline (examples/anime_character/make_anime.py, sdf.py, glbw.py)
1. Shapes as SDFs (ellipsoids, round cones, smooth-min), marching cubes (scikit-image), quadric decimation (fast-simplification),
   one Laplacian pass. Body, head, every clothing layer and the hair cap are separate shells.
2. TOON RAMP UVs: each vertex gets u = (N.L+1)/2 on its material's ROW of a ramp texture with HARD steps + NEAREST filtering.
   The band edge is interpolated inside triangles, so shadows are crisp AND curved. Baked, so it also works unlit / in Roblox.
3. FACE: front-projected face texture (2048 atlas, bottom half), painted 3x and reduced. Eye recipe: almond white with mask,
   vertical-gradient iris (dark top -> bright bottom), dark iris rim, pupil, light strokes, upper-lid shadow band, catch-lights
   toward the key light, heavy upper lash + wing, soft lower lash, crease, brows, small mouth, faint blush.
   ADULT eyes: longer and narrower (half-lidded: iris taller than the opening, lid cuts its top), lifted outer corner,
   long cat-eye wing, small catch-lights, lower straighter brows, closed confident smile, faint blush, no cowlick.
4. HAIR: Bezier clumps with lens sections, flat side away from the head centre. Ponytail clumps must be ROUND (w*.56 thick):
   flat ribbons read paper-thin from the side. Stepped gradient to coloured tips via a 24-row gradient block
   (v from the clump parameter).
5. Clothes: offset SDFs (body - d) clipped by planes; trims = shell - small d AND a band. Separate legs need small smin k (.02)
   and feet apart, or trousers become one column. Build bands FROM the garment's own rings (a recomputed curve z-fights).
6. Hide skin fully covered by clothes (vertex SDF test), and all skin under fully clothed legs.
7. Proportion WARP after building: legs y*1.33, torso 1.08, head unchanged -> ~7 heads. Then thicken limbs ~25 % (a stretched
   body reads "skin and bones") and give the torso depth in z (a flat side profile reads as a plank).
8. Rig: 22 bones (Hips..Head, arms, legs, 4 ponytail). Weights = 1/(segment distance + .015)^5, top 4, side masks
   (a left vertex never follows a right limb), head and hair 100 % Head, skirt/coat legs x .35.
   Clips are POSE * motion (Idle: breathing + ponytail wave with phase lag; Slash: anticipation, fast cut, follow-through).
   The held item is a rigid mesh node under RightHand, placed in REST pose world space.
9. Export: meshes grouped < 20k tris each (Head / Body / OutfitUpper / OutfitLower / Frostfang) + one Outline mesh per group.

## Bugs met (check these first)
- glbw: a loop variable named `path` overwrote the file path, so the GLB was written to a file called "rotation". Never reuse
  `path` in the writer.
- Thighs poked through the skirt (skirt too narrow) -> widen and cull skin under it.

## Rules from the user
- The user asked for an attractive character like an adult reference. Make her CLEARLY ADULT (7+ heads, adult face), elegant
  and well-proportioned, NOT sexualized, and ORIGINAL (use the reference only for proportions/silhouette, never copy the character).

## Not verified
- Roblox import of the skinned meshes and the inverted-hull outline (needs DoubleSided OFF on the outline MeshParts).

Sources: GDC Vault "GuiltyGearXrd's Art Style: The X Factor Between 2D and 3D"; game.watch.impress.co.jp report on that talk;
Wikipedia "Cel shading"; strayspark.studio anime look guide; blendedboris toon shading guide; lowpoly3d.com anime style;
gamedev.net thread on modeling anime characters; tripo3d anime model guides.
