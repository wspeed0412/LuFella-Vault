---
name: low-poly-roblox-pet-studio
description: Turn a creature reference sheet into a crystal-faceted, hand-painted, rigged and animated low-poly pet (about 2,000 triangles, one mesh, one 1024 texture) that matches the sheet from every side. Use when the user asks to model, remake, rig, animate or prepare a Roblox-style pet, or sends a creature picture.
---
# Pet studio (forge)
**The idea: triangles draw the silhouette, the painted texture draws everything smaller than a facet.** Eyes, markings, zigzag colour bands, sparkles, soft shadow and extra "cut planes" are painted by code onto the exact 3D surface, so they are sharp and need no triangles. No stud texture, no primitives pushed together.

Quality bar: `gallery/crystal_kitsune_vs_reference.png`. Open it before starting and hold every render up to it.

## Files
| File | What it is |
|---|---|
| `forge/kit.py` | materials, fur leaves, legs, paws, tails, gems, flowers, motion. Read its docstrings first |
| `forge/forge.py` | geometry, unwrap, bake, rig and GLB export |
| `examples/crystal_kitsune.py` | the benchmark: 1,977 tris, traced from a sheet. **Copy this structure** |
| `examples/ember_lion.py` | shortest full pet on the kit (1,178 tris, no sheet) |
| `LESSONS.md` | what went wrong and the fix. Read before modelling |
| `forge/shot.js`, `compare.py`, `check.py`, `preview.py` | renders, sheet-vs-model image, hard gates, viewer page |
| `old_stud_style/` | the earlier stud vault, complete. Only when the user asks for studs or one of those pets |
| `PROMPTSFORREFERENCES/` | prompts for making reference sheets |

Setup once per session: `sh forge/setup.sh` (needs pip + npm access).

## Steps
1. **Look.** Crop and enlarge every view of the sheet (front, side, back, head, accessories) and open them. List what makes the character itself: the silhouette, the face, the accents.
2. **Measure.** 1 unit = 100 sheet pixels, ground y = 0, faces +Z. x from the front view, z from the side view, y from both. Write the numbers straight into the script. If views disagree, pick one and tell the user.
3. **Budget** (for 2,000): fur leaves 350, tails 300, legs 310, paws 230, head 180, body 200, collar 150, ears 90, small accessories 190. The face gets texture density (`res=1.6+`), not triangles.
4. **Build half** (x >= 0), mirrored with shared UVs. One-sided items use `mirror=False`. Head = 5-6 loops running nose -> back, each following brow, cheek and jaw.
5. **Paint.** Trace eyes, markings and emblems as outlines from the enlarged crop (`outline` keeps sharp corners, `star4`, `poly_sd`) and `put()` them on. Colours are ramps sampled from the sheet.
6. **Draft loop.** Build with `--fast`, render front / 35 / 90 / 180 plus a face close-up, run `compare.py`, fix the biggest difference, repeat. Expect 4 to 6 rounds. Look at the back and the far side every time.
7. **Rig + clips** are in the same script: skeleton list, `blend()` weights, `sway`, `trot`, `ground_lock`. Always Idle, Move (loops) and Grow (once).
8. **Gate.** Full-quality build, then `python3 forge/check.py pet.glb --budget N`. It must print PASS. Then look at the final renders and frames of every clip.
9. **Deliver.** The GLB, the texture PNG, the viewer (`forge/preview.py`), and the numbers `check.py` printed.

## Commands
    python3 examples/crystal_kitsune.py out.glb --fast
    node forge/shot.js out.glb out.png '{"size":560,"shots":[{"yaw":0},{"yaw":35},{"yaw":90},{"yaw":180},{"yaw":20,"at":[0,2.05,0.7],"zoom":1.9},{"clip":"Move","f":0.33,"yaw":75}]}'
    python3 forge/compare.py sheet.png out.glb cmp.png "20,0,240,355@0" "250,0,590,355@35" "560,0,960,355@90"
    python3 forge/check.py out.glb --budget 2000
    python3 forge/preview.py out.glb out.html "Pet name"

## Rules
- The user's reference and words win over anything written here. Do not redesign the character.
- Stay at or under the triangle budget; spend what is left on the silhouette.
- Report only what ran. Say what is not checked: Roblox Studio import has never been tested from this vault.
- Record a new lesson in `LESSONS.md` and a line in `CHANGELOG.md` when something is worth keeping. New reusable parts go into `kit.py`, not into one pet's script.
