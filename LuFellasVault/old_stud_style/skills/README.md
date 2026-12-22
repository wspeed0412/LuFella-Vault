# Vault skills (Update 3)

Each folder is an independent skill with its own SKILL.md (frontmatter: name, description). They sit on top of the vault's
WORKFLOW.md and SKILL.md and never replace their rules. Load only the skill the request needs.

| Skill | Use when the user says... | Main tools |
|---|---|---|
| 01-kaiju-remake | "remake / improve / make better" an existing pet or template | examples/make_christmas_kaiju_v2.py, skin_check.py, qa_all.py |
| 02-themed-kaiju-creator | "make a new kaiju", "creative freedom", a theme (food, holiday, element) | examples/make_gingerbread_kaiju.py |
| 03-part-revision | "better eyes", "bigger horns", "change the hat" (one part) | face_render.py, eye_plate, qa_all.py |
| 04-clean-render-studio | "clean render", "render", "turntable", "GIF", "show it spinning" | studio_tools/render/ |
| 05-rarity-variants | "golden / shadow / rainbow version", "variants", "rarities", "shiny" | studio_tools/variants.py |
| 06-pet-qa-gate | before EVERY delivery; "check it", "is it ready" | studio_tools/qa_all.py |
| 08-reference-to-pet | user sends a picture: "make this", "create the reference" | examples/make_storm_ram.py |
| 07-model-optimizer | "optimise", over budget, bad joint bends, "clean up the mesh" | visibility_audit.py, joint_stress.py |

Full step-by-step record of the approved runs (every value, verbatim code): references/kaiju_workflow_full.txt.
Short technique list: references/kaiju_cookbook.md. Research behind Update 4: references/research_youtube_2026-12.md.
