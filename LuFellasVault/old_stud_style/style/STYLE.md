# House style (measured from the 4 reference pets: fox, dragon, sheep, chicken) - see refs_contact.jpg, numbers in style_profile.json
Chunky body, big head, slim darker legs, glossy amber/bead eye, cut-gem facets, sparse even studs, spiky fur shards, ragged colour edges, translucent wings with coloured bones, sparkle/aura bits.

## Update 1 workflows (all in studio_tools/polish.py, numpy only, order matters)
1. **paint** base colour from reference palette (`paint`, hex -> linear vertex colour).
2. **countershade** light belly/chest, dark back/legs/paws (`blend` + `ramp`, `sphere_weight` for muzzle/ears/pads).
3. **ragged colour edges** sawtooth boundary between colours (`jag`), free in triangles.
4. **facet shade** per-facet value/warmth jitter ~0.06 (`facet_shade`), the cut-gem look, free.
5. **fur shards** spiky tufts for ruffs/hems/cheeks/tail tips with lean + budget cap (`shards`).
6. **even world-space studs** triplanar UVs, spacing 0.03 x height on every part (`stud_uv`); sparser studs: `make_sparse_texture(every=2)`.
7. **facet-soft normals** smooth/flat blend 0.6 (0.15 on shards) (`soften_facets`).
8. **glossy eyes** iris + hard pupil (round/slit/bead) + highlight (`eye`, material `eye`).
9. **translucent wings + sparkles** scalloped membrane, emissive star glints (`membrane` -> `wing`, `star` -> `glow`).
10. **budget planner** split the triangle budget per feature before modelling (`plan_budget`).
11. **style check** numeric: budget, facet jitter, softness angle, stud evenness (`style_check`).
12. **baked light** up-facing lighter, down-facing darker so it reads well in any viewer (`bake_light`).
13. **one-image preview** front/side/back/3-4 sheet from the GLB (`quick_render.py`) instead of the web viewer per iteration.
14. **one-command validation** (`validate_glb.py`) and **template preview page** (`build_preview.py`) so reports and artifacts cost almost nothing.
Order: build -> paint -> blend/jag -> facet_shade -> shards -> stud_uv -> soften -> bake_light -> eyes/wings/stars -> write_glb -> quick_render -> rig -> validate -> build_preview. Working example: `python examples/demo_pet.py out`.
