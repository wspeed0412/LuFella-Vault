---
name: model-optimizer
description: Audit and optimise a rigged stud-style pet GLB - find triangles that are never visible (buried inside other parts) in any view or pose and cull them to free budget for the silhouette, and stress-test every joint one at a time for bad weights. Use when the model is near or over the triangle budget, when joints deform badly, or when asked to optimise / clean up a model.
---
# Model optimizer (Update 4)
Basis: the low-poly game-art rule "silhouette first: spend triangles where the outline shows, cut the rest" and the rigging rule
"fix deformation one joint at a time with normalized weights" (see references/research_youtube_2026-12.md).

## 1. Hidden-triangle audit and cull
`python3 studio_tools/visibility_audit.py . pet.glb --res 640 [--cull pet_culled.glb]`
- 26 view directions x (rest + Move .25/.75 + Roar .55 + Idle .3), orthographic ID buffer: a triangle that owns no pixel is hidden.
- Measured on christmas_kaiju_v2: 826 of 4976 triangles hidden (16.6 %) at 640 px (18.7 % at 320 px: use 640, it keeps more).
- After culling ALWAYS: `qa_all.py` (must PASS) and a pixel diff of clean renders (skill 04) from 4 angles, original vs culled:
  measured 35-209 differing pixels of ~300 000 per view (0.01-0.06 %, edge slivers). If a pose that the audit did not include
  (new clip) opens the mouth wider or bends further, add it with --poses Clip@phase.
- Use the freed budget on the silhouette (extra loft sections where the outline bends, horn/tail curvature), then cull again.
  Culling is optional: never cull below what qa_all and the render diff accept.

## 2. One-joint-at-a-time stress test
`python3 studio_tools/joint_stress.py . pet.glb [--deg 40] [--where]` (--where: worst edge position + its two vertices' weights) (qa_all runs it too: gate weights_normalized + worst-joint info line)
- Weights: sum to 1, no negatives, valid joint indices (gate).
- Each bone alone rotated 40 deg about X and Y: max edge length change, stretch and squash of the edges it influences
  (edges < 0.02, i.e. boolean slivers, ignored). Worst bone listed first. Lower is better; compare against the previous version.
- Fix order: worst bone first. Find the worst edge and print its vertices' weights (see kaiju_cookbook.md "debug a joint").
  Typical causes and fixes:
  * Wrong bone wins because it is the nearest JOINT -> capsule weighting (distance to bone SEGMENTS; examples use seg_dist()).
    Measured: Neck 0.257 -> 0.197 (-23 %), Chest 0.159 -> 0.146.
  * More smoothing passes (8, 16) did NOT help (0.237, 0.229, chest worse); extra neck loops alone did not help (0.250).
