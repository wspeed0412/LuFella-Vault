# Stud-style animal parts kit
27 low-poly parts in the low-poly-roblox-pet-studio look: studs texture embedded (material "Studs"), smooth normals, one mesh + material per node.

**Conventions:** +Y = growth direction, +Z = forward, origin = attach point (hoof: top of hoof). Paired parts hold two nodes, `<name>_PlusX` and `<name>_MinusX` (true mirrored mesh, not negative scale), placed at a default spread you can edit. Triangle counts in `parts/parts_manifest.json` are totals for the whole file (both sides for pairs).

**Rigging:** every part is rigid, so skin it to the single bone named in the manifest (`attach_bone`). `tail_chain` also lists suggested bone positions (`joints`).

**Colour:** each GLB embeds an opaque texture = your studs overlay baked over that part's base colour (the overlay PNG is semi-transparent, so it must sit on a colour). Change a part's tint in `PARTS` (BONE, DARK, TAN, WARM or any RGB) and re-run. Needs numpy + Pillow.

**Regenerate / tweak:** `python animal_parts_kit.py out_dir` (numpy only). Every part is a short function; change lengths, curl, radii and re-run.

**Not done / not verified:** not tested in Roblox Studio; stud look verified by UV + embedded texture, not by a textured render; parts are not yet fitted to any specific creature's head.

## Creature parts (added)
Modelled from a reference creature (shared with the vault owner's permission). Same conventions as above (+Y growth, +Z forward, origin = attach point, studs baked in, smooth normals except the crystal which is deliberately flat-shaded).

| File | Tris | Bone | What it is |
|---|---|---|---|
| `horn_swoop.glb` | 512 (pair) | Head | thick peach horn, goes out and slightly up, tip flicks upward, swept slightly back. `_PlusX`/`_MinusX`, spread 0.6 |
| `brow_ridge.glb` | 372 (pair) | Head | heavy angry brow over each eye (inner end low, outer end high) with a round brow nub on top. Spread 0.5 = eye spacing |
| `brow_gem.glb` | 24 | Head | red faceted forehead crystal, centered, tilted back 12 deg, base sinks into the skull |
| `tail_hook.glb` | 476 | Tail1..Tail5 | thick tail that runs back, rises and hooks over forward (~210 deg). Two nodes: `tail_hook` (mauve) + `tail_hook_barb` (cream, own material). Bone `joints` in the manifest |

Rough head placement used for `previews/creature_parts_preview.png` (head ellipsoid r = 1.3 / 1.1 / 1.3): brow ridge (0, 0.42, 1.0), gem (0, 0.6, 0.9), horns (0, 0.78, 0.1). Tail origin = rump, tail runs toward -Z. Tints in the script: `PEACH`, `MAUVE`, `CREAM`, `BROW`, `RUBY`; re-tint to your pet's palette and re-run.

Kit script changes: `tube(fl=...)` accepts a per-ring list; `write_glb` accepts a 4th tuple item (per-node tint -> extra "Studs_N" material); a part may return `"_nodes"` for extra tinted nodes; texture lookup also finds `textures/studs.png` (the vault root has no `studs_texture*.png`, so the script could not find its texture before).

Checked: all nodes load in trimesh, watertight, no non-manifold edges, UVs in range. Not checked: Roblox Studio import, rigging/weights, fit to a specific head. Previews are from a simple software renderer, not Roblox.

## Importing any model (`model_import.py`)
`python model_import.py file.glb|gltf|obj` prints a summary, every automatic fix, and any problems. In code: `m = load_model(p); normalize(m, height=2, up="auto"); stud_uvs(m); validate(m); mesh = merge(m)` (`mesh` works with `join()` / `write_glb()`).
Handles: .glb/.gltf (embedded, data-URI, external .bin), all meshes/primitives, full node hierarchy (rotation/scale/matrix/mirrored nodes baked), strided/normalized/sparse accessors, strips/fans/non-indexed, OBJ n-gons + negative indices + MTL textures. Repairs: missing normals/UVs, degenerate/NaN/out-of-range triangles, corrupt textures (flat colour), Z-up and extreme scale. Draco/meshopt, FBX, Blend are rejected with a clear message. Skinned models import for reading, but `normalize()` skips them (it would desync the skeleton). Tests: `python tests/test_model_import.py`.

## Tracing a reference sheet (`trace_reference.py`)
Measures a creature reference sheet instead of eyeballing it. `python trace_reference.py sheet.png --names front,side,back --facing right --out trace_out` splits the views, then writes `trace.json` and one `<view>_trace.png` overlay per view. Per view: bbox, width profile (spans per row), simplified outline polygon, dominant colours with centroid/bbox (landmarks for eyes, gems, markings). With front + side: a loft of elliptical rings (`loft_rings`, `loft_mesh`) as a traced body blank, plus the silhouette IoU of that blank against the reference. In code: `project_silhouette(pos, idx, "front", like=view.mask)` and `compare(view.mask, model_mask)` give an IoU and a red/blue diff image to iterate against. Units: figure height = 1, +Y up, +Z forward.
Limits: assumes a plain background (raise `--tol` or pass `bg` otherwise), roughly orthographic turnarounds, and one figure per column band. Rows with several spans (limbs, horns) are merged in the loft and flagged in `warnings`. Anything hidden in all views is not measured. Tested on a synthetic sheet (`python tests/test_trace_reference.py`) and smoke-run on `previews/creature_parts_preview.png`; not yet run on a real hand-drawn reference sheet.
