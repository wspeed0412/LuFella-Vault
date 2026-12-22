# Research: YouTube modelling / rigging / animation techniques (Update 4, 2026-12)

Method and limits (honest): YouTube searches returned video titles + short descriptions only. The sandbox cannot open
youtube.com (host not allowed), so no video, transcript or chapter was watched/read. The techniques below are the ideas the
search results stated in their descriptions, turned into vault tools and MEASURED on our kaiju. Nothing here is claimed to be
"what the video says" beyond its description snippet.

| Idea (from search descriptions) | Videos (titles / links) | What the vault does with it | Measured result |
|---|---|---|---|
| Silhouette is the most important rule in low-poly game art; optimise step by step, cut triangles | "The Most Important 3D Modeling Skill in Game Art" https://www.youtube.com/watch?v=ONaYx49QB2I ; "Detailed Low Poly Characters: My Workflow & Essential Tips" https://www.youtube.com/watch?v=7QiewPqkG80 | studio_tools/visibility_audit.py (hidden triangles, cull), skill 07 | 16.6 % of christmas_kaiju_v2 never visible; culled copy passes qa_all, renders differ in <= 0.06 % of pixels |
| Weights are what make deformation work; handle each joint separately; normalized weights | "3D Character Creation for Animation - Weight Painting" https://www.youtube.com/watch?v=lCk0Yg_hqh8 ; "Rigify Part 7E Stage 1 Weight Painting Workflow" https://www.youtube.com/watch?v=AuunjITq2e0 ; "Rigify Part 6 Weight Painting and Topology 101" https://www.youtube.com/watch?v=_y8mOQBOHxA | studio_tools/joint_stress.py, qa_all weights gate, capsule weighting (seg_dist) in both kaiju examples | worst neck edge change 0.257 -> 0.197; gingerbread chest 0.159 -> 0.146 |
| Edge loops / topology at joints for deformation | "tips for believable character deformation and animation" https://www.youtube.com/watch?v=wtYAyJFXwyo | tested extra neck loops (dense()) | no gain alone (0.250); the cause was weighting, so not adopted for the neck. Legs/tail keep dense() |
| Follow-through & overlapping action: parts keep moving after the main action stops (tails, ears, armour) | "FOLLOW THROUGH & OVERLAPPING ACTION - The 12 Principles of Animation in Games" https://www.youtube.com/watch?v=rYtrV1lChsA ; "12 Principles of Animation: 5/12" https://www.youtube.com/watch?v=8gNide7k8jU | clips in both examples: tail lag -.9/bone + amplitude ramp x.75..x1.35, head/jaw trail chest in Idle, head trails body bob in Move, Roar settle (nod + jaw) | qa_all PASS (seam 0, lowest -0.021); settle and tail lag visible in renders (gallery/christmas_kaiju_roar_followthrough.webp) |
| Low-poly / simulator pets for Roblox in Blender | "How to Model a Low Poly Roblox Pet" https://www.youtube.com/watch?v=e0sG3Qj3uG0 ; "How to Model Low Poly Pets for Roblox" https://www.youtube.com/watch?v=60xtkfIi3Tc | not used: descriptions gave no concrete technique | - |

To go further: allow youtube.com in the environment, or paste a video's transcript, and re-run this research from the real content.
