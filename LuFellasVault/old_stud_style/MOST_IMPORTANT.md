# MOST IMPORTANT: FOLLOW WORKFLOW.md

Read `WORKFLOW.md`, then `SKILL.md`. Open other files only when the current stage needs them, to save credits.

---

## 1. What to open, and when

| Need | File |
|---|---|
| House style and order of polish steps | `style/STYLE.md`, `style/style_profile.json`, `style/refs_contact.jpg` |
| Triangle budget, connected shapes | `thisishowyouuseyourtris/README.md` |
| Ready parts, tracing a sheet | `animal_parts_kit/README.md` |
| Rig and animate | `references/rigging.md` |
| Roblox import | `references/roblox.md` |
| Blender (optional) | `references/blender.md` |
| Real animal | `Animal_Reference_Vault/README.md` |
| Kaiju | `style/KAIJU.md` |
| Before editing a script | that script, and `CHANGELOG.md` |
| Anime character (Update 13) | `references/anime_modeling.md`, then `examples/anime_character/make_anime.py` |
| Which new skill fits the request (Update 3) | `skills/README.md`, then that one `skills/NN-*/SKILL.md` |
| Kaiju techniques, short | `references/kaiju_cookbook.md` |
| Kaiju full record (values + verbatim code) | `references/kaiju_workflow_full.txt` (large: read only the section you need) |
| Clean renders, turntables, GIFs | `studio_tools/render/README.md` |
| Final check before delivery | `python3 studio_tools/qa_all.py . pet.glb` |
| Optimise: hidden triangles, joint stress (Update 4) | `skills/07-model-optimizer/SKILL.md` |
| Why Update 4 changed things (sources) | `references/research_youtube_2026-12.md` |

`MODELTEMPLATES-DONOTCOPYUNLESSTOLD/` holds templates. **Do not copy or reuse it unless the user tells you to.**

---

## 2. What is in this vault

```
MOST_IMPORTANT.md               you are here
SKILL.md                        workflow + rules (entry point of the skill)
references/                     rigging.md, roblox.md, blender.md
style/                          house style: STYLE.md, style_profile.json, refs_contact.jpg
textures/studs.png              THE stud texture (every pet, never swap the style)
thisishowyouuseyourtris/        smoothness reminder + "build real shapes" rules
studio_tools/                   polish.py (style pipeline), glbio.py, rigkit.py, quick_render.py, validate_glb.py,
                                build_preview.py (+ template), read_all.py, ref_vault.py,
                                Update 3: qa_all.py (one-command gate), skin_check.py (posed-clip check), variants.py (rarities),
                                face_render.py (face close-up), render/ (three.js stills, lineups, turntables, GIF/WebP)
animal_parts_kit/               27+ stud-style parts (horns, ears, tails, paws, wings, snouts...), model_import.py,
                                trace_reference.py, previews
blender_support/                OPTIONAL Blender: blender_run.py, blender_bridge.py, check_export.py
Animal_Reference_Vault/         12 animal folders (links to photos; photos may be missing)
examples/                       demo_pet.py (style only), make_deer.py (full rigged pet: copy its pattern),
                                make_frost_kaiju.py, make_christmas_kaiju_v2.py (remake reference), make_gingerbread_kaiju.py (new-theme reference)
skills/                         Update 3: 6 skills (remake, themed creator, part revision, clean render, rarity variants, QA gate)
gallery/                        Update 3: approved renders, variant lineup, turntable/roar animations (look, do not copy)
tests_tools/                    test_update1.py, test_blender_support.py
MODELTEMPLATES-DONOTCOPYUNLESSTOLD/   base_kraken.glb, christmas_kaiju.glb, frost_kaiju.glb, christmas_kaiju_v2.glb, gingerbread_kaiju.glb; only when the user says so
CHANGELOG.md
WORKFLOW.md                     the 9-stage workflow
```

---

## 3. Every task

Follow `WORKFLOW.md` stages 1 to 9.

---

## 4. Blender (optional, added in Update 2)

- Default is the pure-Python pipeline. It needs no Blender. Use Blender when the user asks, gives you a `.blend`/FBX, or wants Roblox FBX output.
- First command, always: `python blender_support/blender_run.py find`. `FOUND` = use it. `BLENDER NOT FOUND` (the chat sandbox usually has none, and no network)
  = say so plainly, then either use the Python route or give the user the exact command for their own machine. **Never install or download anything.**
