# Update 14: the forge (2026-12-22)
- New default method, built from the user's crystal kitsune sheet after they rejected the stud pipeline's quality: low-tri faceted mesh + code-painted, shadow-baked 1024 atlas, half-model with shared UVs.
- New: `forge/` (forge.py, kit.py, check.py, shot.js, compare.py, preview.py, setup.sh, selftest.sh), `examples/crystal_kitsune.py` (1,977 tris, 35 bones), `examples/ember_lion.py` (1,178 tris, 23 bones; proves the kit on another animal), `LESSONS.md`, gallery.
- SKILL.md and MOST_IMPORTANT.md rewritten. WORKFLOW.md's stages are now the steps in SKILL.md.
- Everything from updates 1 to 13 moved unchanged into `old_stud_style/`, except PROMPTSFORREFERENCES, which stays at the top.
- Not verified: Roblox Studio import.

# Update 1
- 14 style workflows (style/STYLE.md) + tools in studio_tools/ (polish, glbio, quick_render, validate_glb, build_preview + preview_template.html). Style numbers measured from the 4 reference images.
- SKILL.md cut from ~19.8 KB to ~5 KB; rigging/Roblox detail moved to references/ and loaded only when needed.
- Fixed: SKILL.md pointed to textures/studs_texture.png, which does not exist; the file is textures/studs.png.
- Preview page is now a template filled by a script (no re-writing three.js each time). Multi-material pets allowed (one mesh, one skin, up to 4 primitives).
- Usage savers: one contact-sheet render per iteration, max 2 fix passes, one-command checks, no re-reading kit sources.
- Added after first pet (deer): `polish.tube/tag/xform/rot`, `rigkit.add_rig` (skin + clips without pygltflib), JOINTS/WEIGHTS in `write_glb`, `examples/make_deer.py` as a full model->rig->clips template.

# Update 2
- Added `MOST_IMPORTANT.md` (read-everything README) and `studio_tools/read_all.py` (prints every doc in order + script list + images to open). SKILL.md now starts with a Step 0 pointing at both.
- Blender support (optional): `blender_support/` = `blender_run.py` (finds Blender, runs headless), `blender_bridge.py` (info, import, export-glb, export-fbx, render-sheet, kit parts, add-armature, animation helpers), `check_export.py` (post-Blender GLB checks, no Blender needed). Docs: `references/blender.md`. SKILL.md rule "No Blender" replaced by "Blender optional". Syntax-checked and tested against a fake Blender only; **not run in real Blender**.
- `Animal_Reference_Vault/` added (12 animals; links only, no photos yet) with a README and `studio_tools/ref_vault.py` (list/find/show). Replaced README_PLACEHOLDER.txt with README.md.
- Tests: `tests_tools/test_blender_support.py` (no Blender needed).

# Update 3
- Added Frostbite Kaiju (`MODELTEMPLATES-DONOTCOPYUNLESSTOLD/frost_kaiju.glb`, `examples/make_frost_kaiju.py`) and `style/KAIJU.md`.
- MOST_IMPORTANT.md points to them. Fixed textures/README.md (file is studs.png, 16x16).
- The kaiju script needs manifold3d.
- Fixed: glbio.py wrote the GLB header with version and length swapped, so three.js could not load its files. Repaired christmas_kaiju.glb and frost_kaiju.glb; read_glb now rejects bad headers.
- Frostbite Kaiju: new face, hex crystals, fixed legs splitting in animations.
- Frostbite Kaiju: leg bands replaced with fitted shin blades.

# Update 4
- New 9-stage workflow in `WORKFLOW.md`, with a short log of known mistakes.
- Replaced the mandatory read-everything step with read-as-needed (`MOST_IMPORTANT.md`, `SKILL.md`).
- "At most 2 fix passes" is now 1 to 5 iterations with creator approval.
- `read_all.py` lists `WORKFLOW.md` early.

# Update 7
- Added Gravemaw, the Void Gorilla, traced from the user's character sheet: `examples/make_gorilla.py`, `MODELTEMPLATES-DONOTCOPYUNLESSTOLD/gravemaw_gorilla.glb`, gallery images (sheet, reference-vs-model, Roar, Move).
- 3258 tris, 18 bones, clips Idle / Move (knuckle walk) / Roar (fists up) / Grow. qa_all PASS; worst joint Chest .129.
- New `references/reference_tracing.md` (row-by-row silhouette tracing, comparison images, lessons). Skill 08 steps 10-12.
- Test: `tests_tools/test_update7.py`. Roblox import not verified.
- Update 7b (user: "make it even closer to the reference"): more saturated purple and lighter grey from the sheet's palette; wider chest plate and pecs; purple knee spots and purple-tipped crown spikes; bigger forehead crest; mouth and fangs hidden at rest (closed frown, as on the sheet); white flames on the front and outer side of each forearm; bigger feet with 4 toes; separately coloured curled fingers. 3442 tris, qa_all PASS, worst joint Chest .129.

