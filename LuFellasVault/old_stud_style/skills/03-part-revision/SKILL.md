---
name: part-revision
description: Apply a targeted revision to one part of a finished kaiju/pet (eyes, horns, hat, tail tip...) without redoing approved parts, then re-verify and update the same preview. Use for requests like "better eyes", "bigger horns", "change the hat".
---
# Part revision

1. Find the part's lines in the build script (grep its section comment). Change only those lines; keep everything approved.
2. Diagnose before redesigning. Known trap: a `loft()` running mostly along X maps half_h to DEPTH (Z), not height - that is why
   loft-built eyes read as thin lines. Face details on the +Z face must be built facing +Z.
3. Eyes (approved recipe, all on Head): `eye_plate(inner, outer, top_h, bot_h, z_back, z_front, dome, cols)` layered as
   dark socket (studs, 1.22-1.28x larger, no dome) -> iris (flat, dark rim / darker back / bright centre, dome .022) ->
   slit pupil across the eye axis (flat, white-hot centre) -> tiny WHITE highlight spike whose base starts inside the iris.
   Inner corner low, outer high (angry). Dark brows above (light brows only if the theme needs them, e.g. icing).
   Christmas values: ein (s*.13, 2.0), eout (s*.4, 2.11); socket z .95-1.072; iris 1.0-1.088; pupil 1.04-1.106; highlight 1.07-1.13.
4. Build as a new version (vN+1), close-up with `studio_tools/face_render.py . new.glb face.png` and the previous version, paste a
   before/after (crop (0,100,700,600) of each), look once.
5. qa_all (skill 06). Move the previous final GLB to iterations/ under its vN name; new file keeps the final name.
6. Rebuild the preview html and update the SAME artifact (slug + base_version, label e.g. "Better eyes"). Send the before/after.