- Full instructions: `references/blender.md`. Coordinates matter: glTF is +Y up / +Z forward; in Blender the pet faces -Y and stands on Z = 0.
- **The Blender code was written without a real Blender available. It was syntax-checked and tested against a fake Blender only.** Treat the first real run as
  a test, report exactly what the launcher printed, and label anything that did not print a result as **not verified**.
- Blender output still goes through this vault's rules: one mesh, one skin, <= 4 primitives, the stud style from `polish.py`, clip names exactly
  `Idle`/`Move`/`Grow`, then `blender_support/check_export.py` and `studio_tools/validate_glb.py`.

---

## 5. Animal Reference Vault

- `Animal_Reference_Vault/` has folders for: Lion, Tiger, Wolf, Red Fox, Brown Bear, Elephant, Deer, Horse, Bald Eagle, Gorilla, Giraffe, Rabbit.
- **It currently holds source links, not photos.** `python studio_tools/ref_vault.py list` shows the real image count per animal (0 = links only).
- If photos exist: open ALL of them with `view` before modelling that animal (full body views, face, ears, feet, tail, surface). The photos answer anatomy and
  colour; the house style is still applied on top. A user-supplied creature sheet wins on identity.
- If the folder is empty: say so, ask the user to add photos, and mark proportions as **inferred**. Fetching from the Wikimedia Commons link only if the sandbox
  has network AND the user agrees; keep each file's licence/attribution (`CREDITS.txt`) in that folder.

---

## 6. Honesty rules (non-negotiable)

- Never say something was built, rigged, rendered, validated, imported or checked unless the command ran and succeeded in THIS session. Otherwise write **not verified**.
- Report numbers from `validate_glb.py` / `style_check` / `check_export.py`, not impressions. Triangle count must be at or under the chosen budget.
- Say what was measured versus **inferred**.
- Not yet verified anywhere in this vault: Roblox Studio import, FBX output, anything in real Blender, `trace_reference.py` on a real hand-drawn sheet.
  (The quick render does not draw the stud texture; Update 3's `studio_tools/render/` does, and was verified on two kaiju.)
- Never ask for the user's credentials, never upload on their behalf, never install or connect tools. Image-generation tools only as concept/texture reference, never as geometry.
- If a rule here conflicts with what the user just asked, tell the user about the conflict and follow the user. If two files in the vault disagree with each other, say so
  instead of silently picking one.
- If you changed or added anything in the vault, say what and why, and add it to `CHANGELOG.md`.




---

## 7. Update 3 (kaiju studio)

- **Skills:** `skills/README.md` maps requests to 6 skills: remake, themed creator, part revision, clean render, rarity variants, QA gate.
- **One gate before every delivery:** `python3 studio_tools/qa_all.py . pet.glb` (validate + budget + 23 skinned poses + height + style).
  Quote its line in the report.
- **Renders with studs:** `studio_tools/render/README.md` (needs `npm install three@0.160.0` in a work folder; Playwright + Chromium).
- **Examples to copy for kaiju:** `examples/make_christmas_kaiju_v2.py` (remake), `examples/make_gingerbread_kaiju.py` (new theme).
- Verified in Update 3: both examples rebuild, qa_all PASS on both, 8 variants PASS validation, stills/turntables/clips render with studs
  (`tests_tools/test_update3.py`). Still not verified: Roblox Studio import of any of them.

## 8. Update 4 (research-backed improvements)
- New tools: `studio_tools/visibility_audit.py` (hidden triangles in 26 views x 5 poses, optional cull), `studio_tools/joint_stress.py`
  (weights hygiene + each bone bent alone). qa_all now gates normalized weights and prints the worst joint.
- Examples now use capsule weighting and follow-through animation. MODELTEMPLATES keep the user-approved Update 3 builds;
  re-running the examples gives the Update 4 builds (same look and triangles, better joints and motion).
- Research was from YouTube search titles/descriptions only (youtube.com not reachable here): see references/research_youtube_2026-12.md.

## 9. Update 5
- User sends a reference picture -> `skills/08-reference-to-pet/SKILL.md`, example `examples/make_storm_ram.py` (quadruped).
- Turnaround / character sheet -> also `references/reference_tracing.md`, example `examples/make_gorilla.py` (knuckle-walking biped, Update 7).
- Item / weapon (not a pet) -> `references/item_making.md`, example `examples/make_ice_sword.py` (Update 8).

## 10. Update 6: skinned mesh rule
- The pet deforms as ONE skin: pieces on bending areas are skinned per vertex (`add(..., follow=True)`), not rigid chunks.
  Read `references/skinned_mesh.md`. Debug joints with `joint_stress.py --where`.
