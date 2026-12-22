# Skinned mesh: the whole pet must deform as ONE skin (Update 6, from the user)
Definition the user brought to the vault (from a search answer citing Roblox docs; the docs page itself was not opened here):
> A **skinned mesh** is a 3D model bound to an internal bone hierarchy (skeleton) so its vertices bend and deform smoothly
> as the bones move, instead of splitting into rigid, disconnected pieces.

## What it means for this vault
- The union body already is skinned: every vertex has its own blend of bone weights (capsule weights + smoothing).
- Add-on pieces made with `add()` used to be RIGID: one averaged weight for the whole piece. Big pieces lying on a bending
  area (fur shards, belly fringe, scarves) then move as separate chunks and can open gaps or poke out at the Hips/Chest bend.
- Rule: a piece that lies ON the body across a bending area is skinned per vertex: `add(..., follow=True)` (each vertex copies
  the weights of the body skin under it). A piece that belongs to ONE rigid part stays bound to that bone (`bone="Head"`: horns,
  eyes, crest; `bone="Paw"`: hooves, cuffs). Both are skinned meshes; only the averaged "rigid chunk" default is wrong for skin pieces.

## How follow weights must be taken (measured on the storm ram, joint_stress.py --where)
1. Anchor at the root: weights from the skin under the point `root + (v - root)*.35` (piece vertex 0 = root), so a shard bends
   with its skin but its tip does not grab weights from whatever it hangs over.
2. Copy from TRUNK skin only: exclude body vertices dominated by legs (sum leg weights >= .5) and by Neck/Head/Jaw (>= .25).
   Without this: fringe over the thighs followed the legs (BR_Up worst edge 0.440); hump shards took Head weight leaked by
   smoothing (Head 0.334 / 0.430).
3. Pieces that hang from one part get that part's bone explicitly: the chest bib under the chin -> `bone="Chest"`
   (it took Head 0.95 at its top: Head 0.430 -> 0.234; with rule 2 Head dropped out of the worst list).
Result: all fleece skinned, qa_all PASS, worst joint Chest 0.204 (a body edge, not fleece); Move frames show no gaps.

## Check
`python3 studio_tools/joint_stress.py . pet.glb --where` prints each bad joint's worst edge position and both end vertices'
weights: two very different bone sets on one short piece edge = a piece straddling two parts -> bind it to one bone or fix rule 2.