# Update 8
- Item making: Frostfang, crystal ice sword traced 1:1 from the user's 8-frame turntable reference. `examples/make_ice_sword.py`
  (GLB + palette texture + snowflake/sparkle/frost-puff particle textures + Roblox ParticleEmitter script),
  `MODELTEMPLATES-DONOTCOPYUNLESSTOLD/frostfang_ice_sword.glb` (1260 tris, 4 units long), gallery comparison + turntable.
- `studio_tools/render_item/` (bloom + particle render page for items), `references/item_making.md`.
- Not verified: Roblox import of the sword, the VFX Lua script, Tool.Grip values.

# Update 13
- NEW: anime character pipeline + ORIGINAL character "Yukine" (adult ice swordswoman holding Frostfang).
  `references/anime_modeling.md` (research + pipeline + bugs), `examples/anime_character/` (make_anime.py, sdf.py, glbw.py),
  `studio_tools/render_item/anime.html` + `animeshot.js` (unlit toon preview with outlines, clips, many shots per page).
- Toon-ramp UVs (crisp curved cel bands, baked), front-projected painted face, clump hair with gradient tips, layered SDF
  clothing, inverted-hull outlines, 22-bone skinned rig, Idle + Slash clips, Frostfang attached to RightHand.
- Meshes: Head 12,966 / Body 417 / OutfitUpper 14,200 / OutfitLower 10,800 / Frostfang 11,710 tris (+ outline copies).
  Every mesh is under 20k. Roblox import NOT verified.
- Redesign rounds: teen schoolgirl -> clearly ADULT, elegant (about 7 heads, long legs, tailored shirt + high-waisted
  trousers, half-lidded eyes). Then fixed "skin and bones" (limbs +25 %, torso depth), merged trouser legs, skin poke-through.
- Needs scikit-image, fast-simplification, scipy (pip).

