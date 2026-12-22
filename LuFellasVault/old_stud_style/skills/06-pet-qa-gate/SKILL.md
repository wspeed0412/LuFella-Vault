---
name: pet-qa-gate
description: One-command quality gate for a rigged stud-style pet GLB - validation, triangle budget, 23 skinned animation poses (torn seams, ground sinking), height, and style metrics - with a PASS/FAIL verdict and optional comparison to an original. Use before every delivery and whenever asked whether a model is ready.
---
# Pet QA gate
`python3 studio_tools/qa_all.py . pet.glb [--budget 5000] [--clips Idle,Move,Roar,Grow] [--height 2.6,3.0] [--json r.json] [--compare original.glb]`
Gates: validate, budget, seams_closed (gap 0), no_ground_sink (lowest >= -0.03), height range, facet, soft, studs_even, weights_normalized.
Info line: worst joint at 40 deg (joint_stress.py; lower is better, compare with the previous version). Runtime ~25 s.
Exit 0 = PASS, 1 = FAIL (prints each failed gate). Non-kaiju pets: set --height to the pet's scale and --clips to its clips.
Quote the printed line in the report and list the not_verified items (Roblox Studio import; stud look unless rendered with skill 04).
If a gate fails: seams -> weights not welded (use the weld weighting of the examples); sinking -> counter-rotate paws, keep hip bob
upward; budget -> drop hidden plates or wire sections; height -> lower hats/horn tips.
