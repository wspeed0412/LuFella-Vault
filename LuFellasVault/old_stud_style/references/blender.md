# Blender support (read this whenever Blender is involved, or when the user mentions .blend / Blender / FBX)

Blender is OPTIONAL. The vault works without it (pure-Python pipeline in `studio_tools/` and `animal_parts_kit/`). Use Blender when
the user asks for it, hands you a `.blend`, wants hand-sculpted shapes, wants easier rigging/animation, or needs an FBX for Roblox.
Everything lives in `blender_support/`. **Nothing in it was run in a real Blender by the author** (it was syntax-checked and run against
a stub); the first real run is a test. Say so, and report what the launcher actually printed.

## 0. Is Blender even here?
`python blender_support/blender_run.py find` -> `FOUND: ...` or `BLENDER NOT FOUND` (exit 3). The chat sandbox usually has no Blender and no
network, so expect NOT FOUND there. Then do NOT pretend: either use the pure-Python route, or give the user the exact command to run on
their own machine (Claude Code / Cowork on their computer, or just a terminal), and mark the step **not verified**. Never install or download
anything. The user can point at a specific install with the env var `BLENDER=/path/to/blender`.

## 1. Commands (all headless, one result line `LUFELLAS_JSON:{...}`)
| Command | What it does |
|---|---|
| `info FILE [--budget N] [--clips Idle,Move,Grow]` | tris (triangulated, modifiers applied), meshes, armatures, bones, materials, actions, bounds, problems/warnings |
| `import FILE out.blend` | glb/gltf/fbx/obj -> .blend |
| `export-glb FILE out.glb [--name Pet] [--height 2.0] [--no-join] [--budget N]` | applies transforms, joins meshes into ONE, exports Y-up GLB with skin + every action as a clip. Refuses (non-zero exit) if the pre-check fails |
| `export-fbx FILE out.fbx` | the Roblox route when GLB animations do not import (Avatar > Import 3D). Not verified in Studio |
| `render-sheet FILE sheet.png [--size 300] [--pose]` | front/side/back/3-4 sheet in Blender Workbench (rest pose unless `--pose`). Shows vertex colours, NOT the stud texture |
| `parts out.blend --list` / `--parts horn_swoop,tail_hook` / `--all` | puts kit parts into a .blend, one collection each, custom props `attach_bone` + `lufellas_part` |
| `add-armature in.blend out.blend --bones bones.json [--mesh NAME]` | builds the armature from a bone list and skins the mesh (automatic weights, envelope fallback) |
| `exec my_script.py [args]` | runs your own bpy script; it can `import blender_bridge as B` for the helpers below |

After any export: `python blender_support/check_export.py out.glb --budget N --clips Idle,Move,Grow` (no Blender needed), then `studio_tools/validate_glb.py`.

## 2. Conventions (the #1 source of bugs)
- Vault/glTF: +Y up, +Z forward. Blender: Z up, the pet **faces -Y** (the face you see in numpad-1 Front view), standing on Z = 0.
  The glTF exporter converts (`export_yup`). Do not rotate the model to "fix" it before export.
- `bones.json` is `{"bones": [["Root", -1, [x, y_up, z_forward]], ["Body", 0, [..]], ...]}` in **vault** coordinates (the same `BONES` list as
  `examples/make_deer.py`; dump it with `json.dump({"bones": BONES}, open("bones.json","w"))`). The bridge converts to Blender with (x, -z_fwd, y_up).
- Vault rules still apply to what comes out of Blender: ONE mesh, ONE skin, <= 4 materials/primitives (studs, eye, wing, glow), <= 4 weights per
  vertex, clips named exactly **Idle, Move, Grow** (+ **Fly** if winged/floating), 30 fps, Idle/Move first key == last key, Grow plays once.
- Stud style is not made in Blender. Studs, paint, facet shading, shards, soft facets come from `studio_tools/polish.py` (see SKILL.md order).
  Blender-made geometry goes THROUGH that pipeline, it does not skip it.