# Update 12
- Frostfang FULL REBUILD (user: "look at the handle difference", wanted a real rebuild, not a touch-up). Every part was redone
  and compared against the hi-res reference over 6 rounds of render, compare and fix:
  - GRIP: measured on the hi-res frame (grip:pommel width .54, saturated navy (4,17,59) with (12,38,108) highlights). It is now a
    16-sided core with a carved 2-start helical wrap (real relief) instead of a near-black twisted octagon.
  - POMMEL: rebuilt as a 4-way star crystal, widest at y .32, with crown horns as its top corners (front AND side) and a carved
    DARK DIAMOND INSET with a raised gem inside on all 4 faces (as in the reference and the user's side view).
  - BLADE: 12-point double-bevel section with facet lines at fixed fractions (per-row jitter made blotchy patches). It is now 3
    stacked crystal segments split at the traced jagged steps: each segment has its own ridge line, the light/shadow halves swap
    on the middle one, and a raised overlap lip sits at each step. Carved V-groove frost cracks on both flats. Gem panels sit in
    carved recesses (bright walls = the crack lines around the dark panels). Crystals grow out of both flats at the root.
  - GUARD: irregular crystals (hull of jittered rings: base prism, shoulder, point) with secondary branch crystals, plus a collar
    of down-pointing V crystals over the grip top.
- Tested and REJECTED: rows of small serration teeth on the edges (they read as thorns/cactus) and random per-facet colours.
- Still ONE connected watertight mesh: 79 pieces + 94 carved cutters (manifold difference, then union). GLB check: 1 component,
  0 open edges, 0 non-manifold edges, 1 mesh / 1 primitive / 1 material. 11,710 tris (was 3,248; under Roblox's 20k mesh limit).
  Roblox import NOT verified.

# Update 11
- Frostfang is ONE connected, watertight mesh. Every piece (blade, 14 panels, chips, guard and pommel crystals, grip) is a closed
  solid. They are fused with a manifold3d boolean union; colour roles are kept through face_id. The build asserts 1 connected part
  and no floating piece: it found and fixed a chip whose base sat outside the edge, and attaches the guard's centre crystal through
  the collar (order-independent attach loop). One mesh, one primitive, one material. 3248 tris.
- Checked on the exported GLB: 1 connected component, 0 open edges, 0 non-manifold edges.
- `make_ice_sword.py` now needs manifold3d.

# Update 10
- Frostfang made JAGGED to match the user's hi-res reference: the outline is re-traced from it (HI_L / HI_R points), giving stacked
  crystal segments with sharp corners and step-ins (right corner ~45 % down, left flare above the guard). Panels are now paired
  elongated diamond shards per segment, and the blade runs down to the guard (guard moved 6 px lower). 1468 tris.

# Update 9
- Frostfang recoloured anime style. Every triangle now has a role (rim / light / body / deep / grip). Its colour comes from 3 cel
  bands (normal vs one key light) x 8 height steps (light tip, deeper guard), via a 24x8 ramp texture, replacing random colours
  per facet.
- Fixed: every crystal() (guard, pommel, chips) and the blade plates were wound inside-out, so only their back faces rendered.
  Checked: crystal faces point outward and the signed volume is > 0.
- Render page: Linear tone mapping (ACES washed out the blues), lower reflections, darker background; the GLB carries the emissive (0.3).
- New `references/anime_style_items.md` (web research + rules + sources). `item_making.md` points to it.

# Update 3 (kaiju studio)
- skills/: 6 new skills with SKILL.md each (01 kaiju-remake, 02 themed-kaiju-creator, 03 part-revision, 04 clean-render-studio,
  05 rarity-variants, 06 pet-qa-gate) + skills/README.md request map.
- studio_tools/: qa_all.py (one-command PASS/FAIL gate), skin_check.py (CPU skinning of clip frames: seams + ground), variants.py
  (golden/shadow/frost/toxic/rainbow recolours), face_render.py (face close-up), render/ (three.js stills with real studs, lineups,
  turntables and clip animations to WebP/GIF; README).
- examples/: make_christmas_kaiju_v2.py (remake of christmas_kaiju) and make_gingerbread_kaiju.py (new themed kaiju).
- MODELTEMPLATES-DONOTCOPYUNLESSTOLD/: christmas_kaiju_v2.glb, gingerbread_kaiju.glb. gallery/: their approved renders and animations.
- references/: kaiju_cookbook.md (short techniques), kaiju_workflow_full.txt (lossless record of the approved runs).
- Edited: MOST_IMPORTANT.md (table, tree, section 7), SKILL.md (skills pointer, qa_all in delivery), style/KAIJU.md (new examples, eye rule),
  WORKFLOW.md (6 log lines), validate_glb.py (its "not verified" note now names skin_check.py / qa_all.py), read_all.py (new docs + images).
- tests_tools/test_update3.py: rebuilds both new examples, runs qa_all, variants + validation, render smoke test when three.js is installed.

# Update 4 (research-backed: silhouette budget, joint weighting, follow-through)
- Research: references/research_youtube_2026-12.md (YouTube search titles/descriptions; videos themselves not reachable from the sandbox).
- studio_tools/visibility_audit.py: never-visible triangles across 26 views x 5 poses, --cull. christmas_kaiju_v2: 16.6 % hidden at 640 px.
- studio_tools/joint_stress.py: weight hygiene + one-bone-at-a-time 40 deg stress. qa_all.py: new gate weights_normalized, worst-joint
  info line, de-indexed style check (works on culled meshes).
- examples/make_christmas_kaiju_v2.py, make_gingerbread_kaiju.py: capsule weighting seg_dist() (neck 0.257 -> 0.197, chest 0.159 -> 0.146)
  and follow-through clips (tail lag/amplitude ramp, head/jaw trailing, Roar settle). Triangles, height, seams, ground: unchanged.
- skills/07-model-optimizer; skills 01, 02, 06 and README updated; cookbook, KAIJU.md, WORKFLOW.md log (3 lines), MOST_IMPORTANT section 8.
- gallery/christmas_kaiju_roar_followthrough.webp. tests_tools/test_update4.py.
- Tried and NOT adopted (measured no gain): 8/16 weight smoothing passes; extra neck edge loops alone.

# Update 5 (reference -> pet: Voltram the Storm Ram; web research)
- examples/make_storm_ram.py: quadruped stud pet from the user's reference sheet (grey leaf fleece, golden spiral horns, cyan eyes,
  lightning-bolt thighs, cloven hooves). 4516 tris, 20 bones, height 2.804, qa_all PASS (seam 0, lowest -0.026, facet 0.099),
  worst joint Chest 0.177. New helpers in it: leaf() fleece tuft, tube() rotation-minimising horn, prism2d()/ear_clip() flat emblems.
- MODELTEMPLATES-DONOTCOPYUNLESSTOLD/storm_ram.glb, gallery/storm_ram_sheet.png + storm_ram_roar.webp.
- skills/08-reference-to-pet; references/research_web_2026-12.md (search snippets; forum pages not reachable from the sandbox).
- tests_tools/test_update5.py.

# Update 6 (user: skinned-mesh definition; storm ram body + fur rework)
- references/skinned_mesh.md: the user's skinned-mesh definition + vault rules (follow=True for skin pieces, root-anchored, trunk-only
  weights, one-part pieces bound to their bone), with measurements.
- studio_tools/joint_stress.py: --where (worst edge position + end-vertex weights per bone; result dict gains "where").
- examples/make_storm_ram.py: side-view body silhouette (shoulder mound, sloping back, round rump, chest drop, vloft vertical sections),
  even fur (arc-length spacing on the real octagon outline, staggered rows, one size/direction, shallow roots), all fleece skinned,
  chest bib bound to Chest, rump cap shards, side-facing tail fan. 4540 tris, qa_all PASS, worst joint Chest 0.204
  (previous template 0.177 on the shorter body with rigid shards). MODELTEMPLATES/storm_ram.glb + gallery updated (+ storm_ram_move.webp).
- skills/08 steps 6-9, skill 07, WORKFLOW (3 lines), cookbook, KAIJU.md, MOST_IMPORTANT section 10.
