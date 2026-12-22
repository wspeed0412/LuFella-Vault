# Kaiju style (reference: christmas_kaiju; second example: frost_kaiju)
- About 3,000-5,000 tris, height ~2.7-2.9. Dark hide, one armour colour, one light accent, glow only on eyes + core.
- Chunky chamfered blocks (8-sided lofts), huge angry head, V brows, fangs, horns, blade frill, spine crystals, layered plates, 3-claw paws, weapon tail.
- Body: union the lofts with manifold3d so it is ONE connected surface. Every add-on must overlap it (assert volume > 0: no floating pieces).
- Materials: studs + flat (eyes/core). Clips: Idle, Move, Roar, Grow. Same bone names as christmas_kaiju.
- Script to copy: `examples/make_frost_kaiju.py` (needs `pip install manifold3d`; ask the user before installing).
- Update 3 scripts to copy: `examples/make_christmas_kaiju_v2.py` (remake of christmas_kaiju: layered eye_plate eyes, Santa hat, scarf,
  string lights with follow weights, level-footed Move) and `examples/make_gingerbread_kaiju.py` (new theme: candy colour cycling,
  peppermint discs via render=). Techniques: `references/kaiju_cookbook.md`. Gate: `studio_tools/qa_all.py` (height 2.6-3.0).
- Update 6: add-ons on bending skin (fur, fringe) are skinned per vertex (follow=True), see references/skinned_mesh.md.
- Update 4: weights by bone SEGMENT distance (seg_dist) and follow-through clips are in both examples; audit with studio_tools/visibility_audit.py and joint_stress.py (skill 07).
- Eyes: build facing +Z with eye_plate (socket -> iris -> slit -> highlight). A loft running along X turns its height into depth.
- Rig: one weight set per welded position (no seams opening in clips); add-ons copy the weights of the surface they sit on. Check posed frames of Move/Roar, not just the rest pose.
