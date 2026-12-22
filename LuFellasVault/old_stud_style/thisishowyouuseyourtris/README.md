# thisishowyouuseyourtris

`smoothness_reminder.png` is the reminder for how the triangle budget should be spent: a rounded, smooth-reading silhouette and surface (look at the head and neck) with studs sitting on top of it, instead of a coarse faceted lump.

Before delivering, render the pet close up and compare it with this image. Put triangles where the curve shows (head, eyes, rims, joints, tentacle/limb cross-sections) and take them from flat or hidden areas. Use smooth normals on rounded parts. Stay at or under the chosen triangle budget.

## Build real shapes, not stacked primitives

Sculpt each part. Do not push boxes, balls and cylinders into each other and call it done.

1. **Work out the real shape first.** Before modeling a part, describe its outline from the front, side and top: where it is wide, where it pinches in, which edges are round and which are flat. Example: the bottom of a toilet is not two rounded squares. It is a foot on the floor, a pinched waist, an egg-shaped bowl, a rim and a hollow inside, all flowing into each other.
2. **Connect with triangles.** Where two parts meet (neck, shoulder, wrist, hip, ankle, finger, tail base), they share vertices and edges, so the surface flows from one into the other. No part may just poke into another. Only things that are separate in real life (eyes, teeth, gems, accessories) may be separate pieces.
3. **Give hands and feet real anatomy.** A hand has a wrist, palm, fingers and a thumb. A foot has an ankle, heel, toes or a hoof, and a flat sole. Never a plain ball or box. The same goes for faces, ears, horns, wings and tails.
4. **Do this for everything**, including the body and any props, not only the parts named above. The parts in `animal_parts_kit/` are a starting point: reshape them to fit the creature and join them into the body.
5. **Spend triangles on the shape.** Use more where the outline bends and at joints that move, fewer on flat or hidden areas. Stay at or under the budget.
6. **Check before delivering.** Confirm in code that the body is one connected piece with no holes. Render it from the front, side and three-quarter views. If it looks like shapes stuck together, redo that part.
