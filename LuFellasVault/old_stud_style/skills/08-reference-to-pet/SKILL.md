---
name: reference-to-pet
description: Turn a user's reference image (concept sheet, turnaround, screenshot of a 3D model) into a rigged stud-style pet GLB. Use when the user sends a picture and asks to "make this", "create the reference", or "model this in the low poly style".
---
# Reference -> stud pet (Update 5, first used for Voltram the Storm Ram)
Example: examples/make_storm_ram.py (quadruped, 20 bones, 4516 tris, qa_all PASS).

1. Read the reference: list big shapes first (barrel body, head, horns), then medium (crest, ruff, cuffs, hooves), then small
   (eyes, nose, bolts). Note colours as hex and which parts glow (only eyes here). If several views exist, use them all.
2. Start from the closest example (quadruped -> make_storm_ram.py or the kaiju examples) and keep its pipeline unchanged:
   union body -> capsule weights -> add() pieces with the overlap guard -> style pipeline -> rigkit clips -> validate.
3. Render the 4-view sheet (front 0, side 90, back 180, 3/4 -38) after EVERY change and compare with the reference side by side.
   Fix the biggest silhouette difference first. Typical passes for the ram (5 iterations):
   - fur read as thin spikes -> wider, thicker leaves (w .2-.25, ridge .55 w), fewer of them;
   - spiral horns twisted -> rotation-minimising tube (tube()), not loft(), for any path that turns > 90 deg;
   - the spiral must be centred BESIDE the head (ear), plane ~22 deg off the side plane, tip drifting outward -> rings from front AND side;
   - eyes hidden -> check brows/plates do not cover them; dark seams/stripes -> false-colour debug build (swap palette to pure colours).
4. Fur/fleece = leaf tufts (8 tris): root buried in the body, lying along the surface, shingled back-and-down, dark-ish root ->
   light tip. Clumpy and large reads as fluffy; small reads as spiky (Roblox DevForum advice, see research_web_2026-12.md).
   Undersides that lift away from the body render dark from behind: keep top/back tufts nearly flat (lift <= .2).
5. qa_all: tuft colour gradients raise facet jitter; if the facet gate fails, lower facet_shade to .03 and soften gradients
   (ram: .125 -> .098). Scale with a final KS factor so height lands in 2.6-3.0.

## Update 6 (user feedback: "body shape like the side view, fur spread evenly, work on each piece separately")
6. Work ONE piece at a time against the matching reference view: body silhouette (side view) -> fur -> head -> horns -> legs
   -> tail. Change one piece, render the 4 views, compare that piece only, then move on.
7. Body: copy the side-view silhouette as section heights (top = y+h, bottom = y-h per z). Ram: shoulder mound highest just
   behind the head, back slopes to a round rump, chest drops under the chin, fleece bottom hangs over the thighs. Use vloft()
   (vertical sections) when the top/bottom line rises or drops, or sections tilt and surface placement misses.
8. Fur EVEN: rows at a fixed spacing along the body, shards at a fixed ARC-LENGTH spacing around the real section outline
   (octagon, not ellipse: on chamfer faces the ellipse lies ~.08 inside and buries shards), half-step stagger per row, one
   size, one direction, shallow roots (.025; a deep root hides most of the shard), top shards nearly flat.
9. Skinned mesh: fleece pieces use follow=True (references/skinned_mesh.md). Check with joint_stress.py --where.

## Update 7 (gorilla character sheet: "trace and model off the reference")
10. With a turnaround sheet, trace it row by row (references/reference_tracing.md) before modelling: widths from FRONT,
    depths from LEFT, one loft section per traced feature, joints at the narrow rows.
11. Keep separate limbs apart (arm vs thigh vs torso), or their skin weights mix and the limb tears in the walk.
12. Place patches facing the view where the sheet shows them. Check with a reference-vs-model image after each piece.