- Mesh quality rules from `thisishowyouuseyourtris/README.md` apply in Blender too: connected shapes, real hands/feet, triangles where the curve shows.

## 3. Two ways to combine Blender with the pipeline
**A. Blender models, Python styles, Python or Blender rigs** (usual for hand-made shapes)
1. `blender_run.py parts scene.blend --parts ...` (optional start from kit parts) -> model in Blender -> save.
2. `blender_run.py export-glb scene.blend model_static.glb --name Pet` (no armature yet).
3. `python animal_parts_kit/model_import.py model_static.glb` (summary + automatic fixes), then in code `load_model`, `normalize`, `merge` -> a mesh
   that `polish.py` accepts -> paint, blend/jag, facet_shade, shards, stud_uv, soften_facets, bake_light, eyes/wings -> `glbio.write_glb`.
4. Rig + animate: either the existing Python route (`references/rigging.md`, `rigkit.add_rig`) or route B below.
5. `quick_render.py`, `check_export.py` (if Blender touched the file), `validate_glb.py`, `build_preview.py`, report.

**B. Rig and animate in Blender** (after the styled GLB exists; polish BEFORE rigging is a vault rule)
1. `blender_run.py add-armature styled.glb rigged.blend --bones bones.json` (GLB is imported first; heat-map weights, envelope fallback).
2. Write `anim.py` and run it with `blender_run.py exec anim.py` (pattern below), save the .blend.
3. `blender_run.py export-glb rigged.blend pet.glb --name Pet --budget N` -> `check_export.py` -> `validate_glb.py` -> `quick_render.py` -> preview.
Look at the weights: auto weights on a mesh with shards or spikes can fail or bleed. If they look wrong, fall back to Python position/part weights
(`examples/make_deer.py`) and rig with `rigkit`. Round trip through Blender can change normals/vertex colours: compare tris and look at one sheet.

## 4. Animation helpers (inside Blender scripts)
```python
import sys, bpy; sys.path.insert(0, "blender_support")   # exec already does this
import blender_bridge as B
arm = bpy.data.objects["Armature"]
act = B.new_action(arm, "Idle", fps=30)
for f, a in ((1, 0), (24, 4), (48, 0), (72, -4), (97, 0)):
    B.key_bone(arm, "Body", f, rot=(a, 0, 0))              # euler DEGREES in the bone's local axes; check with a render
B.close_loop(act, 1, 97)                                    # last key == first key (seamless loop)
B.finish_action(arm, act)                                   # linear keys + park on an NLA track so export writes it as a clip
# repeat for Move, Grow (no close_loop for Grow: it plays once and settles to rest), Fly if winged
import bpy; bpy.ops.wm.save_as_mainfile(filepath="rigged_anim.blend")
```
Bone-local axes differ from world axes, so the first pass of each clip must be rendered once (`render-sheet --pose` after setting a frame) before trusting it.

## 5. Roblox
GLB first. If animations do not come through in Avatar > Import 3D, `export-fbx` is the fallback (this replaces the old "needs outside software" step).
Still not tested in Studio unless the user confirms it. See `references/roblox.md`.

## 6. Known risks (say them in the report)
- Not run in real Blender by the author. Blender 3.6+ recommended; 4.x has renamed some exporter options and the bridge drops options the running
  version does not know (it prints `note: dropping option ...`). Blender 4.4+/5.x layered actions: `action.fcurves` may be missing, then `close_loop`/`set_linear`
  are skipped with a note, and the first/last-key check in `validate_glb.py` is what tells you whether loops closed.
- Workbench renders show vertex colours and shape, not the stud texture. Check studs in the vault preview page.
- `export-glb` joins meshes and applies transforms. Shape keys and non-uniform armature scale can break that.
- FBX output is untested in Roblox Studio.
